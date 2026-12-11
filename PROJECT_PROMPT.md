# Original project prompt

*Saved verbatim as Deliverable 2. Submitted to Claude Code on 25 November 2026.*

---

# Thailand Macroeconomic & International Finance Dashboard

## 1. Project Objective

Act as an expert macroeconomist, international finance analyst, data engineer, and full-stack developer.

Build and run a fully functional, interactive dashboard that monitors Thailand's economic performance and retrieves the latest available economic data whenever I submit a refresh command through Claude Code.

This project is for an MBA International Finance course. However, the dashboard should also serve as a practical economic monitoring tool for business executives and investors.

The dashboard should answer the following research question:

**How is Thailand's economy performing, and how do domestic economic conditions and global financial developments affect its growth, competitiveness, and financial stability?**

Use Claude Code to directly create, implement, test, and run the dashboard locally.

Do not use Streamlit. Do not require cloud hosting, GitHub Actions, or background scheduling.

## 2. Economic Indicators

Include the following eight headline indicators:

| Indicator | Unit | Frequency | Preferred primary source |
|---|---|---|---|
| Real GDP growth | % YoY | Quarterly | NESDC |
| Manufacturing Production Index (MPI) | Index | Monthly | Office of Industrial Economics |
| Headline CPI inflation | % YoY | Monthly | Ministry of Commerce |
| Thailand–US interest rate differential | Percentage points | Daily, carried forward between policy decisions | Bank of Thailand and Federal Reserve |
| Nominal exchange rate | THB per USD | Daily | Bank of Thailand |
| Real Effective Exchange Rate (REER) | Index | Monthly | Bank for International Settlements |
| Current account balance | USD billion | Monthly | Bank of Thailand |
| 10-year Thai government bond yield | % per annum | Daily | ThaiBMA or Bank of Thailand |

Use January 2015 to the latest available observation as the default sample period. This period should capture pre-COVID economic conditions, the pandemic, economic recovery, and different monetary policy cycles.

Allow users to customize the sample period.

## 3. Data Sources and Retrieval

Use reliable primary sources, including:

- Bank of Thailand (BOT)
- National Economic and Social Development Council (NESDC)
- Office of Industrial Economics (OIE)
- Ministry of Commerce, Thailand
- Federal Reserve
- Federal Reserve Economic Data (FRED), where the underlying data originate from an official source
- Bank for International Settlements (BIS)
- Thai Bond Market Association (ThaiBMA)
- International Monetary Fund (IMF)
- Other official international organizations, if necessary

Before building the dashboard:

- Research and test the accessibility of each data source.
- Identify the exact dataset, series identifier, API endpoint, or official downloadable file.
- Verify the units, frequency, and methodology of each series.
- Prioritize official APIs and machine-readable CSV, JSON, or Excel downloads.
- Use alternative official sources if the preferred source is inaccessible.
- Document any source substitutions and their reasons.

Do not fabricate data, API endpoints, series identifiers, or observation dates.

Do not use simulated data in the final dashboard.

If a data source is unavailable, clearly disclose the limitation rather than inventing or estimating values.

## 4. Economic and Financial Methodology

### 4.1 Real GDP Growth

Use real GDP rather than nominal GDP.

Display year-over-year percentage growth.

If growth is not directly available, calculate:

GDP growth = (Current quarter real GDP / Real GDP four quarters earlier − 1) × 100

### 4.2 Manufacturing Production Index (MPI)

Use the official published Manufacturing Production Index.

Clearly specify:

- Index base year
- Whether the data are seasonally adjusted
- Original data source

Allow users to switch between the index level and year-over-year percentage growth.

### 4.3 Headline CPI Inflation

Use headline consumer price inflation.

If inflation is not directly available, calculate:

Inflation = (Current month CPI / CPI twelve months earlier − 1) × 100

### 4.4 Thailand–US Interest Rate Differential

Calculate:

Interest rate differential = Thailand policy interest rate − US federal funds target range midpoint

Display three lines within the same chart:

- Thailand policy interest rate
- US policy interest rate
- Thailand–US interest rate differential

Use annual percentages for the individual policy rates and percentage points for the differential.

Carry forward the most recently effective policy rates between monetary policy decisions.

Interpretation:

- Positive differential: Thailand's policy interest rate is higher than the US policy interest rate.
- Negative differential: Thailand's policy interest rate is lower than the US policy interest rate.

Explain the relevance to monetary policy divergence, capital flows, carry trade incentives, and exchange rate movements.

Do not assume that interest rate differentials alone determine exchange rates.

### 4.5 Nominal Exchange Rate

Use THB/USD, explicitly defined as Thai baht per one US dollar.

Interpretation:

- An increase represents Thai baht depreciation against the US dollar.
- A decrease represents Thai baht appreciation against the US dollar.

Clearly display the exchange rate quotation convention on the chart.

### 4.6 Real Effective Exchange Rate (REER)

Use the official BIS broad real effective exchange rate index for Thailand.

Retain the official index base year and clearly disclose it.

Explain that REER measures Thailand's inflation-adjusted exchange rate against a weighted basket of trading partners.

Interpretation:

- An increase indicates real appreciation and potentially weaker international price competitiveness.
- A decrease indicates real depreciation and potentially stronger international price competitiveness.

Do not interpret an index above 100 as automatic evidence of currency overvaluation.

### 4.7 Current Account Balance

Display the monthly current account balance in USD billions.

Include a horizontal zero reference line.

Interpretation:

- Positive value: Current account surplus.
- Negative value: Current account deficit.

Explain its relevance to Thailand's external economic position and exchange rate fundamentals.

### 4.8 10-Year Government Bond Yield

Display Thailand's benchmark 10-year government bond yield as an annual percentage.

Use a consistent official yield series throughout the sample period.

Explain its relevance to long-term financing costs, monetary policy expectations, and financial market conditions.

## 5. Dashboard Design

Create a professional, modern, responsive dashboard inspired by Bloomberg and central bank economic dashboards.

Dashboard title:

**Thailand Macroeconomic & International Finance Monitor**

Use a clean layout, consistent colors, readable typography, and minimal unnecessary decoration.

### Executive Overview

At the top of the dashboard, display eight KPI cards showing:

- Latest observation value
- Latest observation date
- Change from the previous comparable observation
- Direction of change
- Unit of measurement

Do not automatically classify every increase as positive or every decrease as negative. Interpret changes according to the economic meaning of each indicator.

### Section A: Domestic Economic Performance

- Real GDP growth
- Manufacturing Production Index

### Section B: Inflation and Monetary Policy

- Headline CPI inflation
- Thailand–US interest rate differential, including both countries' policy rates

### Section C: International Finance and Competitiveness

- THB/USD nominal exchange rate
- Real Effective Exchange Rate

### Section D: External Balance and Financial Conditions

- Current account balance
- 10-year government bond yield

### Chart Requirements

For every chart, display:

- Indicator name
- Unit of measurement
- Data frequency
- Original data source
- Clickable link to the original source
- Latest observation date
- Base year, where applicable
- Exchange rate quotation convention, where applicable
- Explanation of any data transformations
- Brief explanation of how to interpret the indicator

### Interactive Features

Include:

- Custom date range
- Preset periods: 1 year, 3 years, 5 years, and full history
- Interactive chart tooltips
- Chart zoom
- CSV data export
- Data source status
- Refresh history

## 6. Economic Outlook Summary

Create a dynamically generated economic summary based on the latest available observations.

The summary should address:

- Economic growth: accelerating or slowing
- Manufacturing activity: expanding or contracting year over year
- Inflation: rising or falling
- Monetary policy: tightening, easing, or unchanged
- Interest rate differential: widening or narrowing
- Thai baht: appreciating or depreciating
- International competitiveness: real appreciation or depreciation
- External balance: current account surplus or deficit
- Financial conditions: government bond yields rising or falling

Use transparent, rule-based calculations rather than unsupported AI-generated predictions.

Clearly specify the comparison period for each assessment.

Distinguish observed economic developments from forecasts and causal interpretations.

Also provide a concise overall economic assessment explaining how the indicators relate to one another.

## 7. On-Demand Data Refresh

The dashboard does not need to update continuously or run a background scheduler.

Instead, it should automatically execute the entire data retrieval and update process whenever I submit a refresh command through Claude Code.

When I instruct Claude Code:

**"Refresh the Thailand economic dashboard with the latest available data."**

Execute the following workflow:

1. Retrieve the latest available data for all eight indicators from their official sources.
2. Identify newly released observations.
3. Identify revisions to historical observations.
4. Perform the required economic calculations and transformations.
5. Validate the retrieved data.
6. Update the stored datasets.
7. Update all dashboard charts and KPI cards.
8. Update the economic outlook summary.
9. Record the refresh date, time, and results.
10. Launch or reload the dashboard.

Create a reusable refresh script so that Claude Code does not need to rewrite the application or its data retrieval logic each time.

The dashboard must separately display:

- Last refresh attempt date and time, including time zone.
- Last successful full refresh date and time.
- Latest observation date for each individual indicator.
- Individual data source refresh status.

If a source temporarily fails:

- Retain the last successfully retrieved dataset.
- Display a warning indicating that the source could not be refreshed.
- Record the error in the refresh log.
- Continue refreshing the remaining indicators.

Clearly distinguish a partially successful refresh from a fully successful refresh.

A successful refresh does not require different values if the original source has not released new observations.

Do not use GitHub Actions, background schedulers, or scheduled cloud services.

## 8. Data Verification

Independently verify at least one observation from each of the eight headline indicators against its original primary source.

For the interest rate differential, verify both underlying policy rates and independently calculate the differential.

For indicators involving transformations, independently verify the calculation using the original data.

Create a verification table containing:

- Indicator name
- Observation date
- Original source value
- Dashboard value
- Difference
- Verification status
- Original source URL
- Verification date
- Explanation of transformations or rounding differences

Do not mark an observation as verified unless it has actually been checked against the original source.

Do not treat retrieving the same API response twice as independent verification. Where possible, compare the retrieved data against an official published statistical table, report, or source interface.

Execute the refresh process at least once and produce a timestamped refresh log showing:

- Refresh date and time
- Data source
- Number of observations retrieved
- Number of new or revised observations
- Latest observation date
- Success or failure status
- Error details, if applicable

Save this evidence for academic submission.

## 9. Technical Implementation

Build a standalone web dashboard that runs locally through Claude Code.

Do not use Streamlit.

Select a simple, reliable, and maintainable technology stack. Recommended technologies include:

- React and Vite for the frontend
- Plotly.js for interactive charts
- Python for data retrieval, processing, and validation
- JSON or CSV for persistent data storage

You may choose alternative technologies if they provide a simpler and more reliable implementation.

Create a modular project structure containing:

- Dashboard application
- Reusable dashboard components
- Data retrieval scripts
- Data processing scripts
- Reusable refresh script
- Historical data storage
- Refresh logs
- Automated tests
- Data dictionary
- README.md
- PROJECT_PROMPT.md
- VERIFICATION_REPORT.md
- CLAUDE.md

Store API credentials securely using environment variables if required.

Do not hardcode credentials.

Include instructions in CLAUDE.md so that Claude Code understands how to launch, refresh, verify, and maintain the dashboard in future sessions.

Create reusable commands for:

- Launching the dashboard
- Refreshing all economic data
- Verifying data accuracy
- Comparing changes since the previous refresh

Include automated tests covering:

- GDP growth calculation
- CPI inflation calculation
- Interest rate differential calculation
- Exchange rate quotation convention
- Missing observations
- Duplicate observations
- Data refresh failures
- Latest observation date accuracy

## 10. Future Claude Code Commands

Ensure that the following natural-language commands work in future Claude Code sessions without rebuilding the application:

**"Open my Thailand economic dashboard."**

Launch the existing dashboard locally.

**"Refresh my Thailand economic dashboard."**

Retrieve the latest available economic data, update the dashboard, and record the refresh results.

**"What has changed since the last refresh?"**

Compare the previous and current datasets and summarize important changes.

**"Verify the latest economic data."**

Check observations against their original official sources.

**"Summarize Thailand's current economic situation."**

Analyze the latest retrieved indicators and explain their economic implications.

Preserve previous data snapshots or change records to support comparisons between refreshes.

## 11. Academic Submission Deliverables

Prepare the following materials for my International Finance assignment:

### Deliverable 1: Dashboard

- Fully functional interactive dashboard
- Local URL for accessing the dashboard
- Dashboard screenshots, if the available environment supports browser screenshots
- Complete application source code

### Deliverable 2: Prompt

- Save this complete original prompt in PROJECT_PROMPT.md.

### Deliverable 3: Evidence of Verification

- Verification table covering all eight indicators
- Independent calculations for transformed indicators
- Original source links
- Timestamped refresh log
- Evidence demonstrating a successful refresh

### Deliverable 4: Submission Report

Create a concise academic submission report containing:

- Research question
- Dashboard overview
- Selected economic indicators and rationale
- Data sources
- Units and frequencies
- Sample period
- Financial and economic methodology
- Explanation of the command-triggered refresh process
- Data verification results
- Evidence of a successful refresh
- Dashboard screenshots, if available
- Limitations and outstanding issues

Accurately describe the refresh mechanism as command-triggered rather than automatically scheduled.

## 12. Execution Instructions

Do not stop after providing a project plan, mockup, or sample code.

Directly perform the following tasks using Claude Code:

1. Inspect the working environment.
2. Research and test official economic data sources.
3. Create all necessary project files.
4. Install required dependencies.
5. Retrieve and validate actual economic data.
6. Build the interactive dashboard.
7. Run automated tests.
8. Independently verify at least one observation from each indicator.
9. Execute the refresh command.
10. Save the timestamped refresh log.
11. Launch the dashboard on a local web server.
12. Provide the localhost URL where I can view and interact with the dashboard.
13. Resolve implementation errors before completing the project.
14. Prepare the academic submission materials.

Prioritize data accuracy, source reliability, simplicity, reproducibility, and maintainability over unnecessary technical complexity.

Do not silently replace unavailable data with estimates or simulated values.

Do not claim that a feature, data verification, or refresh is successful unless it has actually been tested.

At the end, review every assignment requirement and clearly identify anything that has not been successfully implemented or verified.

The final application should be reusable. Whenever I return to Claude Code and request a dashboard refresh, the existing application should retrieve the latest available data without rebuilding the dashboard from scratch.

Begin implementation now.
