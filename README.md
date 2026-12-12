# WorkWorth

**U.S. Employment and Purchasing Power Dashboard**
Abhijith Reddy Patlori | ECON 8320, Tools for Data Analysis

**Live dashboard:** [https://workworth-labor-dashboard-us.streamlit.app/](https://workworth-labor-dashboard-us.streamlit.app/)

WorkWorth asks: when the U.S. adds jobs, does the average worker's pay also buy more goods and services? It follows the submitted proposal in `WorkWorth_Project_Proposal.pdf`. The app uses Python, pandas, Plotly and Streamlit and reads committed CSV files, never the BLS API on a visit.

## Run on another computer

Use Python 3.12 and run these commands from the repository root:

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell instead:
# .venv\Scripts\Activate.ps1
pip install -r requirements-lock.txt
python -m pytest -q
streamlit run app.py
```

The stored dataset works immediately, without a BLS key or an internet connection for data retrieval. A browser may need internet to load Streamlit assets. `requirements.txt` describes supported direct dependencies; `requirements-lock.txt` captures the environment tested for this submission, including test/report tools.

To collect data manually:

```bash
python -m scripts.update_data --force
```

Without `--force`, the script checks the official calendar and makes a BLS API request only 10 minutes to 72 hours after an Employment Situation or CPI release. `BLS_API_KEY` is optional; set it as an environment variable or GitHub repository secret, never commit it. Collection requires network access. No credentials are needed to view the app.

## Six official monthly series

All six are **seasonally adjusted** national series.

| BLS ID | Measure | Units / coverage |
|---|---|---|
| CES0000000001 | Total nonfarm payroll employment | Thousands of jobs, private and government |
| LNS14000000 | Unemployment rate | Percent of civilian labor force, age 16+ |
| LNS11300000 | Labor force participation | Percent of civilian noninstitutional population, age 16+ |
| CES0500000003 | Average hourly earnings | Dollars/hour, all private nonfarm employees |
| CES0500000002 | Average weekly hours | Hours/week, all private nonfarm employees |
| CUSR0000SA0 | CPI-U, all items | U.S. city average, 1982-84=100 |

The first five are jobs-report series: the two required measures plus three additional measures. CPI is the sixth series and has a separate release schedule.

## Three interactive sections

1. **Labor Market Overview:** payrolls, unemployment and labor force participation, monthly changes and historical charts.
2. **Paycheck Reality:** hourly pay, hours, inflation, nominal and real weekly earnings. View purchasing power in constant 1982-84 dollars or the first complete selected month's dollars.
3. **Jobs vs. Purchasing Power:** monthly/annual growth comparisons, common-month index charts, and descriptive correlation.

A shared date selector defaults to the latest 36 calendar months. The saved dashboard CSV contains 48 calendar months so annual comparisons at the start of the default view have prior-year observations. The long source file retains all fetched history (initially 2022 onward). Filters do not change growth calculations. Downloads include the selected data and derived columns.

## Methods and data quality

For month t:

```
nominal_weekly_t = hourly_earnings_t * weekly_hours_t
real_weekly_t = nominal_weekly_t * 100 / CPI_t
real_in_base_month_dollars_t = real_weekly_t * CPI_base / 100
monthly_percent_change_t = 100 * (value_t / value_(t-1) - 1)
annual_percent_change_t = 100 * (value_t / value_(t-12) - 1)
```

Do not subtract inflation from wage growth to compute exact real growth. Multiplication and deflation use unrounded inputs; display rounding happens at the end. Components are already rounded by BLS, so this estimate may differ slightly from its published earnings table. Real values in 1982-84 dollars are not current dollar paychecks. Annual changes are changes in seasonally adjusted series.

Months are aligned before calculations. Missing months are explicit gaps, never zeros or forward-filled prices. A missing CPI makes real earnings and changes requiring that month unavailable. October 2025 CPI is absent in the retrieved source; November 2026 CPI was not yet available in the initial December 9 snapshot. The app reports separate latest months for every series. It does not infer a value for either gap.

New data are merged on `(date, series_id)` and replace revised values. Re-running the same data creates no duplicate rows or data commit. Annual averages (M13) are excluded. The parser rejects failed/empty API responses, absent series, contradictory duplicates, nonfinite/negative values, and invalid CPI denominators. Incoming missing values do not overwrite existing valid observations; this retains the last published value if BLS temporarily omits an older observation. The last four preceding calendar years and current year are refreshed, so annual benchmark and seasonal revisions within the dashboard horizon are incorporated. Footnotes, including preliminary flags, are stored in `data/observations.csv`. This is a latest-vintage dataset, not a full historical vintage archive.

The dashboard describes aggregate averages, not individual purchasing power, household income, median pay, or take-home pay. Jobs and household survey rates have different populations. Employment and real-pay correlations do not identify causal effects.

## Automated updates

`.github/workflows/update-data.yml` checks at **12:40, 13:40, 14:40 and 15:40 UTC daily**. The official [BLS iCalendar](https://www.bls.gov/schedule/news_release/bls.ics) determines whether collection is due. For an 08:30 Eastern release, the earliest intended collection is 08:40 Eastern under both standard and daylight time. Further checks retry during the following 72 hours for API lag. With a live or recent covered calendar, other days make no BLS data API call. One POST requests all six series per collection, refreshing both new months and revisions. Official calendar changes are read each run. A saved official snapshot is committed in `data/release_calendar.json` because BLS can return HTTP 403 to GitHub runners. If the live calendar fails, logs explicitly identify the saved schedule. If that snapshot is older than seven days or contains no future release, the workflow conservatively polls the data API on its existing daily checks after 08:40 Eastern until live calendar access recovers. This avoids indefinitely missing a rescheduled release; it can make extra API calls (at most four per day), but never adds calls to dashboard visits.

Manual dispatches and pushes that change the collection code or this workflow force a refresh, allowing pipeline changes to be verified end to end. Other code pushes run the separate Project checks workflow. The update job installs the tested environment, runs the tests, validates the data, and commits the three stored data files only when they change. Concurrent update jobs are serialized. HTTP 429/5xx responses retry with backoff. An API failure, or a calendar failure with no valid snapshot, fails visibly and leaves existing validated data in place. Calendar snapshots can refresh independently of the dataset. Individual local writes use atomic replacement; the Git commit publishes all three files together.

GitHub Actions timing is best effort: jobs can be delayed or dropped, and BLS API publication can lag release time. Check the Actions tab after each release. Public repositories can have schedules disabled after 60 days without activity. Enable them again if necessary. For an API lag beyond 72 hours, use **Actions > Update BLS data > Run workflow** or run the manual command. Protected branches that prohibit bot pushes need a compatible repository rule or a PR-based update process.

## Community Cloud deployment

The app is deployed and publicly accessible at [https://workworth-labor-dashboard-us.streamlit.app/](https://workworth-labor-dashboard-us.streamlit.app/). All three sections, date filters, earnings/comparison modes, and the selected-data CSV download were checked on December 9, 2026. The active tab now stays selected when the date range changes.

For a fresh deployment or reproduction:

1. Open [Community Cloud](https://share.streamlit.io/), sign in, and choose **Create app**.
2. Repository: `Abhijithreddy07/workworth-labor-dashboard`; branch: `main`; file: `app.py`.
3. Choose Python 3.12 under advanced settings, then Deploy. No app secrets are necessary.
4. Open all three tabs, change the date range, and confirm CSV download.
5. Copy the actual deployed `.streamlit.app` URL into the submission. Do not submit a guessed URL.

Community Cloud uses `requirements.txt` at the repository root. Repository updates, including CSV commits, are picked up by Community Cloud. The app rereads the local files on each rerun. It never calls BLS during page use.

## Organization and validation

- `app.py`: Streamlit interface, local file reads only.
- `workworth/series.py`: IDs, labels and units.
- `workworth/transform.py`: API validation, revision merge, monthly calculations.
- `workworth/calendar.py`: official release calendar, timezone-aware update window.
- `scripts/update_data.py`: API collection and validated file publication.
- `data/observations.csv`: source observations with footnotes.
- `data/dashboard.csv`: monthly aligned levels and derived measures.
- `data/metadata.json`: latest month per series, retrieval provenance and revision count.
- `tests/`: arithmetic, gaps, duplicates, revisions, invalid responses, release timing, idempotence, workflow configuration, calendar-host denial and fallback, offline UI interactions.
- `docs/`: write-up draft, five-minute narration and submission checklist.

Run `python -m pytest -q`. The tests use synthetic fixtures for failure cases and the committed dataset for the app, without live API calls. All 16 tests pass. Live dashboard checks and a hosted BLS collection run also succeeded. A future release still needs observation to confirm a new-month bot commit and the resulting deployed app refresh. See `docs/validation.md` for observed results.

## Submission materials

- Repository: https://github.com/Abhijithreddy07/workworth-labor-dashboard
- Dashboard: https://workworth-labor-dashboard-us.streamlit.app/
- YouTube: pending your recording and upload. Add the actual public or unlisted video URL when available; do not use a private video.
- `docs/presentation_script.md`: timed narration and on-screen actions.
- `docs/WorkWorth_Writeup.pdf`: three-page single-spaced report in simple English; review the personal reflection before submitting.
- `docs/submission_checklist.md`: rubric mapping and remaining user steps.

## Official references

- [BLS API signatures](https://www.bls.gov/developers/api_signature_v2.htm)
- [BLS API FAQs](https://www.bls.gov/developers/api_faqs.htm)
- [Employment Situation](https://www.bls.gov/news.release/empsit.htm)
- [Real Earnings technical note](https://www.bls.gov/news.release/realer.tn.htm)
- [BLS release schedule](https://www.bls.gov/schedule/)
- [GitHub scheduled events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
- [Streamlit Community Cloud deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
