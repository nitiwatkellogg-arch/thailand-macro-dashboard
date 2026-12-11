# Thailand Macroeconomic & International Finance Monitor — Claude Code instructions

Local dashboard monitoring 8 Thai macro / international-finance indicators. Python pipeline +
static HTML/Plotly front end served by Python's built-in HTTP server. **Never rebuild the app to
refresh data** — run the existing commands below. All commands run from this folder
(`thailand_macro_dashboard/`). No API keys or credentials are needed.

## Natural-language commands → what to run

| User says | Do this |
|---|---|
| "Open my Thailand economic dashboard" | `python dashboard.py serve` with `run_in_background: true` (it opens the browser; if already running it just opens the browser). Give the user **http://127.0.0.1:8765/** |
| "Refresh my Thailand economic dashboard" / "Refresh the Thailand economic dashboard with the latest available data" | 1) `python dashboard.py refresh` (takes ~1–2 min). 2) Report the per-source table it prints: status, new / revised obs, latest dates, any errors. 3) Ensure the server is running (`serve` in background) — the page reads `web/data.js`, so a browser reload shows the new data. 4) Briefly state notable new releases (`python dashboard.py changes`). |
| "What has changed since the last refresh?" | `python dashboard.py changes` (compares the two most recent snapshots in `data/snapshots/`). Summarise new observations, revisions and latest-value moves in plain language. |
| "Verify the latest economic data" | `python dashboard.py verify`. Report VERIFIED / MISMATCH / NOT VERIFIED counts and any non-verified rows with reasons. Then update `VERIFICATION_REPORT.md` section 2 from `data/verification/verification_table.md` (and refresh the manual BOT policy-rate check in section 3 if a new MPC decision occurred — look up the newest "Monetary Policy Committee's Decision" on bot.or.th). |
| "Summarize Thailand's current economic situation" | `python dashboard.py summary`, then explain the implications for growth, competitiveness and financial stability. Keep the rule-based "observed" facts separate from your interpretation; no forecasts presented as facts. |

Other: `python dashboard.py status` (per-source status), `python dashboard.py bundle` (rebuild
`web/data.js` from stored data without downloading), `python -m pytest tests -q` (33 offline tests).

## How it works (read before changing anything)

- `config/indicators.yaml` — the indicator registry: source URLs, series IDs, units, base years,
  validation ranges, interpretation text. **Change sources/metadata here, not in code.**
- `config/settings.yaml` — sample start, HTTP settings, server port, outlook thresholds.
- `pipeline/sources.py` — download + pure parsers (BIS CSV, IMF SDMX 3.0 CSV, FRED CSV, BOT wide
  Excel, NESDC QGDP Excel, OIE MPI Excel).
- `pipeline/indicators.py` — one `build_<id>()` per indicator (transformations live here).
- `pipeline/transforms.py` — YoY, Fed midpoint, carry-forward, differential, validation, change detection.
- `pipeline/refresh.py` — orchestrator: per-source isolation, validation, snapshots, logs, state.
- `pipeline/outlook.py` — rule-based assessment. `pipeline/bundle.py` — writes `web/data.js`.
- `pipeline/verify.py` — independent checks vs *different* official tables. `pipeline/compare.py` — diffs.
- `web/` — `index.html`, `app.js` (components), `styles.css`, `vendor/plotly-2.35.2.min.js` (offline).

Storage: `data/processed/<id>.csv` (current), `data/snapshots/<refresh_id>/` (every refresh, last 50),
`data/raw/` (latest raw downloads), `data/archive/` (frozen OIE base-2011/2016 files),
`logs/refresh_log.csv`, `logs/refresh_<id>.log`, `logs/refresh_history.json`, `logs/state.json`.

## Data-integrity rules (do not break)

- Never fabricate, simulate, interpolate or estimate values. Missing stays missing.
- If a source fails, the refresh keeps the last good dataset and marks the source failed — that is
  correct behaviour. Report it; do not "fix" it by inventing data.
- Verification must compare with a *different* official publication than the retrieval source.
- MPI YoY is never computed across base years (2011 / 2016 / 2021 series are kept separate).
- THB/USD = baht per 1 USD: up = baht depreciation.

## When a source breaks (site layout change)

1. Run `python dashboard.py refresh --only <id>` to reproduce; read the error in the output/log.
2. Typical causes: BOT/OIE/NESDC renamed a file or sheet/row label; NESDC RSS item title changed
   (`feed_item_pattern` in config); IMF/BIS key changed. Fix the identifier in `config/indicators.yaml`
   or the parser in `pipeline/sources.py`; add a parser test in `tests/`.
3. Re-run tests, refresh, and verify. Document any source substitution in `config/indicators.yaml`
   (`substitution_note`) and `VERIFICATION_REPORT.md`.
4. Known blocked sources (don't retry circumvention): ThaiBMA data endpoint (HTTP 403 to scripts),
   TPSO internal API (CSRF-protected), BOT API gateway (needs a registered key — could be added
   later via an environment variable `BOT_API_KEY`; not implemented).

## Escape hatch
Ask the user before changing an indicator's definition, source, or the sample period default.
