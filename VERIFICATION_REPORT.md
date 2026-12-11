# Verification Report — Thailand Macroeconomic & International Finance Monitor

*Deliverable 3 — evidence of verification and refresh. Generated 2026-11-25 12:48 (ICT, UTC+07:00).*

## 1. Verification approach

- **Independence.** Every dashboard value is compared with a *different* official publication from
  the one it was retrieved from: e.g. NESDC levels → BOT SDDS page; IMF-distributed CPI → the Ministry
  of Commerce's own Excel file; IMF-distributed bond yield → BOT's own statistical table; BIS daily FX
  → BOT's monthly reference-rate table; BOT monthly current account → BOT SDDS page and BOT's
  detailed quarterly BOP table. Re-reading the same API response is never counted as verification.
- **Transformations are recomputed independently** from the original levels (GDP YoY, CPI YoY,
  MPI YoY, Fed midpoint and the TH–US differential), and compared with the publisher's own growth
  rates where one exists (NESDC Table 2.1, MOC YoY sheet, OIE % change column).
- **Status rules.** `VERIFIED` = the comparison ran and the difference is within the stated rounding
  tolerance. `MISMATCH` = ran but disagreed. `NOT VERIFIED` = the comparison could not be completed.
  The check is automated in `pipeline/verify.py` (`python dashboard.py verify`).
- **Result: 25/25 automated checks VERIFIED; all 8 indicators have at least one verified
  observation; 0 mismatches.** One additional manual check (BOT policy rate, §3) also agreed.

## 2. Verification table (automated, `data/verification/verification_table.csv`)

| Indicator / check | Observation | Original source value | Dashboard value | Difference | Status | Source | Verified at |
|---|---|---|---|---|---|---|---|
| Real GDP growth - real GDP level | Q3/2026 | 2790.7 | 2790.652 | -0.048 | **VERIFIED** | [Bank of Thailand SDDS National Summary Data Page (cites NESDC)](https://www.bot.or.th/en/statistics/sdds.html) | 2026-11-25T22:46:44+07:00 |
| Real GDP growth - real GDP level (previous quarter) | Q2/2026 | 2855.4 | 2855.352 | -0.048 | **VERIFIED** | [Bank of Thailand SDDS National Summary Data Page (cites NESDC)](https://www.bot.or.th/en/statistics/sdds.html) | 2026-11-25T22:46:44+07:00 |
| Real GDP growth - YoY (independent recalculation) | Q3/2026 | 2.867944 | 2.867944 | 0.0 | **VERIFIED** | Recalculated from NESDC levels | 2026-11-25T22:46:44+07:00 |
| Real GDP growth - YoY vs NESDC published growth | Q3/2026 | 2.9 | 2.9 | 0.0 | **VERIFIED** | [NESDC QGDP Table 2.1 (published y-o-y growth, 1 decimal)](https://www.nesdc.go.th/en/info/quarterly-gross-domestic-product-qgdp-en/) | 2026-11-25T22:46:44+07:00 |
| Real GDP growth - YoY all quarters 2015-latest (max abs. difference) | 47 quarters | 0.0 | 0.0 | 0.0 | **VERIFIED** | [NESDC QGDP Table 2.1](https://www.nesdc.go.th/en/info/quarterly-gross-domestic-product-qgdp-en/) | 2026-11-25T22:46:44+07:00 |
| Manufacturing Production Index - index level (2021=100) | Sep/26 | 101.4 | 101.370974 | -0.029026 | **VERIFIED** | [Bank of Thailand SDDS National Summary Data Page (cites OIE)](https://www.bot.or.th/en/statistics/sdds.html) | 2026-11-25T22:46:44+07:00 |
| Manufacturing Production Index - index level (previous month) | Aug/26 | 100.4 | 100.379206 | -0.020794 | **VERIFIED** | [Bank of Thailand SDDS National Summary Data Page (cites OIE)](https://www.bot.or.th/en/statistics/sdds.html) | 2026-11-25T22:46:44+07:00 |
| Manufacturing Production Index - YoY vs OIE published % change | Sep 2026 | 2.049278 | 2.049278 | 0.0 | **VERIFIED** | [OIE Prodidx1.xlsx column '% Change vs same month of previous year'](https://www.oie.go.th/view/1/mpi/TH-TH) | 2026-11-25T22:46:54+07:00 |
| Headline CPI inflation - CPI index (2023=100) | May 2026 | 103.2 | 103.2 | 0.0 | **VERIFIED** | [Ministry of Commerce / TPSO public file Th_CPI_COICOP2018.xlsx (sheet 'Index', Thailand, Total)](https://uploads.tpso.go.th/economic/pdf/Th_CPI_COICOP2018.xlsx) | 2026-11-25T22:47:01+07:00 |
| Headline CPI inflation - YoY vs MOC published inflation | May 2026 | 2.79 | 2.79 | 0.0 | **VERIFIED** | [MOC / TPSO Th_CPI_COICOP2018.xlsx (sheet 'YoY')](https://uploads.tpso.go.th/economic/pdf/Th_CPI_COICOP2018.xlsx) | 2026-11-25T22:47:01+07:00 |
| Headline CPI inflation - YoY (independent recalculation) | May 2026 | 2.788845 | 2.788845 | 0.0 | **VERIFIED** | Recalculated from CPI index | 2026-11-25T22:47:01+07:00 |
| Headline CPI inflation - index, all overlapping months (max abs. difference) | 40 months | 0.0 | 0.0 | 0.0 | **VERIFIED** | [MOC / TPSO Th_CPI_COICOP2018.xlsx](https://uploads.tpso.go.th/economic/pdf/Th_CPI_COICOP2018.xlsx) | 2026-11-25T22:47:01+07:00 |
| Thailand-US interest rate differential - Thai policy rate | 2026-02-28 | 1.0 | 1.0 | 0.0 | **VERIFIED** | [Bank of Thailand FM_RT_001_S3 'Interest Rates in Financial Market' (policy rate, end of month)](https://app.bot.or.th/BTWS_STAT/statistics/DownloadFile.aspx?file=FM_RT_001_S3_ENG_ALL.XLSX) | 2026-11-25T22:47:06+07:00 |
| Thailand-US interest rate differential - US target range midpoint (latest) | 2026-11-12 | 3.875 | 3.875 | 0.0 | **VERIFIED** | [Federal Reserve 'Open Market Operations' page: latest decision 17 Sep 2026, range 3.75-4.00%](https://www.federalreserve.gov/monetarypolicy/openmarket.htm) | 2026-11-25T22:47:09+07:00 |
| Thailand-US interest rate differential - differential (independent recalculation) | 2026-02-28 | -2.625 | -2.625 | 0.0 | **VERIFIED** | [BOT FM_RT_001_S3 policy rate and Federal Reserve published target range](https://www.federalreserve.gov/monetarypolicy/openmarket.htm) | 2026-11-25T22:47:09+07:00 |
| Nominal exchange rate THB/USD - monthly average of daily rates | Aug 2026 | 33.0149 | 33.011599 | -0.003301 | **VERIFIED** | [Bank of Thailand FM_FX_001_S3, 'REFERENCE RATE : US DOLLAR' monthly average (THB per USD)](https://app.bot.or.th/BTWS_STAT/statistics/DownloadFile.aspx?file=FM_FX_001_S3_ENG_ALL.XLSX) | 2026-11-25T22:47:20+07:00 |
| Nominal exchange rate THB/USD - monthly average of daily rates | Sep 2026 | 33.2216 | 33.215203 | -0.006397 | **VERIFIED** | [Bank of Thailand FM_FX_001_S3, 'REFERENCE RATE : US DOLLAR' monthly average (THB per USD)](https://app.bot.or.th/BTWS_STAT/statistics/DownloadFile.aspx?file=FM_FX_001_S3_ENG_ALL.XLSX) | 2026-11-25T22:47:20+07:00 |
| Nominal exchange rate THB/USD - monthly average of daily rates | Oct 2026 | 33.6447 | 33.648591 | 0.003891 | **VERIFIED** | [Bank of Thailand FM_FX_001_S3, 'REFERENCE RATE : US DOLLAR' monthly average (THB per USD)](https://app.bot.or.th/BTWS_STAT/statistics/DownloadFile.aspx?file=FM_FX_001_S3_ENG_ALL.XLSX) | 2026-11-25T22:47:20+07:00 |
| Real Effective Exchange Rate - latest common month | Oct 2026 | 97.17 | 97.17 | 0.0 | **VERIFIED** | [FRED series RBTHBIS (BIS broad REER for Thailand, republished by the St. Louis Fed)](https://fred.stlouisfed.org/series/RBTHBIS) | 2026-11-25T22:47:23+07:00 |
| Real Effective Exchange Rate - all overlapping months (max abs. difference) | 166 months | 0.0 | 0.0 | 0.0 | **VERIFIED** | [FRED RBTHBIS](https://fred.stlouisfed.org/series/RBTHBIS) | 2026-11-25T22:47:23+07:00 |
| Current account balance - quarterly sum vs SDDS | Q2/2026 | -12218.8 | -12218.79 | 0.01 | **VERIFIED** | [Bank of Thailand SDDS National Summary Data Page (BOP current account, USD mn)](https://www.bot.or.th/en/statistics/sdds.html) | 2026-11-25T22:47:29+07:00 |
| Current account balance - quarterly sum vs detailed BOP table | Q1/2026 | 7905.97 | 7905.98 | 0.01 | **VERIFIED** | [Bank of Thailand EC_XT_049_S2 'Balance of Payments (US$)' (detailed, quarterly)](https://app.bot.or.th/BTWS_STAT/statistics/DownloadFile.aspx?file=EC_XT_049_S2_ENG_ALL.XLSX) | 2026-11-25T22:47:29+07:00 |
| Current account balance - quarterly sum vs detailed BOP table | Q2/2026 | -12218.79 | -12218.79 | 0.0 | **VERIFIED** | [Bank of Thailand EC_XT_049_S2 'Balance of Payments (US$)' (detailed, quarterly)](https://app.bot.or.th/BTWS_STAT/statistics/DownloadFile.aspx?file=EC_XT_049_S2_ENG_ALL.XLSX) | 2026-11-25T22:47:29+07:00 |
| 10-year government bond yield - latest month in BOT table | Feb 2026 | 1.88 | 1.88 | 0.0 | **VERIFIED** | [Bank of Thailand FM_RT_001_S2/S3 'T-Bill & Government Bond Yield - 10 years'](https://app.bot.or.th/BTWS_STAT/statistics/DownloadFile.aspx?file=FM_RT_001_S3_ENG_ALL.XLSX) | 2026-11-25T22:47:38+07:00 |
| 10-year government bond yield - all overlapping months 2015+ (max abs. difference) | 134 months | 0.0 | 0.0 | 0.0 | **VERIFIED** | [Bank of Thailand FM_RT_001_S2/S3](https://app.bot.or.th/BTWS_STAT/statistics/DownloadFile.aspx?file=FM_RT_001_S2_ENG_ALL.XLSX) | 2026-11-25T22:47:38+07:00 |

**Explanations (transformations, rounding, method):**

1. *Real GDP growth - real GDP level* - Dashboard level (NESDC Table 2, THB mn) /1,000 vs BOT SDDS figure (THB bn, 1 decimal). Rounding tolerance 0.05 bn.
2. *Real GDP growth - real GDP level (previous quarter)* - As above, previous quarter shown on the SDDS page.
3. *Real GDP growth - YoY (independent recalculation)* - Manual: (2,790,652 / 2,712,849 - 1) x 100 = 2.8679% vs dashboard YoY.
4. *Real GDP growth - YoY vs NESDC published growth* - Dashboard YoY rounded to 1 decimal vs NESDC's published rate. Full-sample check also run: see 'GDP YoY all quarters'.
5. *Real GDP growth - YoY all quarters 2015-latest (max abs. difference)* - Maximum absolute difference between dashboard YoY (rounded to 1 dp) and NESDC published YoY across all quarters.
6. *Manufacturing Production Index - index level (2021=100)* - Dashboard OIE index vs SDDS value rounded to 1 decimal.
7. *Manufacturing Production Index - index level (previous month)* - As above, previous month.
8. *Manufacturing Production Index - YoY vs OIE published % change* - Independent recalculation from OIE levels = 2.049278%; compared with OIE's own published YoY column.
9. *Headline CPI inflation - CPI index (2023=100)* - Dashboard index (retrieved via IMF SDMX) vs MOC's own published index. Latest month present in both.
10. *Headline CPI inflation - YoY vs MOC published inflation* - Dashboard YoY (computed from index) rounded to 2 dp vs MOC published YoY (2 dp); tolerance allows for MOC computing YoY from unrounded indices.
11. *Headline CPI inflation - YoY (independent recalculation)* - Manual: (103.2 / 100.4 - 1) x 100 = 2.7888%.
12. *Headline CPI inflation - index, all overlapping months (max abs. difference)* - Max abs. difference across every month available in both sources.
13. *Thailand-US interest rate differential - Thai policy rate* - BOT table value for the month vs dashboard daily series on the last day of that month.
14. *Thailand-US interest rate differential - US target range midpoint (latest)* - Midpoint = (lower + upper) / 2 computed from the Fed's published range.
15. *Thailand-US interest rate differential - differential (independent recalculation)* - Manual: 1.00 - (3.50 + 3.75)/2 = -2.625 pp (Fed range in force since 11 Dec 2025).
16. *Nominal exchange rate THB/USD - monthly average of daily rates* - Mean of 21 daily dashboard observations vs BOT's published monthly average. Same quotation (THB per 1 USD). Tolerance 0.01 THB for rounding / business-day calendar differences.
17. *Nominal exchange rate THB/USD - monthly average of daily rates* - Mean of 22 daily dashboard observations vs BOT's published monthly average. Same quotation (THB per 1 USD). Tolerance 0.01 THB for rounding / business-day calendar differences.
18. *Nominal exchange rate THB/USD - monthly average of daily rates* - Mean of 22 daily dashboard observations vs BOT's published monthly average. Same quotation (THB per 1 USD). Tolerance 0.01 THB for rounding / business-day calendar differences.
19. *Real Effective Exchange Rate - latest common month* - Different distribution interface (FRED) of the same official BIS statistic; BIS is the sole compiler of this index, so no fully independent publication exists.
20. *Real Effective Exchange Rate - all overlapping months (max abs. difference)* - Max abs. difference across all common months.
21. *Current account balance - quarterly sum vs SDDS* - Sum of the three monthly dashboard values (-4,315.74, -6,130.84, -1,772.21) in USD mn vs SDDS quarterly figure (1 dp).
22. *Current account balance - quarterly sum vs detailed BOP table* - Sum of monthly summary-table values vs BOT's detailed quarterly BOP table (USD mn).
23. *Current account balance - quarterly sum vs detailed BOP table* - Sum of monthly summary-table values vs BOT's detailed quarterly BOP table (USD mn).
24. *10-year government bond yield - latest month in BOT table* - Dashboard (IMF MFS_IR, reported by BOT) vs BOT's own published table.
25. *10-year government bond yield - all overlapping months 2015+ (max abs. difference)* - Max abs. difference across all common months; months differing by > 0.005: 0.

## 3. Manual verification (latest BOT policy-rate decision)

BOT's policy-rate web page renders its figures with JavaScript, so it cannot be parsed by the
script. The latest decision was therefore checked manually against BOT's official press release:

| Indicator | Observation | Original source value | Dashboard value | Difference | Status | Source | Verified at |
|---|---|---|---|---|---|---|---|
| Thai policy rate (latest decision) | MPC 5/2026, meeting 28 Oct 2026; in force on 12 Nov 2026 (latest dashboard date) | 1.00% — *"The Committee voted unanimously to maintain the policy rate at 1.00 percent."* | 1.00% | 0.00 | **VERIFIED (manual)** | [BOT — Monetary Policy Committee's Decision 5/2026](https://www.bot.or.th/en/news-and-media/news/mpc/news-20261028-5FWvBPSf.html) | 2026-11-25 (ICT) |

Together with the Fed's published range (17 Sep 2026: 3.75–4.00%, midpoint 3.875%), the
latest differential independently recomputes as 1.00 − 3.875 = **−2.875 pp**, equal to the dashboard
value for 12 Nov 2026.

## 4. Independent calculations for transformed indicators

| Indicator | Calculation from original data | Result | Dashboard | Publisher's own figure |
|---|---|---|---|---|
| Real GDP growth, 2026-Q3 | (2,790,652 / 2,712,849 − 1) × 100 (NESDC Table 2, THB mn) | 2.8679% | 2.8679% | NESDC Table 2.1: 2.9% ✔ |
| Real GDP growth, 2015-Q1…2026-Q3 | Same formula for all 47 quarters | — | max |Δ| vs NESDC (1 dp) = 0.0 | ✔ all 47 match |
| MPI YoY, Sep 2026 | (101.370974 / Sep 2025 level − 1) × 100 (OIE levels) | 2.049278% | 2.049278% | OIE published % change: 2.049278 ✔ |
| CPI inflation, May 2026 | (103.20 / May 2025 index − 1) × 100 | 2.7888% | 2.79% (2 dp) | MOC published: 2.79% ✔ |
| US policy rate (midpoint) | (3.75 + 4.00) / 2 from federalreserve.gov | 3.875% | 3.875% | — |
| TH–US differential, 28 Feb 2026 | 1.00 (BOT FM_RT_001_S3) − (3.50 + 3.75)/2 (Fed range since 11 Dec 2025) | −2.625 pp | −2.625 pp | — |
| THB/USD monthly average, Oct 2026 | Mean of daily BIS observations | 33.6486 | (daily series) | BOT monthly average 33.6447 (Δ 0.004, calendar/rounding) ✔ |
| Current account, Q2 2026 | Apr + May + Jun 2026 monthly values (USD mn) | −12,218.79 | — | BOT SDDS −12,218.8; BOT detailed BOP −12,218.79 ✔ |

**Rounding notes.** BOT SDDS reports GDP in THB bn and MPI to 1 dp (dashboard differs by < 0.05 =
rounding). THB/USD: the BIS daily series and BOT's monthly reference-rate average differ by
≤ 0.0064 THB because of business-day calendars and rounding of the published average (tolerance
0.01). REER: BIS is the only compiler of this index, so the check uses a different distribution
interface (FRED RBTHBIS) of the same official statistic — this is disclosed as a weaker form of
independence.

## 5. Source substitutions and a rejected alternative (documented)

| Indicator | Preferred source | Used | Reason |
|---|---|---|---|
| Real GDP | NESDC | **NESDC** (Excel located via NESDC RSS feed) | — (primary) |
| Real GDP (rejected) | — | IMF SDMX QNEA THA.B1GQ.Q.NSA.XDC.Q | **Rejected after testing:** levels (2026-Q3: 3,135.7 bn) and YoY (2025-Q1: 5.55%) do not match NESDC (2,790.7 bn; 3.1%) |
| MPI | OIE | **OIE** | — (primary) |
| CPI | Ministry of Commerce | IMF SDMX CPI (reported by MOC) | TPSO's site uses a CSRF-protected internal API (not used); its public Excel file starts 2023 and stops at mid-2026 → used for verification. IMF series matches MOC exactly (40/40 months) but lags ~2 months |
| Policy rates | BOT, Federal Reserve | BIS `WS_CBPOL` (BOT data), FRED (Fed data) | BOT API gateway requires a registered key (HTTP 401); BOT's keyless table stops Feb 2026. Verified vs BOT table, BOT press release and federalreserve.gov |
| THB/USD | BOT | BIS `WS_XRU` (BOT data) | Same BOT-API key constraint. Verified vs BOT monthly reference-rate table |
| REER | BIS | **BIS** | — (primary) |
| Current account | BOT | **BOT** | — (primary) |
| 10Y yield | ThaiBMA or BOT, daily | IMF `MFS_IR` (BOT data), **monthly** | ThaiBMA endpoint returns HTTP 403 to scripts (not circumvented); BOT daily data need an API key; BOT keyless monthly table ends Feb 2026. IMF series = BOT 10-year in all 134 overlapping months |

## 6. Refresh evidence

The refresh was executed five times on 25 Nov 2026 (command-triggered: `python dashboard.py refresh`).
Every run: **8/8 sources SUCCESS**. Full log: `logs/refresh_log.csv`; per-run logs `logs/refresh_<id>.log`.

### 6.1 Timestamped refresh log (latest run, `logs/refresh_20261125T224259.log`)

```
Thailand Macro dashboard refresh 20261125T224259
Started : 2026-11-25T22:42:59+07:00
Finished: 2026-11-25T22:44:33+07:00
Overall : SUCCESS (8/8 sources)

[2026-11-25T22:43:36+07:00] gdp      SUCCESS  source=NESDC obs=55 new=0 revised=0 latest=2026-07-01
[2026-11-25T22:43:54+07:00] mpi      SUCCESS  source=Office of Industrial Economics (OIE) obs=165 new=0 revised=0 latest=2026-09-01
[2026-11-25T22:43:58+07:00] cpi      SUCCESS  source=Ministry of Commerce / TPSO (via IMF SDMX, CPI dataflow) obs=164 new=0 revised=0 latest=2026-08-01
[2026-11-25T22:44:14+07:00] rates    SUCCESS  source=BIS (Bank of Thailand policy rate) and Federal Reserve (via FRED) obs=5064 new=0 revised=0 latest=2026-11-12
[2026-11-25T22:44:21+07:00] fx       SUCCESS  source=Bank of Thailand (via BIS WS_XRU) obs=3551 new=0 revised=0 latest=2026-11-17
[2026-11-25T22:44:25+07:00] reer     SUCCESS  source=Bank for International Settlements (BIS) obs=166 new=0 revised=0 latest=2026-10-01
[2026-11-25T22:44:29+07:00] ca       SUCCESS  source=Bank of Thailand obs=165 new=0 revised=0 latest=2026-09-01
[2026-11-25T22:44:33+07:00] yield10  SUCCESS  source=Bank of Thailand (via IMF SDMX, MFS_IR dataflow) obs=164 new=0 revised=0 latest=2026-08-01
```

### 6.2 All refreshes (`logs/refresh_log.csv`, summarised)

| Refresh id | First source completed | Sources OK | New obs. | Revised obs. | Errors |
|---|---|---|---|---|---|
| 20261125T222101 | 2026-11-25T22:21:36+07:00 | 8/8 | 9494 | 0 | none |
| 20261125T223621 | 2026-11-25T22:36:46+07:00 | 8/8 | 0 | 8 | none |
| 20261125T223913 | 2026-11-25T22:39:48+07:00 | 8/8 | 0 | 0 | none |
| 20261125T224059 | 2026-11-25T22:41:22+07:00 | 8/8 | 0 | 0 | none |
| 20261125T224259 | 2026-11-25T22:43:36+07:00 | 8/8 | 0 | 0 | none |

**Notes.** (1) The first run (`20261125T222101`) is the initial load, so every stored observation
counts as "new". (2) Run `20261125T223621` reported 8 GDP "revisions"; investigation showed these
were *false positives* caused by the CSV writer truncating stored values to 10 significant digits
(e.g. 2,386,444.033978 stored as 2,386,444.034). The bug was fixed (exact float storage + relative
revision tolerance; regression tests added) and later runs show 0 revisions — the source data had
not changed. (3) A successful refresh with 0 new observations is expected when no source has
published since the previous run. (4) "Observations" counts include the 2013–2014 lead-in data used
for YoY and carry-forward calculations.

### 6.3 Failure handling evidence

No real source outage occurred during testing, so partial-refresh behaviour was verified with an
automated test that injects a failing source (`tests/test_pipeline.py::
test_refresh_failure_keeps_last_good_data_and_continues`): the failing source is marked `failed`
with its error recorded in the log, its last good dataset is retained, other sources still refresh,
the overall status is `partial`, and "last successful full refresh" is not updated. Test results:
`docs/evidence_test_results.txt` (33 passed in 8.57s).
