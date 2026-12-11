# Data dictionary

All processed files live in `data/processed/<id>.csv` (one per indicator). Column `date` is the
observation date; **monthly and quarterly observations are dated to the first day of the period**
(e.g. 2026-07-01 = July 2026 or 2026-Q3). Stored history starts in 2013 so that YoY rates and
carried-forward policy rates are available from the January 2015 default sample start; the
dashboard displays from 2015 by default. Empty cells = not published (never filled or estimated).
Full source metadata: `config/indicators.yaml`.

## gdp.csv — Real GDP growth (quarterly)
| Column | Unit | Definition |
|---|---|---|
| `real_gdp_thb_mn` | THB million | GDP, chain volume measures, reference year 2002, original (not seasonally adjusted). NESDC QGDP workbook, sheet *Table 2*, column *Gross domestic product (CVM)* |
| `gdp_yoy` | % | Computed: (GDP_t / GDP_t−4 − 1) × 100 (headline value) |
| `nesdc_published_yoy` | % | NESDC's own published YoY (sheet *Table 2.1*, 1 dp) — kept for verification |
| `flag` | – | `p` preliminary, `r` revised (from NESDC labels) |

## mpi.csv — Manufacturing Production Index (monthly)
| Column | Unit | Definition |
|---|---|---|
| `mpi_2021` | Index, 2021=100 | OIE current series, chain-linked, total index, not seasonally adjusted (`Prodidx1.xlsx`, row *ดัชนีรวมยังไม่ได้ปรับฤดูกาล*), Jan 2021 → |
| `mpi_2016` | Index, 2016=100 | OIE previous base (archived `index2559_2566.zip`), Jan 2016 – 2023 |
| `mpi_2011` | Index, 2011=100 | OIE earlier base (archived `index2554_2561.zip`), 2011 – 2018 |
| `mpi_yoy` | % | (MPI_t / MPI_t−12 − 1) × 100 computed **within one base**: newest base where both months exist (headline) |
| `mpi_yoy_base` | – | Which base the YoY came from (`2021`, `2016`, `2011`) |
| `flag` | – | `p` = preliminary (OIE marks the month with `*`) |

## cpi.csv — Headline CPI inflation (monthly)
| Column | Unit | Definition |
|---|---|---|
| `cpi_index` | Index, 2023=100 | Headline CPI, all items (IMF SDMX `IMF.STA:CPI` key `THA.CPI._T.IX.M`, reported by MOC) |
| `cpi_yoy` | % | (CPI_t / CPI_t−12 − 1) × 100 (headline value) |

## rates.csv — Policy rates and differential (daily calendar, carried forward)
| Column | Unit | Definition |
|---|---|---|
| `th_policy` | % p.a. | BOT policy rate (1-day repurchase rate), BIS `WS_CBPOL` D.TH |
| `us_lower`, `us_upper` | % p.a. | FOMC federal funds target range bounds, FRED `DFEDTARL`, `DFEDTARU` |
| `us_mid` | % p.a. | (us_lower + us_upper) / 2 |
| `differential` | percentage points | th_policy − us_mid (headline value). Negative = Thai rate below US rate |

Each rate is carried forward on every calendar day until the next change. The series ends at the
earlier of the two sources' last published dates.

## fx.csv — Nominal exchange rate (daily, business days)
| Column | Unit | Definition |
|---|---|---|
| `thb_per_usd` | THB per 1 USD | BIS `WS_XRU` D.TH.THB.A (Bank of Thailand rate). **Increase = baht depreciation** |

## reer.csv — Real effective exchange rate (monthly)
| Column | Unit | Definition |
|---|---|---|
| `reer` | Index, 2020=100 | BIS broad (64 economies) real effective exchange rate, CPI-based, monthly average. **Increase = real appreciation** |

## ca.csv — Current account balance (monthly)
| Column | Unit | Definition |
|---|---|---|
| `ca_usd_mn` | USD million | BOT `EC_XT_047_S3` *Balance of Payments (Summary) (US$)*, row *Current account balance* (BPM6) |
| `ca_usd_bn` | USD billion | ca_usd_mn / 1,000 (headline value). Positive = surplus |
| `flag` | – | `p` = preliminary (BOT label) |

## yield10.csv — 10-year government bond yield (monthly)
| Column | Unit | Definition |
|---|---|---|
| `yield_10y` | % p.a. | IMF SDMX `IMF.STA:MFS_IR` key `THA.S13BOND_RT_PT_A_PT.M` — identical to BOT's published *T-Bill & Government Bond Yield – 10 years* (FM_RT_001) in all 134 overlapping months |

## Logs and state
| File | Content |
|---|---|
| `logs/refresh_log.csv` | One row per indicator per refresh: refresh_id, timestamp (ICT, UTC+07:00), source, status, observations, new, revised, latest observation, warnings, error |
| `logs/refresh_<id>.log` | Human-readable timestamped log of one refresh |
| `logs/refresh_history.json` | Summary of every refresh (status success / partial / failed) |
| `logs/state.json` | Last attempt, last full success, per-source status and latest observation |
| `data/snapshots/<id>/` | Copy of all processed CSVs after each refresh + `changes.json` (new / revised detail) |
| `data/verification/` | `verification_table.csv/.md`, timestamped copies, `verification_latest.json` |
| `data/outlook_latest.json` | Latest rule-based assessment |
