# Thailand Macroeconomic & International Finance Monitor

An interactive local dashboard that tracks eight headline indicators of Thailand's economy and its
international financial position, with data retrieved from official sources **on command**.

> **Research question:** How is Thailand's economy performing, and how do domestic economic
> conditions and global financial developments affect its growth, competitiveness, and financial
> stability?

![Dashboard overview](docs/screenshots/dashboard_overview_light.png)

## Quick start

Requirements: Python 3.10+ (tested on 3.12.10, Windows 10). No Node.js, no API keys.

```bash
cd thailand_macro_dashboard
pip install -r requirements.txt
python dashboard.py refresh     # download latest data from official sources (~1-2 min)
python dashboard.py serve       # open http://127.0.0.1:8765/
```

| Command | Purpose |
|---|---|
| `python dashboard.py refresh [--only gdp cpi ...]` | Retrieve, transform, validate, store, log; rebuild dashboard data |
| `python dashboard.py serve [--no-browser]` | Launch the local web server (port in `config/settings.yaml`) |
| `python dashboard.py verify` | Independent verification against other official tables |
| `python dashboard.py changes [OLD NEW]` | What changed between the last two refreshes |
| `python dashboard.py summary` | Rule-based summary of the current situation |
| `python dashboard.py status` | Per-source refresh status |
| `python -m pytest tests -q` | Run the automated tests (offline) |

In Claude Code, natural-language requests ("Open / Refresh my Thailand economic dashboard", "What has
changed since the last refresh?", "Verify the latest economic data", "Summarize Thailand's current
economic situation") map to these commands — see `CLAUDE.md`.

**The dashboard is not self-updating.** Data change only when a refresh is run. There is no scheduler,
cron job, GitHub Action or cloud service.

## Indicators and sources

| # | Indicator | Unit | Frequency | Retrieved from | Original compiler |
|---|---|---|---|---|---|
| 1 | Real GDP growth | % YoY | Quarterly | NESDC QGDP Excel (via NESDC RSS feed) | NESDC |
| 2 | Manufacturing Production Index | Index 2021=100 / % YoY | Monthly | OIE `Prodidx1.xlsx` (+ archived 2011/2016-base files) | OIE |
| 3 | Headline CPI inflation | % YoY | Monthly | IMF SDMX `CPI` (THA.CPI._T.IX.M) | Ministry of Commerce (TPSO) |
| 4 | TH–US policy rate differential | pp (rates % p.a.) | Daily, carried forward | BIS `WS_CBPOL` (TH) + FRED `DFEDTARU`/`DFEDTARL` | BOT; Federal Reserve |
| 5 | THB/USD | THB per 1 USD | Daily | BIS `WS_XRU` D.TH.THB.A | Bank of Thailand |
| 6 | REER (broad) | Index 2020=100 | Monthly | BIS `WS_EER` M.R.B.TH | BIS |
| 7 | Current account | USD bn | Monthly | BOT `EC_XT_047_S3` Excel | Bank of Thailand |
| 8 | 10Y government bond yield | % p.a. | Monthly* | IMF SDMX `MFS_IR` (THA.S13BOND) | Bank of Thailand |

\* The prompt asked for a daily yield; see *Limitations*. Full details: `docs/DATA_DICTIONARY.md`.

## Project structure

```
thailand_macro_dashboard/
├─ dashboard.py              CLI entry point (refresh / serve / verify / changes / summary / status)
├─ config/                   indicators.yaml (registry), settings.yaml (parameters)
├─ pipeline/                 sources, indicators, transforms, refresh, outlook, bundle, verify, compare
├─ web/                      index.html, app.js (components), styles.css, vendor/plotly, data.js (generated)
├─ data/                     processed/, snapshots/, raw/, archive/, verification/, outlook_latest.json
├─ logs/                     refresh_log.csv, refresh_<id>.log, refresh_history.json, state.json
├─ tests/                    test_pipeline.py (33 tests)
├─ docs/                     DATA_DICTIONARY.md, SUBMISSION_REPORT.md, screenshots/, evidence files
├─ CLAUDE.md  PROJECT_PROMPT.md  VERIFICATION_REPORT.md  README.md  requirements.txt
```

## Limitations (summary)

- 10Y yield is **monthly**, not daily (ThaiBMA blocks scripted access; BOT daily API needs a key).
- CPI via IMF lags the Ministry of Commerce release by ~2 months (dashboard: Aug 2026; MOC: Oct 2026).
- MPI index levels from different base years are shown separately (not spliced).
- BIS policy-rate data are updated weekly-ish, so the differential ends at the earlier source date.

See `docs/SUBMISSION_REPORT.md` §10 for the full list.
