"""Command-triggered refresh of all eight indicators.

Workflow (per indicator, failures isolated):
  retrieve -> transform -> validate -> detect new/revised obs -> store
Then: snapshot, refresh log, state, outlook, dashboard bundle.

A source that fails keeps its last successfully stored dataset; the failure is
logged and shown on the dashboard. Overall status: success | partial | failed.
"""
from __future__ import annotations

import csv
import json
import shutil
import traceback

import pandas as pd

from .common import (LOG_DIR, PROCESSED_DIR, SNAPSHOT_DIR, fmt_ts, indicators,
                     now_local, settings)
from .indicators import BUILDERS
from .transforms import detect_changes, latest_observation, validate_frame

STATE_FILE = LOG_DIR / "state.json"
HISTORY_FILE = LOG_DIR / "refresh_history.json"
LOG_CSV = LOG_DIR / "refresh_log.csv"
LOG_FIELDS = ["refresh_id", "refresh_time", "indicator", "source", "status", "observations",
              "new_observations", "revised_observations", "latest_observation", "warnings", "error"]


# ------------------------------------------------------------------ storage helpers
def processed_path(ind_id: str):
    return PROCESSED_DIR / f"{ind_id}.csv"


def load_processed(ind_id: str) -> pd.DataFrame | None:
    p = processed_path(ind_id)
    if not p.exists():
        return None
    return pd.read_csv(p, index_col=0, parse_dates=True, keep_default_na=True,
                       dtype={"flag": str, "mpi_yoy_base": str})


def save_processed(ind_id: str, df: pd.DataFrame) -> None:
    out = df.copy()
    out.index.name = "date"
    out.to_csv(processed_path(ind_id), date_format="%Y-%m-%d")  # default repr = exact float round-trip


def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


# ------------------------------------------------------------------ one indicator
def refresh_indicator(cfg: dict, today: pd.Timestamp) -> tuple[dict, dict]:
    """Returns (result row, change detail). Never raises."""
    ind_id = cfg["id"]
    row = {"indicator": ind_id, "source": cfg["source_org"], "status": "failed", "observations": 0,
           "new_observations": 0, "revised_observations": 0, "latest_observation": "",
           "warnings": "", "error": ""}
    detail: dict = {}
    previous = load_processed(ind_id)
    try:
        df, meta = BUILDERS[cfg["fetcher"]]()
        v = cfg["validation"]
        df, warns = validate_frame(df, cfg["primary_value"], v["min"], v["max"], today=today)
        changes = detect_changes(previous, df, meta["value_columns"],
                                 tol=settings()["revision_tolerance"])
        save_processed(ind_id, df)
        latest = latest_observation(df, cfg["primary_value"])
        revised_dates = sorted({r["date"] for r in changes["revised"]})
        row.update(status="success", observations=int(df[cfg["primary_value"]].notna().sum()),
                   new_observations=len(changes["new"]), revised_observations=len(revised_dates),
                   latest_observation=latest.strftime("%Y-%m-%d") if latest is not None else "",
                   warnings="; ".join(warns))
        detail = {"changes": changes, "meta": {k: v for k, v in meta.items() if k != "value_columns"},
                  "first_load": previous is None}
    except Exception as e:  # noqa: BLE001 - isolate every source failure
        row["error"] = f"{type(e).__name__}: {e}"
        detail = {"traceback": traceback.format_exc(limit=3)}
        if previous is not None:  # keep last good dataset, report its latest date
            lo = latest_observation(previous, cfg["primary_value"])
            row["latest_observation"] = lo.strftime("%Y-%m-%d") if lo is not None else ""
            row["warnings"] = "source not refreshed - showing last successfully retrieved data"
        else:
            row["warnings"] = "source not refreshed and no stored data available"
    return row, detail


# ------------------------------------------------------------------ full refresh
def run_refresh(only: list[str] | None = None, build_dashboard: bool = True) -> dict:
    started = now_local()
    refresh_id = started.strftime("%Y%m%dT%H%M%S")
    today = pd.Timestamp(started.date())
    cfgs = [c for c in indicators() if not only or c["id"] in only]

    rows, details = [], {}
    for cfg in cfgs:
        print(f"  - {cfg['name']:<42}", end="", flush=True)
        row, detail = refresh_indicator(cfg, today)
        row.update(refresh_id=refresh_id, refresh_time=fmt_ts(now_local()))
        rows.append(row)
        details[cfg["id"]] = detail
        print(f"{row['status'].upper():8} obs={row['observations']:<5} new={row['new_observations']:<4} "
              f"revised={row['revised_observations']:<4} latest={row['latest_observation']}"
              + (f"  ERROR: {row['error'][:90]}" if row["error"] else ""))

    n_ok = sum(r["status"] == "success" for r in rows)
    overall = "success" if n_ok == len(rows) and not only else ("partial" if n_ok else "failed")
    if only and n_ok == len(rows):
        overall = "partial"  # a subset refresh is never a *full* refresh
    finished = now_local()

    # --- refresh log (CSV, one row per indicator per refresh)
    new_file = not LOG_CSV.exists()
    with open(LOG_CSV, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        if new_file:
            w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in LOG_FIELDS})

    # --- snapshot of stored data + change details
    snap = SNAPSHOT_DIR / refresh_id
    snap.mkdir(parents=True, exist_ok=True)
    for p in PROCESSED_DIR.glob("*.csv"):
        shutil.copy2(p, snap / p.name)
    write_json(snap / "changes.json", {"refresh_id": refresh_id, "details": details, "rows": rows})
    _prune_snapshots()

    # --- history + state
    summary = {"refresh_id": refresh_id, "started": fmt_ts(started), "finished": fmt_ts(finished),
               "status": overall, "succeeded": n_ok, "attempted": len(rows),
               "subset": only or None, "results": rows}
    history = load_json(HISTORY_FILE, [])
    history.append(summary)
    write_json(HISTORY_FILE, history)

    state = load_json(STATE_FILE, {"indicators": {}})
    state["last_attempt"] = {"time": fmt_ts(started), "refresh_id": refresh_id, "status": overall}
    if overall == "success":
        state["last_full_success"] = {"time": fmt_ts(started), "refresh_id": refresh_id}
    for r in rows:
        prev = state["indicators"].get(r["indicator"], {})
        entry = {**prev, "last_attempt": r["refresh_time"], "status": r["status"],
                 "latest_observation": r["latest_observation"], "error": r["error"],
                 "warnings": r["warnings"], "observations": r["observations"] or prev.get("observations", 0)}
        if r["status"] == "success":
            entry["last_success"] = r["refresh_time"]
            entry["meta"] = details[r["indicator"]].get("meta", {})
        state["indicators"][r["indicator"]] = entry
    state["timezone"] = settings()["timezone_label"]
    write_json(STATE_FILE, state)

    # --- human-readable timestamped log
    with open(LOG_DIR / f"refresh_{refresh_id}.log", "w", encoding="utf-8") as f:
        f.write(f"Thailand Macro dashboard refresh {refresh_id}\nStarted : {fmt_ts(started)}\n"
                f"Finished: {fmt_ts(finished)}\nOverall : {overall.upper()} ({n_ok}/{len(rows)} sources)\n\n")
        for r in rows:
            f.write(f"[{r['refresh_time']}] {r['indicator']:8} {r['status'].upper():8} source={r['source']} "
                    f"obs={r['observations']} new={r['new_observations']} revised={r['revised_observations']} "
                    f"latest={r['latest_observation']}\n")
            if r["warnings"]:
                f.write(f"      warnings: {r['warnings']}\n")
            if r["error"]:
                f.write(f"      ERROR: {r['error']}\n")

    if build_dashboard:
        from .bundle import build_bundle
        build_bundle()
    print(f"\nOverall: {overall.upper()} ({n_ok}/{len(rows)} sources) - refresh id {refresh_id}")
    return summary


def _prune_snapshots() -> None:
    keep = settings().get("max_snapshots", 0)
    if not keep:
        return
    snaps = sorted(p for p in SNAPSHOT_DIR.iterdir() if p.is_dir())
    for old in snaps[:-keep]:
        shutil.rmtree(old, ignore_errors=True)
