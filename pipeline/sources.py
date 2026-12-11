"""Source-specific retrieval and parsing.

Each `parse_*` function is pure (bytes/text in, pandas object out) so it can be
unit-tested offline. Each `fetch_*` function downloads and then parses.
"""
from __future__ import annotations

import io
import re
import zipfile

import openpyxl
import pandas as pd

from .common import ARCHIVE_DIR, FetchError, http_get

# ---------------------------------------------------------------- period parsing
_MONTHS_EN = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}
_MONTHS_TH = {m: i for i, m in enumerate(
    ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."], 1)}


def parse_period(p: str) -> pd.Timestamp:
    """Parse SDMX-style periods: 2026-11-17, 2026-10, 2026-M08, 2026-Q3.

    Monthly/quarterly periods map to the FIRST day of the period
    (quarter Q3 -> 1 July), which is the convention used throughout the dashboard.
    """
    p = str(p).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p):
        return pd.Timestamp(p)
    m = re.fullmatch(r"(\d{4})-M?(\d{1,2})", p)
    if m:
        return pd.Timestamp(int(m.group(1)), int(m.group(2)), 1)
    m = re.fullmatch(r"(\d{4})-Q([1-4])", p)
    if m:
        return pd.Timestamp(int(m.group(1)), 3 * int(m.group(2)) - 2, 1)
    raise ValueError(f"Unrecognised period: {p!r}")


# ---------------------------------------------------------------- BIS
def parse_bis_csv(text: str) -> pd.Series:
    df = pd.read_csv(io.StringIO(text))
    if not {"TIME_PERIOD", "OBS_VALUE"} <= set(df.columns):
        raise FetchError("BIS CSV missing TIME_PERIOD/OBS_VALUE columns")
    df = df[["TIME_PERIOD", "OBS_VALUE"]].dropna()
    s = pd.Series(pd.to_numeric(df["OBS_VALUE"], errors="coerce").values,
                  index=[parse_period(p) for p in df["TIME_PERIOD"]], name="value")
    return s.dropna().sort_index()


def fetch_bis(url: str, start: str) -> pd.Series:
    r = http_get(url, params={"startPeriod": start})
    return parse_bis_csv(r.text)


# ---------------------------------------------------------------- IMF SDMX 3.0
IMF_CSV_ACCEPT = "application/vnd.sdmx.data+csv;version=2.0.0"


def parse_imf_csv(text: str) -> pd.Series:
    df = pd.read_csv(io.StringIO(text))
    if df.empty:
        raise FetchError("IMF returned no observations")
    if not {"TIME_PERIOD", "OBS_VALUE"} <= set(df.columns):
        raise FetchError("IMF CSV missing TIME_PERIOD/OBS_VALUE columns")
    keycols = [c for c in ("INDICATOR", "TYPE_OF_TRANSFORMATION", "COICOP_1999", "PRICE_TYPE", "S_ADJUSTMENT")
               if c in df.columns]
    if keycols and df[keycols].drop_duplicates().shape[0] > 1:
        raise FetchError("IMF query matched more than one series")
    s = pd.Series(pd.to_numeric(df["OBS_VALUE"], errors="coerce").values,
                  index=[parse_period(p) for p in df["TIME_PERIOD"]], name="value")
    return s.dropna().sort_index()


def fetch_imf(url: str, start: str) -> pd.Series:
    """`url` is the full data URL incl. dataflow and key (see indicators.yaml)."""
    start_period = pd.Timestamp(start).strftime("%Y-%m")
    r = http_get(url + f"?c[TIME_PERIOD]=ge:{start_period}&attributes=none&measures=all",
                 headers={"Accept": IMF_CSV_ACCEPT})
    return parse_imf_csv(r.text)


# ---------------------------------------------------------------- FRED (fredgraph CSV, no key needed)
def parse_fred_csv(text: str) -> pd.Series:
    df = pd.read_csv(io.StringIO(text))
    if df.shape[1] != 2:
        raise FetchError("Unexpected FRED CSV layout")
    s = pd.Series(pd.to_numeric(df.iloc[:, 1], errors="coerce").values,
                  index=pd.to_datetime(df.iloc[:, 0]), name="value")
    return s.dropna().sort_index()


def fetch_fred(series_id: str) -> pd.Series:
    r = http_get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": series_id})
    return parse_fred_csv(r.text)


# ---------------------------------------------------------------- Bank of Thailand legacy Excel
_BOT_PERIOD = re.compile(r"^\s*([A-Z]{3}|Q[1-4])[\s/]+(\d{4})\s*([a-z]*)\s*$")   # 'SEP 2026 p' or 'Q2/2026 p'


def _bot_period_start(tok: str, year: str) -> pd.Timestamp:
    if tok.startswith("Q"):
        return pd.Timestamp(int(year), 3 * int(tok[1]) - 2, 1)
    return pd.Timestamp(int(year), _MONTHS_EN[tok], 1)


def parse_bot_wide_excel(content: bytes, row_label: str,
                         sheets=("Monthly", "Monthly (2)")) -> pd.DataFrame:
    """Parse a BOT 'wide' statistics workbook (periods across columns).

    Returns DataFrame indexed by month start with columns: value, flag
    (flag = BOT's suffix such as 'p' preliminary or 'r' revised, '' otherwise).
    """
    wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    out: dict[pd.Timestamp, tuple] = {}
    found = False
    for name in sheets:
        if name not in wb.sheetnames:
            continue
        rows = list(wb[name].iter_rows(values_only=True))
        hdr_idx = next((i for i, r in enumerate(rows[:15])
                        if any(isinstance(c, str) and _BOT_PERIOD.match(c) for c in r)), None)
        if hdr_idx is None:
            continue
        hdr = rows[hdr_idx]
        target = next((r for r in rows[hdr_idx + 1:]
                       if len(r) > 1 and isinstance(r[1], str) and r[1].strip().lower() == row_label.lower()), None)
        if target is None:
            continue
        found = True
        for col, h in enumerate(hdr):
            m = _BOT_PERIOD.match(h) if isinstance(h, str) else None
            if not m or col >= len(target):
                continue
            v = target[col]
            if isinstance(v, (int, float)):
                out[_bot_period_start(m.group(1), m.group(2))] = (float(v), m.group(3))
    if not found:
        raise FetchError(f"Row '{row_label}' not found in BOT workbook")
    df = pd.DataFrame.from_dict(out, orient="index", columns=["value", "flag"]).sort_index()
    return df


BOT_DOWNLOAD = "https://app.bot.or.th/BTWS_STAT/statistics/DownloadFile.aspx?file="


def fetch_bot_excel(filename: str) -> bytes:
    r = http_get(BOT_DOWNLOAD + filename)
    if r.content[:2] != b"PK":
        raise FetchError(f"BOT file {filename} is not an Excel workbook (site may have changed)")
    return r.content


# ---------------------------------------------------------------- NESDC QGDP workbook
def parse_nesdc_table(content: bytes, sheet: str, col_header: str = "Gross domestic product (CVM)") -> pd.DataFrame:
    """Parse a NESDC QGDP table (years down column A, quarters Q1..Q4 beneath).

    Column A holds a year row (1993, '2024p', '2025p1', ...) followed by
    'Q1'..'Q4' rows ('Q1r' = revised). Returns DataFrame indexed by quarter
    start date with columns value, flag ('r', 'p' from year label, or '').
    """
    wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    if sheet not in wb.sheetnames:
        raise FetchError(f"NESDC workbook has no sheet '{sheet}'")
    rows = list(wb[sheet].iter_rows(values_only=True))
    # Header must START with the label: 'Expenditure on gross domestic product (CVM)'
    # is a different (expenditure-side) column and must not match.
    def _is_target(c) -> bool:
        return isinstance(c, str) and c.strip().lower().startswith(col_header.lower())
    hdr_idx = next((i for i, r in enumerate(rows[:15]) if any(_is_target(c) for c in r)), None)
    if hdr_idx is None:
        raise FetchError(f"Column '{col_header}' not found in NESDC sheet '{sheet}'")
    col = next(i for i, c in enumerate(rows[hdr_idx]) if _is_target(c))
    out, year, year_flag = {}, None, ""
    for r in rows[hdr_idx + 1:]:
        a = r[0]
        if a is None:
            continue
        a_s = str(a).strip()
        ym = re.fullmatch(r"(\d{4})\s*([pr])?\d*", a_s)   # 2019, 2020r, 2024p, 2025p1
        if ym:
            year, year_flag = int(ym.group(1)), (ym.group(2) or "")
            continue
        qm = re.fullmatch(r"Q([1-4])\s*([a-z]*)", a_s)
        if qm and year is not None and col < len(r) and isinstance(r[col], (int, float)):
            flag = qm.group(2) or year_flag
            out[pd.Timestamp(year, 3 * int(qm.group(1)) - 2, 1)] = (float(r[col]), flag)
    if not out:
        raise FetchError(f"No quarterly observations parsed from NESDC sheet '{sheet}'")
    return pd.DataFrame.from_dict(out, orient="index", columns=["value", "flag"]).sort_index()


def resolve_nesdc_qgdp_url(feed_url: str, item_pattern: str, cache_file) -> tuple[str, str]:
    """Find the newest 'All tables QGDP' Excel via NESDC's RSS feed.

    Returns (download_url, item_title). Falls back to the cached URL if the
    feed no longer lists the item.
    """
    import json
    try:
        feed = http_get(feed_url).text
        items = re.findall(r"<item>.*?<title>(.*?)</title>.*?<link>(.*?)</link>", feed, re.S)
        match = next(((t, l) for t, l in items if item_pattern.lower() in t.lower()), None)
        if match:
            title, page = match
            html = http_get(page.strip()).text
            m = re.search(r'href="([^"]*\?p=\d+&(?:amp;)?ddl=\d+)"', html)
            if m:
                url = m.group(1).replace("&amp;", "&")
                cache_file.write_text(json.dumps({"url": url, "title": title, "page": page}), encoding="utf-8")
                return url, title
    except FetchError:
        pass
    if cache_file.exists():
        c = json.loads(cache_file.read_text(encoding="utf-8"))
        return c["url"], c["title"] + " (cached link)"
    raise FetchError("Could not locate the NESDC QGDP Excel file via the RSS feed")


def fetch_nesdc_workbook(url: str) -> bytes:
    r = http_get(url)
    if r.content[:2] != b"PK":
        raise FetchError("NESDC download is not an Excel workbook")
    return r.content


# ---------------------------------------------------------------- OIE MPI workbook
OIE_TOTAL_NSA = "ดัชนีรวมยังไม่ได้ปรับฤดูกาล"


def parse_oie_mpi(content: bytes, row_label: str = OIE_TOTAL_NSA) -> pd.DataFrame:
    """Parse OIE 'Prodidx1.xlsx' monthly sheet (first sheet).

    Layout: a header row holding Buddhist-Era years (only on each January column),
    the next row holding Thai month abbreviations ('ก.ย.*' = preliminary),
    then product rows; column C holds the product label.
    Returns DataFrame indexed by month start: value, flag ('p' if starred), plus
    attribute `published_yoy` (OIE's own YoY % for the latest month, if present).
    """
    wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    mrow_idx = next(i for i, r in enumerate(rows[:12])
                    if sum(1 for c in r if isinstance(c, str) and c.strip().rstrip("*") in _MONTHS_TH) >= 6)
    years, months = rows[mrow_idx - 1], rows[mrow_idx]
    target = next((r for r in rows[mrow_idx + 1:]
                   if len(r) > 2 and isinstance(r[2], str) and r[2].strip() == row_label), None)
    if target is None:
        raise FetchError(f"Row '{row_label}' not found in OIE workbook")
    out, year = {}, None
    yoy_col = None
    for col in range(len(months)):
        y = years[col] if col < len(years) else None
        if isinstance(y, (int, float)) and y > 2400:
            year = int(y) - 543  # Buddhist Era -> CE
        if isinstance(y, str) and "เดือนเดียวกันของปีก่อน" in y:
            yoy_col = col
        m = months[col]
        if not (isinstance(m, str) and m.strip().rstrip("*") in _MONTHS_TH) or year is None:
            continue
        v = target[col] if col < len(target) else None
        if isinstance(v, str):
            try:
                v = float(v)
            except ValueError:
                v = None
        if isinstance(v, (int, float)):
            out[pd.Timestamp(year, _MONTHS_TH[m.strip().rstrip("*")], 1)] = (float(v), "p" if "*" in m else "")
    df = pd.DataFrame.from_dict(out, orient="index", columns=["value", "flag"]).sort_index()
    df.attrs["published_yoy"] = (float(target[yoy_col]) if yoy_col is not None
                                 and isinstance(target[yoy_col], (int, float)) else None)
    return df


def fetch_oie_current(url: str) -> bytes:
    r = http_get(url)
    if r.content[:2] != b"PK":
        raise FetchError("OIE MPI file is not an Excel workbook")
    return r.content


def oie_archive_workbook(url: str, key: str) -> bytes:
    """Historical OIE base-year files are frozen; download once and cache in data/archive."""
    cached = ARCHIVE_DIR / f"oie_mpi_{key}_Prodidx1.xlsx"
    if cached.exists():
        return cached.read_bytes()
    r = http_get(url)
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        name = next(n for n in z.namelist() if n.lower().endswith("prodidx1.xlsx"))
        data = z.read(name)
    cached.write_bytes(data)
    return data
