"""Independent verification of dashboard values against official published tables.

Principle: each check compares the stored dashboard value with a DIFFERENT
official publication (another table, report page or file) than the one the
dashboard retrieves from - never the same API response twice. Transformed
indicators are recomputed independently from the original levels.
A row is marked VERIFIED only when the comparison actually ran and agreed
within the stated rounding tolerance.
"""
from __future__ import annotations

import csv
import html as htmlmod
import io
import json
import re

import openpyxl
import pandas as pd

from . import sources as src
from .common import VERIFY_DIR, fmt_ts, now_local
from .refresh import load_processed

SDDS_URL = "https://www.bot.or.th/en/statistics/sdds.html"
FED_URL = "https://www.federalreserve.gov/monetarypolicy/openmarket.htm"
BOT_POLICY_URL = "https://www.bot.or.th/en/our-roles/monetary-policy/mpc-publication/policy-interest-rate.html"
TPSO_XLSX = "https://uploads.tpso.go.th/economic/pdf/Th_CPI_COICOP2018.xlsx"
BOT_DL = src.BOT_DOWNLOAD

ROWS: list[dict] = []


def _row(ind, obs, src_val, dash_val, tol, source, url, how, status=None):
    diff = None if (src_val is None or dash_val is None) else dash_val - src_val
    if status is None:
        status = "VERIFIED" if diff is not None and abs(diff) <= tol + 1e-12 else "MISMATCH"
    ROWS.append({"indicator": ind, "observation_date": obs,
                 "original_source_value": None if src_val is None else round(src_val, 6),
                 "dashboard_value": None if dash_val is None else round(dash_val, 6),
                 "difference": None if diff is None else round(diff, 6), "tolerance": tol,
                 "status": status, "original_source": source, "source_url": url,
                 "verification_date": fmt_ts(now_local()), "explanation": how})


def _fail(ind, source, url, err):
    _row(ind, "-", None, None, 0, source, url, f"Check could not be completed: {err}", status="NOT VERIFIED")


def _val(df, date, col):
    v = df[col].get(pd.Timestamp(date))
    return None if v is None or pd.isna(v) else float(v)


def _num(s: str) -> float:
    return float(s.replace(",", ""))


# ------------------------------------------------------------------ source pages
_sdds_cache: dict = {}


def sdds_text() -> str:
    if "t" not in _sdds_cache:
        t = src.http_get(SDDS_URL).text
        _sdds_cache["t"] = htmlmod.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))
    return _sdds_cache["t"]


def sdds_pair(label_regex: str) -> tuple[str, float, float]:
    """Returns (period label, latest value, previous value) from the BOT SDDS page."""
    m = re.search(label_regex + r".*?(Q\d/\d{4}|[A-Z][a-z]{2}/\d{2})\s+(-?[\d,]+\.\d)\s*[pf]?\s+(-?[\d,]+\.\d)", sdds_text())
    if not m:
        raise ValueError(f"pattern not found on SDDS page: {label_regex}")
    return m.group(1), _num(m.group(2)), _num(m.group(3))


def fed_changes() -> pd.Series:
    """FOMC target-range changes from federalreserve.gov -> Series of (upper+lower)/2 by date."""
    t = htmlmod.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", src.http_get(FED_URL).text)))
    out = {}
    for year, block in re.findall(r"(\d{4}) Date Increase Decrease Level \(%\) (.*?) Back to year", t):
        for mon, day, _inc, _dec, lvl in re.findall(r"([A-Z][a-z]+) (\d{1,2})\*? (\d+) (\d+) ([\d.]+-[\d.]+)", block):
            lo, hi = map(float, lvl.split("-"))
            out[pd.Timestamp(f"{mon} {day} {year}")] = (lo, hi)
    if not out:
        raise ValueError("no FOMC decisions parsed from federalreserve.gov")
    return pd.Series(out).sort_index()


# ------------------------------------------------------------------ checks
def check_gdp():
    ind, gdp = "Real GDP growth", load_processed("gdp")
    try:
        per, latest, prev = sdds_pair(r"GDP, chain volume measures \(reference year = 2002\) Billions of Baht")
        q, y = int(per[1]), int(per[3:])
        d = pd.Timestamp(y, 3 * q - 2, 1)
        dv = _val(gdp, d, "real_gdp_thb_mn")
        _row(ind + " - real GDP level", per, latest, dv / 1000 if dv else None, 0.05,
             "Bank of Thailand SDDS National Summary Data Page (cites NESDC)", SDDS_URL,
             "Dashboard level (NESDC Table 2, THB mn) /1,000 vs BOT SDDS figure (THB bn, 1 decimal). Rounding tolerance 0.05 bn.")
        dprev = d - pd.DateOffset(months=3)
        dv2 = _val(gdp, dprev, "real_gdp_thb_mn")
        _row(ind + " - real GDP level (previous quarter)", f"Q{(dprev.month - 1) // 3 + 1}/{dprev.year}", prev,
             dv2 / 1000 if dv2 else None, 0.05, "Bank of Thailand SDDS National Summary Data Page (cites NESDC)",
             SDDS_URL, "As above, previous quarter shown on the SDDS page.")
        # independent YoY recomputation from levels vs NESDC's own published YoY table
        lv_now, lv_ago = dv, _val(gdp, d - pd.DateOffset(years=1), "real_gdp_thb_mn")
        manual = (lv_now / lv_ago - 1) * 100
        _row(ind + " - YoY (independent recalculation)", per, manual, _val(gdp, d, "gdp_yoy"), 1e-9,
             "Recalculated from NESDC levels", "",
             f"Manual: ({lv_now:,.0f} / {lv_ago:,.0f} - 1) x 100 = {manual:.4f}% vs dashboard YoY.")
        pub = _val(gdp, d, "nesdc_published_yoy")
        _row(ind + " - YoY vs NESDC published growth", per, pub, round(_val(gdp, d, "gdp_yoy"), 1), 0.05,
             "NESDC QGDP Table 2.1 (published y-o-y growth, 1 decimal)", "https://www.nesdc.go.th/en/info/quarterly-gross-domestic-product-qgdp-en/",
             "Dashboard YoY rounded to 1 decimal vs NESDC's published rate. Full-sample check also run: see 'GDP YoY all quarters'.")
        g = gdp.loc["2015":].dropna(subset=["gdp_yoy", "nesdc_published_yoy"])
        worst = (g["gdp_yoy"].round(1) - g["nesdc_published_yoy"]).abs().max()
        _row(ind + " - YoY all quarters 2015-latest (max abs. difference)", f"{len(g)} quarters", 0.0, float(worst), 0.05,
             "NESDC QGDP Table 2.1", "https://www.nesdc.go.th/en/info/quarterly-gross-domestic-product-qgdp-en/",
             "Maximum absolute difference between dashboard YoY (rounded to 1 dp) and NESDC published YoY across all quarters.")
    except Exception as e:
        _fail(ind, "BOT SDDS / NESDC", SDDS_URL, e)


def check_mpi():
    ind, mpi = "Manufacturing Production Index", load_processed("mpi")
    try:
        per, latest, prev = sdds_pair(r"manufacturing production index\) 2021=100")
        d = pd.to_datetime(per, format="%b/%y")
        _row(ind + " - index level (2021=100)", per, latest, _val(mpi, d, "mpi_2021"), 0.05,
             "Bank of Thailand SDDS National Summary Data Page (cites OIE)", SDDS_URL,
             "Dashboard OIE index vs SDDS value rounded to 1 decimal.")
        dp = d - pd.DateOffset(months=1)
        _row(ind + " - index level (previous month)", dp.strftime("%b/%y"), prev, _val(mpi, dp, "mpi_2021"), 0.05,
             "Bank of Thailand SDDS National Summary Data Page (cites OIE)", SDDS_URL, "As above, previous month.")
        cur = src.parse_oie_mpi(src.fetch_oie_current("https://www.oie.go.th/assets/portals/1/fileups/2/files/Industrial%20index/indexes/month/Prodidx1.xlsx"))
        last = cur.index.max()
        manual = (cur["value"][last] / cur["value"][last - pd.DateOffset(years=1)] - 1) * 100
        _row(ind + " - YoY vs OIE published % change", last.strftime("%b %Y"), cur.attrs["published_yoy"],
             _val(mpi, last, "mpi_yoy"), 1e-6, "OIE Prodidx1.xlsx column '% Change vs same month of previous year'",
             "https://www.oie.go.th/view/1/mpi/TH-TH",
             f"Independent recalculation from OIE levels = {manual:.6f}%; compared with OIE's own published YoY column.")
    except Exception as e:
        _fail(ind, "BOT SDDS / OIE", SDDS_URL, e)


def check_cpi():
    ind, cpi = "Headline CPI inflation", load_processed("cpi")
    try:
        wb = openpyxl.load_workbook(io.BytesIO(src.http_get(TPSO_XLSX).content), read_only=True, data_only=True)
        th_months = list(src._MONTHS_TH)

        def tpso(sheet):
            out = {}
            rows = list(wb[sheet].iter_rows(values_only=True))
            hdr = rows[0]
            for r in rows[1:]:
                if r[1] == "ประเทศไทย" and str(r[3]).strip() == "0000000":
                    year = int(r[2]) - 543
                    for ci, h in enumerate(hdr):
                        if isinstance(h, str) and h.strip() in th_months and isinstance(r[ci], (int, float)):
                            out[pd.Timestamp(year, th_months.index(h.strip()) + 1, 1)] = float(r[ci])
            return pd.Series(out).sort_index()
        ix, yy = tpso("Index"), tpso("YoY")
        common = ix.index.intersection(cpi["cpi_index"].dropna().index)
        d = common.max()
        _row(ind + " - CPI index (2023=100)", d.strftime("%b %Y"), ix[d], _val(cpi, d, "cpi_index"), 0.005,
             "Ministry of Commerce / TPSO public file Th_CPI_COICOP2018.xlsx (sheet 'Index', Thailand, Total)", TPSO_XLSX,
             "Dashboard index (retrieved via IMF SDMX) vs MOC's own published index. Latest month present in both.")
        d_y = yy.index.intersection(cpi["cpi_yoy"].dropna().index).max()
        _row(ind + " - YoY vs MOC published inflation", d_y.strftime("%b %Y"), yy[d_y], round(_val(cpi, d_y, "cpi_yoy"), 2), 0.011,
             "MOC / TPSO Th_CPI_COICOP2018.xlsx (sheet 'YoY')", TPSO_XLSX,
             "Dashboard YoY (computed from index) rounded to 2 dp vs MOC published YoY (2 dp); tolerance allows for MOC computing YoY from unrounded indices.")
        lv_now, lv_ago = _val(cpi, d_y, "cpi_index"), _val(cpi, d_y - pd.DateOffset(years=1), "cpi_index")
        manual = (lv_now / lv_ago - 1) * 100
        _row(ind + " - YoY (independent recalculation)", d_y.strftime("%b %Y"), manual, _val(cpi, d_y, "cpi_yoy"), 1e-9,
             "Recalculated from CPI index", "", f"Manual: ({lv_now} / {lv_ago} - 1) x 100 = {manual:.4f}%.")
        diffs = (ix.reindex(common) - cpi["cpi_index"].reindex(common)).abs()
        _row(ind + " - index, all overlapping months (max abs. difference)", f"{len(common)} months", 0.0, float(diffs.max()), 0.005,
             "MOC / TPSO Th_CPI_COICOP2018.xlsx", TPSO_XLSX, "Max abs. difference across every month available in both sources.")
    except Exception as e:
        _fail(ind, "MOC / TPSO", TPSO_XLSX, e)


def check_rates():
    ind, r = "Thailand-US interest rate differential", load_processed("rates")
    try:
        bot = src.parse_bot_wide_excel(src.fetch_bot_excel("FM_RT_001_S3_ENG_ALL.XLSX"), "Policy Rate 1/", sheets=("Monthly",))
        m = bot.index.max()
        eom = (m + pd.offsets.MonthEnd(0))
        _row(ind + " - Thai policy rate", eom.strftime("%Y-%m-%d"), bot["value"][m], _val(r, eom, "th_policy"), 1e-9,
             "Bank of Thailand FM_RT_001_S3 'Interest Rates in Financial Market' (policy rate, end of month)",
             BOT_DL + "FM_RT_001_S3_ENG_ALL.XLSX", "BOT table value for the month vs dashboard daily series on the last day of that month.")
        fed = fed_changes()
        last_dec = fed.index.max()
        lo, hi = fed[last_dec]
        dash_mid = _val(r, r.index.max(), "us_mid")
        _row(ind + " - US target range midpoint (latest)", r.index.max().strftime("%Y-%m-%d"), (lo + hi) / 2, dash_mid, 1e-9,
             f"Federal Reserve 'Open Market Operations' page: latest decision {last_dec:%d %b %Y}, range {lo:.2f}-{hi:.2f}%",
             FED_URL, "Midpoint = (lower + upper) / 2 computed from the Fed's published range.")
        in_force = fed[fed.index <= eom]
        flo, fhi = in_force.iloc[-1]
        manual = bot["value"][m] - (flo + fhi) / 2
        _row(ind + " - differential (independent recalculation)", eom.strftime("%Y-%m-%d"), manual, _val(r, eom, "differential"), 1e-9,
             "BOT FM_RT_001_S3 policy rate and Federal Reserve published target range", FED_URL,
             f"Manual: {bot['value'][m]:.2f} - ({flo:.2f} + {fhi:.2f})/2 = {manual:+.3f} pp (Fed range in force since {in_force.index[-1]:%d %b %Y}).")
        # NOTE: BOT's policy-rate web page renders its figures with JavaScript, so the latest
        # decision cannot be parsed automatically; it is checked manually (VERIFICATION_REPORT.md).
    except Exception as e:
        _fail(ind, "BOT / Federal Reserve", FED_URL, e)


def check_fx():
    ind, fx = "Nominal exchange rate THB/USD", load_processed("fx")
    try:
        bot = src.parse_bot_wide_excel(src.fetch_bot_excel("FM_FX_001_S3_ENG_ALL.XLSX"), "REFERENCE RATE : US DOLLAR  (USD)")
        for m in bot.index[-3:]:
            daily = fx["thb_per_usd"][(fx.index >= m) & (fx.index < m + pd.DateOffset(months=1))]
            _row(ind + " - monthly average of daily rates", m.strftime("%b %Y"), bot["value"][m], float(daily.mean()), 0.01,
                 "Bank of Thailand FM_FX_001_S3, 'REFERENCE RATE : US DOLLAR' monthly average (THB per USD)",
                 BOT_DL + "FM_FX_001_S3_ENG_ALL.XLSX",
                 f"Mean of {len(daily)} daily dashboard observations vs BOT's published monthly average. Same quotation (THB per 1 USD). "
                 "Tolerance 0.01 THB for rounding / business-day calendar differences.")
    except Exception as e:
        _fail(ind, "BOT", BOT_DL + "FM_FX_001_S3_ENG_ALL.XLSX", e)


def check_reer():
    ind, reer = "Real Effective Exchange Rate", load_processed("reer")
    try:
        fred = src.fetch_fred("RBTHBIS")
        common = fred.index.intersection(reer["reer"].dropna().index)
        d = common.max()
        _row(ind + " - latest common month", d.strftime("%b %Y"), float(fred[d]), _val(reer, d, "reer"), 0.005,
             "FRED series RBTHBIS (BIS broad REER for Thailand, republished by the St. Louis Fed)",
             "https://fred.stlouisfed.org/series/RBTHBIS",
             "Different distribution interface (FRED) of the same official BIS statistic; BIS is the sole compiler of this index, so no fully independent publication exists.")
        diffs = (fred.reindex(common) - reer["reer"].reindex(common)).abs()
        _row(ind + " - all overlapping months (max abs. difference)", f"{len(common)} months", 0.0, float(diffs.max()), 0.005,
             "FRED RBTHBIS", "https://fred.stlouisfed.org/series/RBTHBIS", "Max abs. difference across all common months.")
    except Exception as e:
        _fail(ind, "FRED (BIS)", "https://fred.stlouisfed.org/series/RBTHBIS", e)


def check_ca():
    ind, ca = "Current account balance", load_processed("ca")
    try:
        q = src.parse_bot_wide_excel(src.fetch_bot_excel("EC_XT_049_S2_ENG_ALL.XLSX"), "Current account", sheets=("Quarterly",))
    except Exception:
        q = None
    try:
        per, latest, _prev = sdds_pair(r"BOP Current account Millions of US\$")
        qn, y = int(per[1]), int(per[3:])
        start = pd.Timestamp(y, 3 * qn - 2, 1)
        months = ca["ca_usd_mn"][(ca.index >= start) & (ca.index < start + pd.DateOffset(months=3))]
        _row(ind + " - quarterly sum vs SDDS", per, latest, float(months.sum()) if len(months) == 3 else None, 0.06,
             "Bank of Thailand SDDS National Summary Data Page (BOP current account, USD mn)", SDDS_URL,
             f"Sum of the three monthly dashboard values ({', '.join(f'{v:,.2f}' for v in months)}) in USD mn vs SDDS quarterly figure (1 dp).")
    except Exception as e:
        _fail(ind + " - SDDS", "BOT SDDS", SDDS_URL, e)
    if q is not None:
        for d in q.index[-2:]:
            months = ca["ca_usd_mn"][(ca.index >= d) & (ca.index < d + pd.DateOffset(months=3))]
            _row(ind + " - quarterly sum vs detailed BOP table", f"Q{(d.month - 1) // 3 + 1}/{d.year}", q["value"][d],
                 float(months.sum()) if len(months) == 3 else None, 0.05,
                 "Bank of Thailand EC_XT_049_S2 'Balance of Payments (US$)' (detailed, quarterly)",
                 BOT_DL + "EC_XT_049_S2_ENG_ALL.XLSX", "Sum of monthly summary-table values vs BOT's detailed quarterly BOP table (USD mn).")
    else:
        _fail(ind + " - detailed BOP", "BOT EC_XT_049_S2", BOT_DL + "EC_XT_049_S2_ENG_ALL.XLSX", "table could not be parsed")


def check_yield():
    ind, y = "10-year government bond yield", load_processed("yield10")
    try:
        frames = []
        for f in ("FM_RT_001_S2_ENG_ALL.XLSX", "FM_RT_001_S3_ENG_ALL.XLSX"):
            frames.append(src.parse_bot_wide_excel(src.fetch_bot_excel(f), "10 years", sheets=("Monthly",))["value"])
        bot = pd.concat(frames)
        bot = bot[~bot.index.duplicated(keep="last")].sort_index()
        d = bot.index.max()
        _row(ind + " - latest month in BOT table", d.strftime("%b %Y"), float(bot[d]), _val(y, d, "yield_10y"), 0.005,
             "Bank of Thailand FM_RT_001_S2/S3 'T-Bill & Government Bond Yield - 10 years'", BOT_DL + "FM_RT_001_S3_ENG_ALL.XLSX",
             "Dashboard (IMF MFS_IR, reported by BOT) vs BOT's own published table.")
        common = bot.loc["2015":].index.intersection(y["yield_10y"].dropna().index)
        diffs = (bot.reindex(common) - y["yield_10y"].reindex(common)).abs()
        _row(ind + " - all overlapping months 2015+ (max abs. difference)", f"{len(common)} months", 0.0, float(diffs.max()), 0.005,
             "Bank of Thailand FM_RT_001_S2/S3", BOT_DL + "FM_RT_001_S2_ENG_ALL.XLSX",
             f"Max abs. difference across all common months; months differing by > 0.005: {int((diffs > 0.005).sum())}.")
    except Exception as e:
        _fail(ind, "BOT", BOT_DL + "FM_RT_001_S3_ENG_ALL.XLSX", e)


CHECKS = [check_gdp, check_mpi, check_cpi, check_rates, check_fx, check_reer, check_ca, check_yield]


def run_verification() -> bool:
    ROWS.clear()
    for chk in CHECKS:
        chk()
    stamp = now_local().strftime("%Y%m%dT%H%M%S")
    fields = list(ROWS[0].keys())
    for path in (VERIFY_DIR / "verification_table.csv", VERIFY_DIR / f"verification_{stamp}.csv"):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(ROWS)
    md = ["| Indicator / check | Observation | Original source value | Dashboard value | Difference | Status | Source | Verified at |",
          "|---|---|---|---|---|---|---|---|"]
    for r in ROWS:
        link = f"[{r['original_source']}]({r['source_url']})" if r["source_url"] else r["original_source"]
        md.append(f"| {r['indicator']} | {r['observation_date']} | {r['original_source_value']} | {r['dashboard_value']} | "
                  f"{r['difference']} | **{r['status']}** | {link} | {r['verification_date']} |")
    md.append("")
    md.append("**Explanations (transformations, rounding, method):**\n")
    for i, r in enumerate(ROWS, 1):
        md.append(f"{i}. *{r['indicator']}* - {r['explanation']}")
    (VERIFY_DIR / "verification_table.md").write_text("\n".join(md), encoding="utf-8")
    (VERIFY_DIR / "verification_latest.json").write_text(json.dumps(ROWS, indent=2, ensure_ascii=False), encoding="utf-8")
    n_ok = sum(r["status"] == "VERIFIED" for r in ROWS)
    for r in ROWS:
        print(f"{r['status']:13} {r['indicator'][:68]:68} {str(r['observation_date']):12} src={r['original_source_value']} dash={r['dashboard_value']} diff={r['difference']}")
    inds = {r["indicator"].split(" - ")[0] for r in ROWS if r["status"] == "VERIFIED"}
    print(f"\n{n_ok}/{len(ROWS)} checks verified; indicators with at least one verified observation: {len(inds)}/8")
    print(f"Saved: {VERIFY_DIR / 'verification_table.csv'} and verification_table.md")
    return all(r["status"] == "VERIFIED" for r in ROWS)
