"""Compare the two most recent refresh snapshots (or any two by id)."""
from __future__ import annotations

import pandas as pd

from .common import SNAPSHOT_DIR, indicators, settings
from .transforms import detect_changes


def list_snapshots() -> list[str]:
    return sorted(p.name for p in SNAPSHOT_DIR.iterdir() if p.is_dir())


def _load(snap: str, ind_id: str) -> pd.DataFrame | None:
    p = SNAPSHOT_DIR / snap / f"{ind_id}.csv"
    return pd.read_csv(p, index_col=0, parse_dates=True, dtype={"flag": str, "mpi_yoy_base": str}) if p.exists() else None


def compare(old_id: str | None = None, new_id: str | None = None) -> dict:
    snaps = list_snapshots()
    if len(snaps) < 2 and not (old_id and new_id):
        return {"error": f"Need at least two refresh snapshots to compare (found {len(snaps)})."}
    new_id = new_id or snaps[-1]
    old_id = old_id or snaps[snaps.index(new_id) - 1]
    report = {"old": old_id, "new": new_id, "indicators": []}
    for cfg in indicators():
        old, new = _load(old_id, cfg["id"]), _load(new_id, cfg["id"])
        pv = cfg["primary_value"]
        entry = {"id": cfg["id"], "name": cfg["name"], "unit": cfg["unit"]}
        if new is None:
            entry["note"] = "no data in newer snapshot"
            report["indicators"].append(entry)
            continue
        cols = [c for c in new.columns if pd.api.types.is_numeric_dtype(new[c])]
        ch = detect_changes(old, new, cols, tol=settings()["revision_tolerance"])
        ln = new[pv].dropna()
        lo = old[pv].dropna() if old is not None else pd.Series(dtype=float)
        entry.update({
            "latest_new": {"date": ln.index[-1].strftime("%Y-%m-%d"), "value": float(ln.iloc[-1])} if len(ln) else None,
            "latest_old": {"date": lo.index[-1].strftime("%Y-%m-%d"), "value": float(lo.iloc[-1])} if len(lo) else None,
            "new_observations": [{"date": d, "value": _v(new, d, pv)} for d in ch["new"]],
            "revisions": [r for r in ch["revised"] if r["column"] == pv],
            "revisions_other_columns": len([r for r in ch["revised"] if r["column"] != pv]),
        })
        report["indicators"].append(entry)
    return report


def _v(df, d, col):
    v = df.at[pd.Timestamp(d), col]
    return None if pd.isna(v) else float(v)


def format_report(rep: dict) -> str:
    if "error" in rep:
        return rep["error"]
    lines = [f"Changes between refresh {rep['old']} and {rep['new']}", ""]
    for e in rep["indicators"]:
        lines.append(f"## {e['name']} ({e['unit']})")
        if e.get("note"):
            lines.append(f"   {e['note']}")
            continue
        lo, ln = e["latest_old"], e["latest_new"]
        if lo and ln and (lo["date"] != ln["date"]):
            lines.append(f"   Latest observation moved {lo['date']} -> {ln['date']}: {lo['value']:.3f} -> {ln['value']:.3f}")
        elif ln:
            lines.append(f"   Latest observation unchanged: {ln['date']} = {ln['value']:.3f}")
        n = e["new_observations"]
        lines.append(f"   New observations: {len(n)}" + (f" ({n[0]['date']} .. {n[-1]['date']})" if n else ""))
        rv = e["revisions"]
        lines.append(f"   Revised observations (headline series): {len(rv)}")
        for r in rv[:8]:
            lines.append(f"      {r['date']}: {r['old']} -> {r['new']}")
        if len(rv) > 8:
            lines.append(f"      ... {len(rv) - 8} more")
        if e["revisions_other_columns"]:
            lines.append(f"   Revisions in supporting columns: {e['revisions_other_columns']}")
    return "\n".join(lines)
