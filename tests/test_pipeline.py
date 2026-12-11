"""Offline unit tests for calculations, validation, parsers and refresh failure handling."""
import io
import json
import sys
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import refresh as R  # noqa: E402
from pipeline import sources as src  # noqa: E402
from pipeline.transforms import (ValidationError, carry_forward_daily, detect_changes,  # noqa: E402
                                 fed_midpoint, fx_direction, latest_observation, rate_differential,
                                 thb_per_usd, validate_frame, yoy_growth)

Q = lambda *d: pd.DatetimeIndex([pd.Timestamp(x) for x in d])  # noqa: E731


# ------------------------------------------------------------------ GDP growth
def test_gdp_yoy_matches_formula():
    idx = pd.date_range("2024-01-01", periods=8, freq="QS")
    lv = pd.Series([100, 102, 104, 106, 103, 105, 107, 110.0], index=idx)
    g = yoy_growth(lv, "Q")
    assert g.iloc[:4].isna().all()
    assert g["2025-01-01"] == pytest.approx((103 / 100 - 1) * 100)
    assert g["2025-10-01"] == pytest.approx((110 / 106 - 1) * 100)


def test_gdp_yoy_missing_quarter_gives_nan_not_wrong_comparison():
    lv = pd.Series([100, 102, 104, 106, 103, 107.0],
                   index=Q("2024-01-01", "2024-04-01", "2024-07-01", "2024-10-01", "2025-01-01", "2025-07-01"))
    g = yoy_growth(lv, "Q")  # 2025-Q2 is missing
    assert g["2025-07-01"] == pytest.approx((107 / 104 - 1) * 100)  # compares with 2024-Q3, not a shifted row


def test_gdp_yoy_against_published_nesdc_values():
    # NESDC Table 2 levels (THB mn): 2025-Q3 2,712,849 and 2026-Q3 2,790,652 -> published 2.9%
    lv = pd.Series([2712849.0, 2790652.0], index=Q("2025-07-01", "2026-07-01"))
    assert round(yoy_growth(lv, "Q")["2026-07-01"], 1) == 2.9


# ------------------------------------------------------------------ CPI inflation
def test_cpi_inflation_formula():
    idx = pd.date_range("2025-01-01", periods=13, freq="MS")
    cpi = pd.Series(np.linspace(100, 103, 13), index=idx)
    inf = yoy_growth(cpi, "M")
    assert inf.iloc[:12].isna().all()
    assert inf.iloc[12] == pytest.approx((103 / 100 - 1) * 100)


def test_cpi_inflation_against_moc_published():
    # MOC published May 2026 index 103.20 and YoY 2.79% (verified in VERIFICATION_REPORT.md);
    # construct the year-earlier index implied by the unrounded rate and check the rounded result.
    cpi = pd.Series([103.20 / 1.0278845, 103.20], index=Q("2025-05-01", "2026-05-01"))
    assert round(yoy_growth(cpi, "M")["2026-05-01"], 2) == 2.79


def test_yoy_rejects_bad_frequency():
    with pytest.raises(ValueError):
        yoy_growth(pd.Series([1.0], index=Q("2025-01-01")), "D")


# ------------------------------------------------------------------ interest-rate differential
def test_fed_midpoint():
    up = pd.Series([4.00, 4.25], index=Q("2025-01-01", "2025-02-01"))
    lo = pd.Series([3.75, 4.00], index=Q("2025-01-01", "2025-02-01"))
    assert list(fed_midpoint(up, lo)) == [3.875, 4.125]


def test_differential_sign_and_carry_forward():
    th = pd.Series([1.25, 1.00], index=Q("2026-01-01", "2026-02-25"))        # BOT cut on 25 Feb
    us = pd.Series([3.625, 3.875], index=Q("2025-12-11", "2026-03-01"))      # Fed move 1 Mar
    df = rate_differential(th, us, start="2026-01-01", end="2026-03-05")
    assert df.loc["2026-02-24", "th_policy"] == 1.25                          # carried forward
    assert df.loc["2026-02-25", "differential"] == pytest.approx(1.00 - 3.625)
    assert df.loc["2026-03-05", "differential"] == pytest.approx(1.00 - 3.875)
    assert (df["differential"] < 0).all()                                     # Thai rate below US rate -> negative


def test_differential_positive_when_thai_rate_higher():
    th = pd.Series([3.0], index=Q("2020-01-01"))
    us = pd.Series([0.125], index=Q("2020-01-01"))
    assert rate_differential(th, us, "2020-01-01", "2020-01-03")["differential"].iloc[-1] == pytest.approx(2.875)


def test_differential_not_extended_beyond_earliest_source():
    th = pd.Series([1.0], index=Q("2026-01-01"))
    us = pd.Series([3.875, 3.875], index=Q("2026-01-01", "2026-01-31"))
    th.loc[pd.Timestamp("2026-01-10")] = 1.0
    df = rate_differential(th.sort_index(), us, start="2026-01-01")
    assert df.index.max() == pd.Timestamp("2026-01-10")


def test_carry_forward_daily_calendar():
    s = pd.Series([2.0, 1.5], index=Q("2025-01-01", "2025-01-04"))
    cf = carry_forward_daily(s, "2025-01-01", "2025-01-05")
    assert list(cf) == [2.0, 2.0, 2.0, 1.5, 1.5]


# ------------------------------------------------------------------ exchange-rate quotation convention
def test_thb_per_usd_convention():
    assert thb_per_usd(33.84, "THB/USD") == 33.84
    assert thb_per_usd(1 / 33.84, "USD/THB") == pytest.approx(33.84)
    with pytest.raises(ValueError):
        thb_per_usd(1.0, "EUR/THB")


def test_fx_increase_means_baht_depreciation():
    assert fx_direction(33.0, 34.0) == "THB depreciation"
    assert fx_direction(34.0, 33.0) == "THB appreciation"
    assert fx_direction(33.0, 33.0) == "unchanged"


# ------------------------------------------------------------------ missing / duplicate observations, validation
def _frame(vals, dates):
    return pd.DataFrame({"v": vals}, index=pd.DatetimeIndex(pd.to_datetime(dates)))


def test_missing_values_warn_and_are_not_filled():
    dates = pd.date_range("2024-01-01", periods=10, freq="MS")
    df, warns = validate_frame(_frame([1, 2, np.nan, 4, 5, 6, 7, 8, 9, 10], dates), "v", 0, 100)
    assert any("missing" in w for w in warns)
    assert np.isnan(df["v"].iloc[2])


def test_exact_duplicates_dropped():
    dates = list(pd.date_range("2024-01-01", periods=9, freq="MS")) + [pd.Timestamp("2024-09-01")]
    df, warns = validate_frame(_frame([1, 2, 3, 4, 5, 6, 7, 8, 9, 9], dates), "v", 0, 100)
    assert df.index.is_unique and len(df) == 9
    assert any("duplicate" in w for w in warns)


def test_conflicting_duplicates_rejected():
    dates = list(pd.date_range("2024-01-01", periods=9, freq="MS")) + [pd.Timestamp("2024-09-01")]
    with pytest.raises(ValidationError, match="conflicting duplicate"):
        validate_frame(_frame([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], dates), "v", 0, 100)


def test_out_of_range_and_future_and_empty_rejected():
    dates = pd.date_range("2024-01-01", periods=10, freq="MS")
    with pytest.raises(ValidationError, match="outside plausible range"):
        validate_frame(_frame([1] * 9 + [500], dates), "v", 0, 100)
    with pytest.raises(ValidationError, match="future"):
        validate_frame(_frame(range(10), dates), "v", 0, 100, today=pd.Timestamp("2024-05-01"))
    with pytest.raises(ValidationError, match="no observations"):
        validate_frame(pd.DataFrame({"v": []}), "v", 0, 100)


# ------------------------------------------------------------------ latest observation date accuracy
def test_latest_observation_skips_trailing_missing():
    df = _frame([1.0, 2.0, np.nan], ["2026-07-01", "2026-08-01", "2026-09-01"])
    assert latest_observation(df, "v") == pd.Timestamp("2026-08-01")


@pytest.mark.parametrize("period,expected", [
    ("2026-11-17", "2026-11-17"), ("2026-10", "2026-10-01"), ("2026-M08", "2026-08-01"),
    ("2026-Q3", "2026-07-01"), ("2026-Q1", "2026-01-01")])
def test_period_parsing(period, expected):
    assert src.parse_period(period) == pd.Timestamp(expected)


def _xlsx(rows, sheet="Monthly"):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet
    for r in rows:
        ws.append(r)
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def test_bot_parser_latest_date_and_flags():
    rows = [["Bank of Thailand"], ["title"], ["unit"], ["Last Updated : "], ["Retrieved"],
            ["", "", "JUL 2026 ", "AUG 2026 p", "SEP 2026 p"],
            ["1", "Exports (f.o.b.)", 1, 2, 3],
            ["5", "Current account balance", 698.03, 2351.78, -1625.78]]
    df = src.parse_bot_wide_excel(_xlsx(rows), "Current account balance")
    assert df.index.max() == pd.Timestamp("2026-09-01")
    assert df.loc["2026-09-01", "value"] == -1625.78 and df.loc["2026-09-01", "flag"] == "p"


def test_bot_parser_quarterly_headers():
    rows = [["x"], ["x"], ["x"], ["x"], ["x"], ["", "", "Q1/2026 p", "Q2/2026 p"], ["1", "Current account", 7905.97, -12218.79]]
    df = src.parse_bot_wide_excel(_xlsx(rows, "Quarterly"), "Current account", sheets=("Quarterly",))
    assert list(df.index) == [pd.Timestamp("2026-01-01"), pd.Timestamp("2026-04-01")]


def test_nesdc_parser_year_labels_and_columns():
    rows = [["Table 2"], [None], [None], [None],
            [None, "Expenditure on gross domestic product (CVM) (14)", None, "Gross domestic product (CVM) (15)"],
            ["2020r", 1, None, 10253998], ["Q1", 999, None, 2784621], ["Q2", 999, None, 2343831],
            ["2026p1", None, None, None], ["Q1r", 999, None, 3102739], ["Q3", 999, None, 2790652],
            ["Note : Chain volume series are not additive.", None, None, None]]
    df = src.parse_nesdc_table(_xlsx(rows, "Table 2"), "Table 2")
    assert df.loc["2020-04-01", "value"] == 2343831          # 2020r year label recognised
    assert df.loc["2026-07-01", "value"] == 2790652          # not the expenditure-side column
    assert df.index.max() == pd.Timestamp("2026-07-01")
    assert df.loc["2026-01-01", "flag"] == "r"


def test_oie_parser_buddhist_era_and_preliminary():
    months = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.*"]   # Jan..Sep, Sep preliminary
    rows = [["title"], ["1. index"], ["(2564=100)"],
            ["ผลิตภัณฑ์", None, None, "น้ำหนัก", 2569] + [None] * 8
            + ["% Change เทียบกับเดือนก่อน", "% Change เทียบกับเดือนเดียวกันของปีก่อน"],
            [None, None, None, None] + months + [None, None],
            ["", "", "ดัชนีรวมยังไม่ได้ปรับฤดูกาล", "100.00", 1, 2, 3, 4, 5, 6, 99.16, 100.38, 101.37, 0.99, 2.05]]
    df = src.parse_oie_mpi(_xlsx(rows, "รายเดือน"))
    assert df.index.max() == pd.Timestamp("2026-09-01")      # B.E. 2569 -> 2026
    assert df.loc["2026-09-01", "flag"] == "p"
    assert df.attrs["published_yoy"] == 2.05


# ------------------------------------------------------------------ change detection
def test_detect_new_and_revised():
    old = _frame([1.0, 2.0], ["2026-01-01", "2026-02-01"])
    new = _frame([1.0, 2.5, 3.0], ["2026-01-01", "2026-02-01", "2026-03-01"])
    ch = detect_changes(old, new, ["v"])
    assert ch["new"] == ["2026-03-01"]
    assert ch["revised"] == [{"date": "2026-02-01", "column": "v", "old": 2.0, "new": 2.5}]


def test_storage_roundoff_is_not_a_revision_but_real_revision_is():
    old = _frame([2386444.034, 2.5], ["2014-01-01", "2014-04-01"])
    new = _frame([2386444.033978027, 2.5], ["2014-01-01", "2014-04-01"])
    assert detect_changes(old, new, ["v"])["revised"] == []           # float round-off only
    new2 = _frame([2386444.034, 2.6], ["2014-01-01", "2014-04-01"])
    assert len(detect_changes(old, new2, ["v"])["revised"]) == 1      # genuine 0.1 revision detected


def test_processed_csv_roundtrip_keeps_precision(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "PROCESSED_DIR", tmp_path)
    df = pd.DataFrame({"v": [2386444.033978027, 1 / 3]}, index=pd.DatetimeIndex(["2014-01-01", "2014-04-01"]))
    R.save_processed("x", df)
    back = R.load_processed("x")
    assert detect_changes(df, back, ["v"], tol=0)["revised"] == []


def test_no_change_when_source_has_no_new_release():
    old = _frame([1.0, 2.0], ["2026-01-01", "2026-02-01"])
    ch = detect_changes(old, old.copy(), ["v"])
    assert ch["new"] == [] and ch["revised"] == []


# ------------------------------------------------------------------ refresh failure handling
@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    for name in ("processed", "snapshots", "logs"):
        (tmp_path / name).mkdir()
    monkeypatch.setattr(R, "PROCESSED_DIR", tmp_path / "processed")
    monkeypatch.setattr(R, "SNAPSHOT_DIR", tmp_path / "snapshots")
    monkeypatch.setattr(R, "LOG_DIR", tmp_path / "logs")
    monkeypatch.setattr(R, "STATE_FILE", tmp_path / "logs" / "state.json")
    monkeypatch.setattr(R, "HISTORY_FILE", tmp_path / "logs" / "history.json")
    monkeypatch.setattr(R, "LOG_CSV", tmp_path / "logs" / "log.csv")
    cfgs = [{"id": "good", "name": "Good", "source_org": "A", "fetcher": "build_good", "primary_value": "v",
             "validation": {"min": 0, "max": 100}},
            {"id": "bad", "name": "Bad", "source_org": "B", "fetcher": "build_bad", "primary_value": "v",
             "validation": {"min": 0, "max": 100}}]
    monkeypatch.setattr(R, "indicators", lambda: cfgs)
    dates = pd.date_range("2024-01-01", periods=12, freq="MS")

    def good():
        return pd.DataFrame({"v": np.arange(12.0)}, index=dates), {"value_columns": ["v"]}

    def bad():
        raise src.FetchError("HTTP 503 from https://example.invalid")
    monkeypatch.setattr(R, "BUILDERS", {"build_good": good, "build_bad": bad})
    return tmp_path


def test_refresh_failure_keeps_last_good_data_and_continues(sandbox):
    previous = pd.DataFrame({"v": [5.0] * 10}, index=pd.date_range("2023-01-01", periods=10, freq="MS"))
    R.save_processed("bad", previous)
    summary = R.run_refresh(build_dashboard=False)
    res = {r["indicator"]: r for r in summary["results"]}
    assert res["good"]["status"] == "success"                       # other sources still refreshed
    assert res["bad"]["status"] == "failed" and "503" in res["bad"]["error"]
    assert summary["status"] == "partial"                            # partial, not full success
    kept = R.load_processed("bad")
    assert kept["v"].tolist() == [5.0] * 10                           # last good dataset retained
    assert res["bad"]["latest_observation"] == "2023-10-01"
    state = json.loads((sandbox / "logs" / "state.json").read_text(encoding="utf-8"))
    assert "last_full_success" not in state                          # partial refresh is not a full success
    assert state["indicators"]["bad"]["status"] == "failed"
    log = (sandbox / "logs" / "log.csv").read_text(encoding="utf-8")
    assert "HTTP 503" in log                                         # error recorded in refresh log


def test_full_success_and_second_refresh_reports_no_new_obs(sandbox, monkeypatch):
    monkeypatch.setattr(R, "BUILDERS", {"build_good": R.BUILDERS["build_good"], "build_bad": R.BUILDERS["build_good"]})
    first = R.run_refresh(build_dashboard=False)
    assert first["status"] == "success"
    import time
    time.sleep(1.1)  # distinct refresh id
    second = R.run_refresh(build_dashboard=False)
    assert second["status"] == "success"
    assert all(r["new_observations"] == 0 and r["revised_observations"] == 0 for r in second["results"])
    state = json.loads((sandbox / "logs" / "state.json").read_text(encoding="utf-8"))
    assert state["last_full_success"]["refresh_id"] == second["refresh_id"]
