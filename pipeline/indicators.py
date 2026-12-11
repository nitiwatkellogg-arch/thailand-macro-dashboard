"""One builder per headline indicator.

Each builder downloads from the configured source, applies the documented
transformation and returns (DataFrame indexed by date, meta dict).
Builders never fabricate or fill values: missing stays missing.
"""
from __future__ import annotations

import pandas as pd

from . import sources as src
from .common import RAW_DIR, indicator, settings
from .transforms import fed_midpoint, rate_differential, yoy_growth


def _start() -> str:
    return settings()["fetch_start"]


def _save_raw(name: str, content: bytes | str) -> str:
    p = RAW_DIR / name
    if isinstance(content, str):
        p.write_text(content, encoding="utf-8")
    else:
        p.write_bytes(content)
    return str(p.relative_to(RAW_DIR.parent.parent))


# --------------------------------------------------------------------- GDP
def build_gdp():
    cfg = indicator("gdp")
    url, title = src.resolve_nesdc_qgdp_url(cfg["data_url"], cfg["feed_item_pattern"],
                                            RAW_DIR / "nesdc_qgdp_source.json")
    content = src.fetch_nesdc_workbook(url)
    raw = _save_raw("nesdc_qgdp_latest.xlsx", content)
    lv = src.parse_nesdc_table(content, "Table 2")
    pub = src.parse_nesdc_table(content, cfg["published_yoy_sheet"])
    lv = lv[lv.index >= pd.Timestamp(_start()) - pd.DateOffset(years=1)]
    df = pd.DataFrame({"real_gdp_thb_mn": lv["value"]})
    df["gdp_yoy"] = yoy_growth(df["real_gdp_thb_mn"], "Q")
    df["nesdc_published_yoy"] = pub["value"].reindex(df.index)
    df["flag"] = lv["flag"]
    df = df[df.index >= pd.Timestamp(_start())]
    return df, {"source_file": url, "source_item": title, "raw_file": raw,
                "value_columns": ["real_gdp_thb_mn", "gdp_yoy"]}


# --------------------------------------------------------------------- MPI
def build_mpi():
    cfg = indicator("mpi")
    content = src.fetch_oie_current(cfg["data_url"])
    raw = _save_raw("oie_mpi_Prodidx1_latest.xlsx", content)
    cur = src.parse_oie_mpi(content)
    segments = {"2021": cur["value"]}
    for key, url in cfg["archive_urls"].items():
        old = src.parse_oie_mpi(src.oie_archive_workbook(url, key))
        segments[key.replace("base", "")] = old["value"]
    df = pd.DataFrame({f"mpi_{k}": s for k, s in segments.items()}).sort_index()
    df = df[df.index >= pd.Timestamp(_start())]
    # YoY: newest base year in which both t and t-12 exist (never across bases)
    yoy = {k: yoy_growth(s, "M") for k, s in segments.items()}
    order = sorted(segments, reverse=True)
    vals, bases = [], []
    for d in df.index:
        chosen = next((k for k in order if d in yoy[k].index and pd.notna(yoy[k].get(d))), None)
        vals.append(yoy[chosen][d] if chosen else float("nan"))
        bases.append(chosen or "")
    df["mpi_yoy"] = vals
    df["mpi_yoy_base"] = bases
    df["flag"] = cur["flag"].reindex(df.index).fillna("")
    return df, {"source_file": cfg["data_url"], "raw_file": raw,
                "published_yoy_latest": cur.attrs.get("published_yoy"),
                "value_columns": [c for c in df.columns if c.startswith("mpi_") and c != "mpi_yoy_base"]}


# --------------------------------------------------------------------- CPI
def build_cpi():
    cfg = indicator("cpi")
    start = (pd.Timestamp(_start()) - pd.DateOffset(years=1)).strftime("%Y-%m-%d")
    s = src.fetch_imf(cfg["data_url"], start)
    df = pd.DataFrame({"cpi_index": s})
    df["cpi_yoy"] = yoy_growth(df["cpi_index"], "M")
    df = df[df.index >= pd.Timestamp(_start())]
    return df, {"source_file": cfg["data_url"], "value_columns": ["cpi_index", "cpi_yoy"]}


# --------------------------------------------------------------------- policy rates
def build_rates():
    cfg = indicator("rates")
    start = (pd.Timestamp(_start()) - pd.DateOffset(years=2)).strftime("%Y-%m-%d")
    th = src.fetch_bis(cfg["data_url"].split("?")[0] + "?format=csv", start)
    upper, lower = src.fetch_fred("DFEDTARU"), src.fetch_fred("DFEDTARL")
    us = fed_midpoint(upper, lower)
    df = rate_differential(th, us, start=_start())
    df["us_upper"] = upper.reindex(df.index).ffill()
    df["us_lower"] = lower.reindex(df.index).ffill()
    df = df[["th_policy", "us_lower", "us_upper", "us_mid", "differential"]]
    return df, {"source_file": f"{cfg['data_url']} ; FRED DFEDTARU, DFEDTARL",
                "th_last_obs": th.index.max().strftime("%Y-%m-%d"),
                "us_last_obs": us.index.max().strftime("%Y-%m-%d"),
                "value_columns": ["th_policy", "us_mid", "differential"]}


# --------------------------------------------------------------------- FX
def build_fx():
    cfg = indicator("fx")
    s = src.fetch_bis(cfg["data_url"].split("?")[0] + "?format=csv", _start())
    df = pd.DataFrame({"thb_per_usd": s})
    return df, {"source_file": cfg["data_url"], "value_columns": ["thb_per_usd"]}


# --------------------------------------------------------------------- REER
def build_reer():
    cfg = indicator("reer")
    s = src.fetch_bis(cfg["data_url"].split("?")[0] + "?format=csv", _start()[:7])
    df = pd.DataFrame({"reer": s})
    return df, {"source_file": cfg["data_url"], "value_columns": ["reer"]}


# --------------------------------------------------------------------- current account
def build_ca():
    cfg = indicator("ca")
    content = src.fetch_bot_excel("EC_XT_047_S3_ENG_ALL.XLSX")
    raw = _save_raw("bot_EC_XT_047_S3_latest.xlsx", content)
    p = src.parse_bot_wide_excel(content, "Current account balance")
    p = p[p.index >= pd.Timestamp(_start())]
    df = pd.DataFrame({"ca_usd_mn": p["value"], "ca_usd_bn": p["value"] / 1000.0, "flag": p["flag"]})
    return df, {"source_file": cfg["data_url"], "raw_file": raw, "value_columns": ["ca_usd_mn"]}


# --------------------------------------------------------------------- 10Y yield
def build_yield10():
    cfg = indicator("yield10")
    s = src.fetch_imf(cfg["data_url"], _start())
    df = pd.DataFrame({"yield_10y": s})
    return df, {"source_file": cfg["data_url"], "value_columns": ["yield_10y"]}


BUILDERS = {name: fn for name, fn in globals().items() if name.startswith("build_")}
