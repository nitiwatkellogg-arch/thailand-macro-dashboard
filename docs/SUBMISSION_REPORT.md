# Thailand Macroeconomic & International Finance Monitor
### MBA International Finance — Dashboard Submission Report

*Prepared 25 November 2026. Data as of the refresh at 2026-11-25 22:42 ICT (UTC+07:00).*

---

## 1. Research question

**How is Thailand's economy performing, and how do domestic economic conditions and global financial
developments affect its growth, competitiveness, and financial stability?**

The dashboard answers this by pairing domestic activity and price indicators with indicators of
Thailand's international financial position. These link to global conditions through the policy-rate
gap with the US, the exchange rate (nominal and real), the external balance and long-term yields.

## 2. Dashboard overview

A locally served web dashboard (**http://127.0.0.1:8765/**) built with Python (data pipeline) and
Plotly.js (interactive charts). It contains:

- **Executive overview**: 8 KPI cards, each showing the latest value, date, unit and change versus
  the previous comparable observation. The direction is described by its economic meaning (e.g.
  "THB depreciated vs USD", "Real appreciation"), never as simply good or bad.
- **Rule-based outlook summary**: nine assessments, each with its comparison period and rule, plus an
  overall assessment that labels every statement *observed* or *interpretation*.
- **Sections A–D**: two charts each, with unit, frequency, latest observation, base year, source link,
  quotation convention, transformation and interpretation notes.
- **Interactivity**: 1Y / 3Y / 5Y / Full presets, custom date range, hover tooltips, zoom/pan,
  per-chart and all-indicator CSV export, MPI level/YoY toggle, light/dark theme.
- **Data source status** (per-source status, latest observation, last success, errors) and
  **refresh history**.

![Overview](screenshots/dashboard_overview_light.png)

## 3. Indicators and rationale

| Indicator | Why it matters for the research question |
|---|---|
| Real GDP growth | Headline measure of economic performance |
| Manufacturing Production Index | Monthly, export-sensitive gauge of the industrial cycle — links Thailand to global demand |
| Headline CPI inflation | Price stability; constrains BOT policy (target 1–3%) |
| TH–US policy rate differential | Monetary-policy divergence; carry-trade incentives and capital-flow pressure |
| THB/USD | Nominal external price; affects trade, debt service and inflation pass-through |
| REER | Inflation-adjusted, trade-weighted competitiveness |
| Current account balance | External position and a key fundamental for the baht |
| 10Y government bond yield | Long-term financing cost; reflects policy expectations, term premia and global yields |

## 4. Data sources, units and frequencies

| Indicator | Unit | Frequency | Source used (original compiler) |
|---|---|---|---|
| Real GDP growth | % YoY | Quarterly | NESDC QGDP tables (NESDC) |
| MPI | Index 2021=100; % YoY | Monthly | OIE `Prodidx1.xlsx` (OIE) |
| CPI inflation | % YoY | Monthly | IMF SDMX CPI (Ministry of Commerce) |
| Policy rates / differential | % p.a. / pp | Daily, carried forward | BIS WS_CBPOL (BOT); FRED DFEDTARU/L (Federal Reserve) |
| THB/USD | THB per 1 USD | Daily | BIS WS_XRU (BOT) |
| REER | Index 2020=100 | Monthly | BIS broad REER (BIS) |
| Current account | USD bn | Monthly | BOT EC_XT_047_S3 (BOT) |
| 10Y yield | % p.a. | Monthly | IMF SDMX MFS_IR (BOT) |

Source substitutions and their reasons are documented in `VERIFICATION_REPORT.md` §5 and on each
chart ("About this indicator").

## 5. Sample period

Default: **January 2015 to the latest observation**. This covers the pre-COVID period, the 2020
pandemic contraction, the recovery, and the 2022–23 global tightening and 2024–26 Thai easing cycles.
Users can choose any range back to January 2013 (stored to support YoY and carry-forward
calculations at the start of 2015).

## 6. Methodology

- **Real GDP growth** = (real GDP_t / real GDP_t−4 − 1) × 100. Uses NESDC chain-volume levels
  (reference year 2002, original series). Matches NESDC's published growth in all 47 quarters.
- **MPI**: official OIE index, not seasonally adjusted, 2021 = 100 (chain-linked). YoY is computed
  only *within* a base year (2011, 2016 and 2021 bases are kept as separate series, never spliced).
- **CPI inflation** = (CPI_t / CPI_t−12 − 1) × 100 from the headline index (2023 = 100).
- **Interest rate differential** = BOT policy rate − midpoint of the FOMC target range. Both are
  carried forward daily until the next decision. Positive = Thai rate higher.
- **THB/USD** = baht per one dollar. A rise = baht depreciation (stated on the chart).
- **REER**: official BIS broad index, 2020 = 100. A rise = real appreciation. A value above 100 is not
  read as overvaluation.
- **Current account**: BOT BPM6 monthly balance in USD mn ÷ 1,000; zero line shown.
- **Validation** on every refresh: non-empty, plausible ranges, no future dates, conflicting
  duplicates rejected (exact duplicates dropped), missing values left blank.
- **Outlook rules**: e.g. growth "accelerating" if the YoY rate rose > 0.05 pp versus the previous
  quarter; policy "easing" if the rate is below its level 12 months earlier; baht "depreciating" if
  THB/USD rose > 0.25% over the comparison window. Thresholds are in `config/settings.yaml`.

## 7. Command-triggered refresh process

The dashboard is **not automatically scheduled**. It has no background job, cron, GitHub Action or
cloud service. Data change only when the user asks Claude Code to "Refresh my Thailand economic
dashboard", which runs `python dashboard.py refresh`. The script then:

1. downloads all eight indicators from their sources;
2. transforms them (YoY, midpoints, unit conversion);
3. validates them;
4. compares them with the stored data to count new and revised observations;
5. saves the processed data and a timestamped snapshot;
6. writes the refresh log and per-source state;
7. rebuilds the outlook and the dashboard data file, so a browser reload shows the update.

A failing source keeps its last good data, is flagged on the dashboard and in the log, and makes the
run **partial** rather than a full success.

## 8. Verification results

**25 of 25 automated checks VERIFIED, plus 1 manual check. Every indicator has at least one verified
observation, and there were 0 mismatches.** Each check compares the dashboard with a *different*
official publication:

- GDP vs the BOT SDDS page and NESDC's published growth table
- MPI vs BOT SDDS and OIE's published % change
- CPI vs the Ministry of Commerce's own Excel file
- the policy rate vs BOT's statistical table and its 28 Oct 2026 MPC press release
- the US rate vs federalreserve.gov
- FX vs BOT's monthly reference-rate table
- the current account vs BOT SDDS and BOT's detailed BOP table
- the 10Y yield vs BOT's yield table

Transformations were recomputed independently. Full table: `VERIFICATION_REPORT.md`.

**A data-quality finding during source testing:** the IMF's Thailand quarterly GDP series (QNEA, NSA)
does not match NESDC (e.g. 2025-Q1 YoY 5.55% vs NESDC 3.1%). It was rejected in favour of the
NESDC tables.

## 9. Evidence of a successful refresh

Five command-triggered refreshes on 25 Nov 2026 each ended **SUCCESS (8/8 sources)**. The latest run,
`20261125T224259`, retrieved:

- GDP to 2026-Q3
- MPI to Sep 2026
- CPI to Aug 2026
- policy rates to 12 Nov 2026
- THB/USD to 17 Nov 2026
- REER to Oct 2026
- current account to Sep 2026
- 10Y yield to Aug 2026

The run found 0 new and 0 revised observations, as expected with no new releases since the previous
run. Timestamped logs are in `logs/`, and the details are in `VERIFICATION_REPORT.md` §6.

**Snapshot of findings** (rule-based, from the dashboard; observations, not forecasts):

- Growth: real GDP grew 2.9% YoY in 2026-Q3, *accelerating* from 2.4% in Q2. Manufacturing output was
  +2.0% YoY in Sep 2026.
- Prices and policy: inflation was 2.53% in Aug 2026, within the 1–3% target. BOT eased from 1.50% to
  1.00% over 12 months, while the Fed midpoint stayed at 3.875%. The policy differential is
  **−2.875 pp**, *wider* than −2.375 pp a year earlier.
- External: the baht *depreciated* 4.2% against the USD over 12 months, to 33.84 THB per USD. The REER
  showed a real depreciation of −2.2% (Oct 2026). The 12-month current-account surplus narrowed
  sharply to +1.8 USD bn, from +31.7 USD bn.
- Financial conditions: the 10Y yield (2.11% in Aug 2026) was +72 bp over 12 months despite policy
  easing.

*Interpretation*:
- A wider negative carry, a much smaller current-account surplus and a weaker baht are mutually
  consistent. They point to weaker external support for the currency. Real depreciation has improved
  price competitiveness.
- The yield curve steepened as policy rates fell. This suggests long-end costs are being driven by
  factors other than BOT policy, such as term premia, bond supply and global yields.

These are associations, not established causal effects.

![Charts](screenshots/dashboard_full_light.png)

## 10. Limitations and outstanding issues

1. **10Y yield is monthly, not daily.** ThaiBMA's data endpoint refuses scripted access (HTTP 403);
   this was not circumvented. BOT's daily data require a registered API key. A consistent official
   monthly series is used instead, which is identical to BOT's 10-year figures.
2. **CPI lags MOC by about 2 months.** The dashboard has data to Aug 2026, while MOC has published to
   Oct 2026. MOC's own machine-readable file is stale (mid-2026), and its live API is internal.
3. **Policy-rate and FX data come via the BIS** (BOT-compiled) because BOT's API needs a key. The
   differential ends at the BIS update date (12 Nov 2026), even though the Fed series runs later.
4. **MPI levels** before 2021 are on older base years and are not directly comparable. They are shown
   as separate lines.
5. **REER verification** uses FRED's republication of the same BIS statistic (no other compiler exists).
6. **Failure handling** was tested with simulated failures (automated tests), not a real outage.
7. **Fragility**: the BOT, OIE and NESDC files are scraped by file, sheet and row name. A publisher
   redesign will make that source fail. Failures are visible and logged, and the last good data are
   retained. See `CLAUDE.md`, "When a source breaks".
8. **The outlook is rule-based description.** It does not forecast or estimate causal effects.

## 11. Files

`README.md` (setup) · `CLAUDE.md` (operating instructions) · `PROJECT_PROMPT.md` (original prompt) ·
`VERIFICATION_REPORT.md` (Deliverable 3) · `docs/DATA_DICTIONARY.md` · `docs/screenshots/` ·
`logs/` · `data/` · source code in `pipeline/`, `web/`, `tests/`, `dashboard.py`.
