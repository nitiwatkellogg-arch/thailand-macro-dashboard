"""Shared paths, configuration loading, HTTP access and time helpers."""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"
RAW_DIR = DATA_DIR / "raw"
ARCHIVE_DIR = DATA_DIR / "archive"          # frozen historical files (old MPI base years)
SNAPSHOT_DIR = DATA_DIR / "snapshots"
VERIFY_DIR = DATA_DIR / "verification"
LOG_DIR = ROOT / "logs"
WEB_DIR = ROOT / "web"

for _d in (PROCESSED_DIR, RAW_DIR, ARCHIVE_DIR, SNAPSHOT_DIR, VERIFY_DIR, LOG_DIR):
    _d.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def settings() -> dict:
    with open(CONFIG_DIR / "settings.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache(maxsize=1)
def indicators() -> list[dict]:
    with open(CONFIG_DIR / "indicators.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)["indicators"]


def indicator(ind_id: str) -> dict:
    for ind in indicators():
        if ind["id"] == ind_id:
            return ind
    raise KeyError(ind_id)


def local_tz() -> timezone:
    s = settings()
    return timezone(timedelta(hours=s["timezone_offset_hours"]), "ICT")


def now_local() -> datetime:
    return datetime.now(local_tz()).replace(microsecond=0)


def fmt_ts(dt: datetime) -> str:
    """ISO-8601 timestamp with explicit UTC offset, e.g. 2026-11-25T14:03:11+07:00."""
    return dt.isoformat()


class FetchError(RuntimeError):
    """Raised when a source cannot be retrieved or parsed."""


def http_get(url: str, *, headers: dict | None = None, params: dict | None = None) -> requests.Response:
    """GET with retries. Raises FetchError on persistent failure or non-200."""
    s = settings()["http"]
    h = {"User-Agent": s["user_agent"]}
    if headers:
        h.update(headers)
    last_err: Exception | None = None
    for attempt in range(s["retries"] + 1):
        try:
            r = requests.get(url, headers=h, params=params, timeout=s["timeout_seconds"])
            if r.status_code == 200:
                return r
            last_err = FetchError(f"HTTP {r.status_code} from {url}")
            if r.status_code in (401, 403, 404):
                break  # not transient
        except requests.RequestException as e:  # network / timeout
            last_err = e
        if attempt < s["retries"]:
            time.sleep(2 * (attempt + 1))
    raise FetchError(f"Could not retrieve {url}: {last_err}")
