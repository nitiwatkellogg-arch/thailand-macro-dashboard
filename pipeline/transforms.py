"""Economic calculations, validation and change detection (pure functions)."""
from __future__ import annotations

import numpy as np
import pandas as pd


# ----------------------------------------------------------------- calculations
def yoy_growth(s: pd.Series, freq: str) -> pd.Series:
    """Year-over-year % change: (x_t / x_{t-1y} - 1) * 100.

    Uses calendar matching (the observation exactly one year earlier), NOT a
    positional shift, so a missing observation yields NaN instead of silently
    comparing with the wrong period.  freq: 'M' (monthly) or 'Q' (quarterly).
    """
    if freq not in ("M", "Q"):
        raise ValueError("freq must be 'M' or 'Q'")
    s = s.sort_index()
    prior = s.reindex(s.index - pd.DateOffset(years=1))
    prior.index = s.index
    return (s / prior - 1.0) * 100.0


def fed_midpoint(upper: pd.Series, lower: pd.Series) -> pd.Series:
    """Midpoint of the FOMC target range."""
    df = pd.concat({"u": upper, "l": lower}, axis=1).dropna()
    return (df["u"] + df["l"]) / 2.0


def carry_forward_daily(s: pd.Series, start: str | pd.Timestamp, end: str | pd.Timestamp) -> pd.Series:
    """Daily calendar series where each value stays in force until the next observation."""
    idx = pd.date_range(pd.Timestamp(start), pd.Timestamp(end), freq="D")
    s = s.sort_index()
    return s.reindex(s.index.union(idx)).ffill().reindex(idx)


def rate_differential(th: pd.Series, us_mid: pd.Series, start, end=None) -> pd.DataFrame:
    """Thai policy rate - US target midpoint, both carried forward daily.

    `end` defaults to the earlier of the two sources' last observation dates so
    the differential is never extended past what either source confirms.
    """
    if end is None:
        end = min(th.index.max(), us_mid.index.max())
    th_d = carry_forward_daily(th, start, end)
    us_d = carry_forward_daily(us_mid, start, end)
    out = pd.DataFrame({"th_policy": th_d, "us_mid": us_d})
    out["differential"] = out["th_policy"] - out["us_mid"]
    return out


def thb_per_usd(value: float, quote: str = "THB/USD") -> float:
    """Normalise to the dashboard convention: Thai baht per ONE US dollar.

    quote='THB/USD' -> value already baht per dollar.
    quote='USD/THB' -> value is dollars per baht; inverted.
    """
    if quote == "THB/USD":
        return float(value)
    if quote == "USD/THB":
        return 1.0 / float(value)
    raise ValueError(quote)


def fx_direction(prev: float, curr: float) -> str:
    """Interpretation of a THB/USD move (baht per dollar)."""
    if curr > prev:
        return "THB depreciation"
    if curr < prev:
        return "THB appreciation"
    return "unchanged"


# ----------------------------------------------------------------- validation
class ValidationError(ValueError):
    pass


def validate_frame(df: pd.DataFrame, value_col: str, vmin: float, vmax: float,
                   today: pd.Timestamp | None = None, min_obs: int = 8) -> tuple[pd.DataFrame, list[str]]:
    """Validate a processed indicator frame (DatetimeIndex).

    Returns (cleaned_df, warnings). Raises ValidationError on hard failures:
      * empty / too few observations
      * conflicting duplicate dates (same date, different values)
      * dates in the future
      * primary values outside the plausible range
      * no valid primary value at all
    Exact duplicate rows are dropped with a warning.
    """
    warnings: list[str] = []
    if df is None or df.empty:
        raise ValidationError("no observations retrieved")
    if not isinstance(df.index, pd.DatetimeIndex):
        raise ValidationError("index is not a DatetimeIndex")
    df = df.sort_index()
    dup_mask = df.index.duplicated(keep=False)
    if dup_mask.any():
        dups = df[dup_mask]
        conflicting = dups.groupby(level=0).nunique(dropna=False).gt(1).any(axis=1)
        if conflicting.any():
            raise ValidationError(f"conflicting duplicate observations on {list(conflicting[conflicting].index.strftime('%Y-%m-%d'))[:5]}")
        warnings.append(f"dropped {int(df.index.duplicated().sum())} exact duplicate observation(s)")
        df = df[~df.index.duplicated(keep="first")]
    today = today or pd.Timestamp.today().normalize()
    if (df.index > today).any():
        raise ValidationError(f"observation dated in the future: {df.index.max().date()}")
    vals = pd.to_numeric(df[value_col], errors="coerce")
    if vals.notna().sum() == 0:
        raise ValidationError(f"no valid values in {value_col}")
    if vals.notna().sum() < min_obs:
        raise ValidationError(f"only {int(vals.notna().sum())} valid observations")
    bad = vals[(vals < vmin) | (vals > vmax)]
    if not bad.empty:
        raise ValidationError(f"{len(bad)} value(s) of {value_col} outside plausible range [{vmin}, {vmax}], e.g. {bad.index[0].date()}={bad.iloc[0]:.3f}")
    n_missing = int(vals.isna().sum())
    if n_missing:
        warnings.append(f"{n_missing} missing value(s) in {value_col} (left blank, not filled)")
    return df, warnings


def latest_observation(df: pd.DataFrame, value_col: str) -> pd.Timestamp | None:
    """Date of the latest NON-missing observation of value_col."""
    s = df[value_col].dropna()
    return None if s.empty else s.index.max()


# ----------------------------------------------------------------- change detection
def detect_changes(old: pd.DataFrame | None, new: pd.DataFrame, cols: list[str],
                   tol: float = 1e-6) -> dict:
    """Compare previously stored vs newly retrieved data.

    new observations = dates present in `new` but not in `old`
    revisions        = common dates where any of `cols` differs by more than
                       tol * max(1, |old value|)  (relative for large levels, so
                       storage round-off is never reported as a revision),
                       or changed between missing and non-missing
    """
    if old is None or old.empty:
        return {"new": list(new.index.strftime("%Y-%m-%d")), "revised": [], "removed": []}
    new_dates = new.index.difference(old.index)
    removed = old.index.difference(new.index)
    common = new.index.intersection(old.index)
    revised = []
    for d in common:
        for c in cols:
            a = old.at[d, c] if c in old.columns else np.nan
            b = new.at[d, c] if c in new.columns else np.nan
            a_na, b_na = pd.isna(a), pd.isna(b)
            if a_na != b_na or (not a_na and abs(float(a) - float(b)) > tol * max(1.0, abs(float(a)))):
                revised.append({"date": d.strftime("%Y-%m-%d"), "column": c,
                                "old": None if a_na else float(a), "new": None if b_na else float(b)})
    return {"new": list(new_dates.strftime("%Y-%m-%d")), "revised": revised,
            "removed": list(removed.strftime("%Y-%m-%d"))}
