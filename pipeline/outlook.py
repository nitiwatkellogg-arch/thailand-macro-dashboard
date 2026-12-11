"""Transparent, rule-based economic assessment from the stored data.

Every assessment states: the rule, the comparison period, the values used.
'Observed' statements describe data; 'interpretation' statements are clearly
labelled economic reasoning (associations, not proven causation). No forecasts.
"""
from __future__ import annotations

import pandas as pd

from .common import settings
from .refresh import load_processed


def _fmt_m(d: pd.Timestamp) -> str:
    return d.strftime("%b %Y")


def _fmt_q(d: pd.Timestamp) -> str:
    return f"{d.year}-Q{(d.month - 1) // 3 + 1}"


def _fmt_d(d: pd.Timestamp) -> str:
    return d.strftime("%d %b %Y")


def _asof(s: pd.Series, when: pd.Timestamp) -> tuple[pd.Timestamp, float] | None:
    """Latest observation on or before `when`."""
    s = s.dropna()
    s = s[s.index <= when]
    return None if s.empty else (s.index[-1], float(s.iloc[-1]))


def _direction(delta: float, band: float, up: str, down: str, flat: str = "broadly unchanged") -> str:
    if delta > band:
        return up
    if delta < -band:
        return down
    return flat


def build_outlook() -> dict:
    cfg = settings()["outlook"]
    band = cfg["flat_band_pp"]
    lo_t, hi_t = cfg["bot_inflation_target"]
    items: list[dict] = []
    facts: dict = {}

    def add(topic, status, statement, comparison, rule):
        items.append({"topic": topic, "status": status, "statement": statement,
                      "comparison": comparison, "rule": rule, "type": "observed"})

    # 1. growth
    gdp = load_processed("gdp")
    if gdp is not None and gdp["gdp_yoy"].notna().sum() >= 2:
        s = gdp["gdp_yoy"].dropna()
        (d1, v1), (d0, v0) = (s.index[-1], s.iloc[-1]), (s.index[-2], s.iloc[-2])
        st = _direction(v1 - v0, band, "accelerating", "slowing")
        add("Economic growth", st,
            f"Real GDP grew {v1:.1f}% YoY in {_fmt_q(d1)}, versus {v0:.1f}% in {_fmt_q(d0)} ({v1 - v0:+.1f} pp).",
            f"{_fmt_q(d1)} vs {_fmt_q(d0)} (YoY growth rates)",
            f"accelerating if YoY rate rose by more than {band} pp; slowing if it fell by more than {band} pp")
        facts["gdp"] = (st, v1, d1)

    # 2. manufacturing
    mpi = load_processed("mpi")
    if mpi is not None and mpi["mpi_yoy"].notna().any():
        s = mpi["mpi_yoy"].dropna()
        d1, v1 = s.index[-1], s.iloc[-1]
        avg3 = s.iloc[-3:].mean()
        st = "expanding" if v1 > 0 else ("contracting" if v1 < 0 else "flat")
        add("Manufacturing activity", f"{st} year over year",
            f"MPI was {v1:+.1f}% YoY in {_fmt_m(d1)}; 3-month average {avg3:+.1f}% YoY.",
            f"{_fmt_m(d1)} vs {_fmt_m(d1 - pd.DateOffset(years=1))}",
            "expanding if MPI YoY growth > 0; contracting if < 0")
        facts["mpi"] = (st, v1, d1)

    # 3. inflation
    cpi = load_processed("cpi")
    if cpi is not None and cpi["cpi_yoy"].notna().sum() >= 2:
        s = cpi["cpi_yoy"].dropna()
        (d1, v1), (d0, v0) = (s.index[-1], s.iloc[-1]), (s.index[-2], s.iloc[-2])
        st = _direction(v1 - v0, band, "rising", "falling")
        pos = "below" if v1 < lo_t else ("above" if v1 > hi_t else "within")
        add("Inflation", st,
            f"Headline CPI inflation was {v1:.2f}% in {_fmt_m(d1)} vs {v0:.2f}% in {_fmt_m(d0)}; "
            f"{pos} BOT's {lo_t:g}-{hi_t:g}% target range.",
            f"{_fmt_m(d1)} vs {_fmt_m(d0)}",
            f"rising/falling if the inflation rate changed by more than {band} pp month on month")
        facts["cpi"] = (st, v1, d1, pos)

    # 4-5. monetary policy & differential
    rates = load_processed("rates")
    if rates is not None and not rates.empty:
        end = rates.index.max()
        yr = end - pd.DateOffset(years=1)
        th_now, th_yr = rates["th_policy"].iloc[-1], _asof(rates["th_policy"], yr)[1]
        us_now, us_yr = rates["us_mid"].iloc[-1], _asof(rates["us_mid"], yr)[1]
        st = _direction(th_now - th_yr, 1e-9, "tightening", "easing", "unchanged")
        changes = rates["th_policy"].diff().fillna(0)
        last_chg = changes[changes != 0]
        last_txt = (f" Last change: {last_chg.iloc[-1] * 100:+.0f} bp effective {_fmt_d(last_chg.index[-1])}."
                    if not last_chg.empty else "")
        add("Monetary policy (BOT)", st,
            f"BOT policy rate {th_now:.2f}% on {_fmt_d(end)} vs {th_yr:.2f}% a year earlier "
            f"({(th_now - th_yr) * 100:+.0f} bp).{last_txt} US target midpoint {us_now:.3f}% vs {us_yr:.3f}% "
            f"({(us_now - us_yr) * 100:+.0f} bp).",
            f"{_fmt_d(end)} vs {_fmt_d(yr)}",
            "easing if the policy rate is lower than 12 months earlier; tightening if higher")
        facts["policy"] = (st, th_now, th_yr)
        d_now = rates["differential"].iloc[-1]
        d3 = _asof(rates["differential"], end - pd.DateOffset(months=3))[1]
        d12 = _asof(rates["differential"], yr)[1]
        wid = _direction(abs(d_now) - abs(d12), 1e-9, "widening", "narrowing", "unchanged")
        add("Interest rate differential", wid,
            f"Thailand-US differential {d_now:+.3f} pp on {_fmt_d(end)} (3 months earlier {d3:+.3f} pp; "
            f"12 months earlier {d12:+.3f} pp). "
            + ("Thai policy rate is BELOW the US rate." if d_now < 0 else
               "Thai policy rate is ABOVE the US rate." if d_now > 0 else "Rates are equal."),
            f"{_fmt_d(end)} vs {_fmt_d(yr)} (absolute size of the gap)",
            "widening if the absolute gap is larger than 12 months earlier; narrowing if smaller")
        facts["diff"] = (wid, d_now, d12)

    # 6. baht
    fx = load_processed("fx")
    if fx is not None and not fx.empty:
        s = fx["thb_per_usd"].dropna()
        d1, v1 = s.index[-1], s.iloc[-1]
        dm, vm = _asof(s, d1 - pd.DateOffset(months=1))
        dy, vy = _asof(s, d1 - pd.DateOffset(years=1))
        pm, py = (v1 / vm - 1) * 100, (v1 / vy - 1) * 100
        fb = cfg["flat_band_fx_pct"]
        st_y = _direction(py, fb, "depreciating", "appreciating", "broadly stable")
        st_m = _direction(pm, fb, "depreciating", "appreciating", "broadly stable")
        add("Thai baht (vs USD)", f"{st_y} over 12 months; {st_m} over 1 month",
            f"THB/USD {v1:.3f} on {_fmt_d(d1)}: {pm:+.2f}% vs {_fmt_d(dm)} ({vm:.3f}); {py:+.2f}% vs {_fmt_d(dy)} "
            f"({vy:.3f}). Higher THB/USD = baht depreciation.",
            f"{_fmt_d(d1)} vs {_fmt_d(dm)} and {_fmt_d(dy)}",
            f"depreciating if THB per USD rose by more than {fb}%; appreciating if it fell by more than {fb}%")
        facts["fx"] = (st_y, py, st_m, pm)

    # 7. REER
    reer = load_processed("reer")
    if reer is not None and not reer.empty:
        s = reer["reer"].dropna()
        d1, v1 = s.index[-1], s.iloc[-1]
        dy, vy = _asof(s, d1 - pd.DateOffset(years=1))
        py = (v1 / vy - 1) * 100
        st = _direction(py, cfg["flat_band_index_pct"], "real appreciation", "real depreciation", "broadly stable")
        add("International competitiveness (REER)", st,
            f"BIS broad REER {v1:.2f} (2020=100) in {_fmt_m(d1)}, {py:+.2f}% vs {_fmt_m(dy)} ({vy:.2f}).",
            f"{_fmt_m(d1)} vs {_fmt_m(dy)}",
            "real appreciation (potentially weaker price competitiveness) if REER rose; real depreciation if it fell")
        facts["reer"] = (st, py)

    # 8. current account
    ca = load_processed("ca")
    if ca is not None and len(ca["ca_usd_bn"].dropna()) >= 24:
        s = ca["ca_usd_bn"].dropna()
        d1, v1 = s.index[-1], s.iloc[-1]
        sum12, sum12_prev = s.iloc[-12:].sum(), s.iloc[-24:-12].sum()
        st = "surplus" if v1 > 0 else "deficit"
        st12 = "surplus" if sum12 > 0 else "deficit"
        add("External balance", f"monthly {st}; 12-month {st12}",
            f"Current account {v1:+.2f} USD bn in {_fmt_m(d1)}. 12-month sum to {_fmt_m(d1)}: {sum12:+.1f} USD bn "
            f"(previous 12 months: {sum12_prev:+.1f} USD bn).",
            f"{_fmt_m(d1)}; 12 months to {_fmt_m(d1)} vs prior 12 months",
            "surplus if balance > 0, deficit if < 0 (monthly and rolling 12-month sum)")
        facts["ca"] = (st, v1, st12, sum12, sum12_prev)

    # 9. bond yields
    y = load_processed("yield10")
    if y is not None and not y.empty:
        s = y["yield_10y"].dropna()
        d1, v1 = s.index[-1], s.iloc[-1]
        d3, v3 = _asof(s, d1 - pd.DateOffset(months=3))
        dy, vy = _asof(s, d1 - pd.DateOffset(years=1))
        st = _direction(v1 - v3, band, "rising", "falling")
        add("Financial conditions (10Y yield)", st,
            f"10-year government bond yield {v1:.2f}% in {_fmt_m(d1)} vs {v3:.2f}% in {_fmt_m(d3)} "
            f"({(v1 - v3) * 100:+.0f} bp) and {vy:.2f}% in {_fmt_m(dy)} ({(v1 - vy) * 100:+.0f} bp).",
            f"{_fmt_m(d1)} vs {_fmt_m(d3)} (3 months)",
            f"rising/falling if the yield changed by more than {band} pp over 3 months")
        facts["yield"] = (st, v1 - vy, v1 - v3)

    return {"assessments": items, "overall": _overall(facts),
            "disclaimer": "Rule-based description of the latest published data. Statements labelled "
                          "'interpretation' describe economic linkages and associations; they are not forecasts "
                          "and do not establish causation."}


def _overall(f: dict) -> list[dict]:
    """Compose the overall assessment from rule outcomes (no free-form generation)."""
    out = []
    if "gdp" in f:
        st, v, d = f["gdp"]
        txt = f"Growth: real GDP expanded {v:.1f}% YoY in {_fmt_q(d)} and was {st}."
        if "mpi" in f:
            txt += f" Manufacturing output was {f['mpi'][0]} ({f['mpi'][1]:+.1f}% YoY in {_fmt_m(f['mpi'][2])})."
        out.append({"type": "observed", "text": txt})
    if "cpi" in f and "policy" in f:
        st, v, d, pos = f["cpi"]
        pst, now, yr = f["policy"]
        txt = (f"Prices and policy: inflation ({v:.2f}% in {_fmt_m(d)}) was {pos} the 1-3% target and {st}; "
               f"BOT's stance over the past 12 months was {pst} ({yr:.2f}% -> {now:.2f}%).")
        out.append({"type": "observed", "text": txt})
        if pos == "below" and pst == "easing":
            out.append({"type": "interpretation", "text":
                        "Inflation below the target range is consistent with the room BOT has used to ease policy "
                        "in support of growth."})
    if "diff" in f and "fx" in f:
        wid, d_now, d12 = f["diff"]
        st_y, py, _, _ = f["fx"]
        out.append({"type": "observed", "text":
                    f"International finance: the Thailand-US policy differential is {d_now:+.2f} pp ({wid} versus "
                    f"{d12:+.2f} pp a year earlier) while the baht was {st_y} against the USD over 12 months "
                    f"({py:+.2f}% in THB per USD)."})
        if d_now < 0 and st_y == "appreciating":
            txt = ("The baht strengthened even though Thai policy rates are below US rates - a negative carry "
                   "for holding THB. This indicates that factors other than the rate differential")
            if "ca" in f and f["ca"][3] > 0:
                txt += " (such as the current-account surplus)"
            txt += " and broad US-dollar movements weighed more heavily on the exchange rate over this period."
            out.append({"type": "interpretation", "text": txt})
        elif d_now < 0 and st_y == "depreciating":
            out.append({"type": "interpretation", "text":
                        "Baht weakness alongside a negative rate differential is consistent with carry-trade "
                        "incentives favouring USD assets, although other drivers may also contribute."})
    if "reer" in f:
        st, py = f["reer"]
        txt = f"Competitiveness: the REER showed {st} ({py:+.2f}% over 12 months)"
        txt += (", implying some loss of relative price competitiveness." if st == "real appreciation" else
                ", implying improved relative price competitiveness." if st == "real depreciation" else ".")
        out.append({"type": "observed" if st == "broadly stable" else "interpretation", "text": txt})
    if "ca" in f:
        st, v, st12, s12, s12p = f["ca"]
        out.append({"type": "observed", "text":
                    f"External position: the 12-month current-account balance was a {st12} of {s12:+.1f} USD bn "
                    f"(prior 12 months {s12p:+.1f} USD bn)."})
    if "yield" in f and "policy" in f:
        st, d12, d3 = f["yield"]
        pst = f["policy"][0]
        txt = f"Financial conditions: the 10-year yield was {st} over three months ({d3 * 100:+.0f} bp; {d12 * 100:+.0f} bp over 12 months)."
        out.append({"type": "observed", "text": txt})
        if pst == "easing" and d12 > 0:
            out.append({"type": "interpretation", "text":
                        "Long-term yields rose over the year despite policy easing, steepening the curve. This is "
                        "consistent with factors other than the policy rate - such as term premia, government bond "
                        "supply or global (US Treasury) yields - influencing long-end financing costs."})
        elif pst == "easing" and d12 < 0:
            out.append({"type": "interpretation", "text":
                        "Lower long-term yields alongside policy easing indicate that easier monetary conditions "
                        "have passed through to long-term financing costs."})
    return out
