"""Builds web/data.js - the single data file the dashboard reads.

Written as `window.DASHBOARD_DATA = {...}` so the page works both from the
local server and when index.html is opened directly from disk.
"""
from __future__ import annotations

import json
import math

from .common import WEB_DIR, fmt_ts, indicators, now_local, settings
from .outlook import build_outlook
from .refresh import HISTORY_FILE, STATE_FILE, load_json, load_processed


def _clean(v):
    if v is None:
        return None
    if isinstance(v, float):
        return None if math.isnan(v) else round(v, 6)
    return v


def build_bundle() -> dict:
    series = {}
    for cfg in indicators():
        df = load_processed(cfg["id"])
        if df is None:
            continue
        cols = {"date": [d.strftime("%Y-%m-%d") for d in df.index]}
        for c in df.columns:
            cols[c] = [_clean(x) if not isinstance(x, str) else x for x in df[c].tolist()]
        series[cfg["id"]] = cols
    outlook = build_outlook()
    history = load_json(HISTORY_FILE, [])
    bundle = {
        "generated_at": fmt_ts(now_local()),
        "timezone": settings()["timezone_label"],
        "default_start": settings()["default_sample_start"],
        "indicators": indicators(),
        "series": series,
        "state": load_json(STATE_FILE, {}),
        "history": [{k: v for k, v in h.items()} for h in history[-30:]][::-1],
        "outlook": outlook,
        "inflation_target": settings()["outlook"]["bot_inflation_target"],
    }
    js = "window.DASHBOARD_DATA = " + json.dumps(bundle, ensure_ascii=False, separators=(",", ":"), default=str) + ";\n"
    (WEB_DIR / "data.js").write_text(js, encoding="utf-8")
    (WEB_DIR.parent / "data" / "outlook_latest.json").write_text(
        json.dumps(outlook, indent=2, ensure_ascii=False), encoding="utf-8")
    return bundle
