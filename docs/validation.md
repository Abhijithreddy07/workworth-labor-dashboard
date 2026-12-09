# Validation record

Initial implementation: December 9, 2026, Python 3.12.

## Observed locally

- Live BLS API collection succeeded for all six proposed series: 353 monthly source observations in the initial request.
- Stored dashboard has 48 calendar rows (December 2022-November 2026), with the latest 36 selected by default.
- A second live collection returned `Unchanged`, confirming the same payload does not produce a data update.
- `python -m pytest -q`: **16 passed**. This includes exact CPI arithmetic, month and year changes, missing prices, missing calendar months, duplicate conflicts, revision replacement, append/idempotence, failed responses, invalid values, calendar DST/retry windows, workflow structure, and offline Streamlit widget tests, and selected-tab persistence across date changes.
- Streamlit AppTest opened the app, changed earnings modes, changed comparison modes, and selected one month while outbound requests through the requests library were blocked.
- Write-up rendered to four letter-size pages; all four pages were visually inspected.

## Snapshot checks

- Jobs, rates, earnings and hours: latest November 2026.
- CPI-U: latest October 2026; November real earnings correctly blank.
- October 2025 CPI absent in the retrieved source; October 2026 annual real earnings growth correctly blank.
- October 2026 nominal weekly earnings = 38.02 x 34.4 = 1307.888.
- October 2026 real weekly earnings = 1307.888 x 100 / 337.476 = 387.5499295 (1982-84 dollars).

## Hosted verification

GitHub-hosted Project checks passed. The first Update BLS data run failed on HTTP 403 from the official calendar host, preserving the dataset. A saved official calendar and stale-snapshot polling fallback were then implemented; the revised hosted update run succeeded: [Update BLS data, run 48371411158](https://github.com/Abhijithreddy07/workworth-labor-dashboard/actions/runs/48371411158). At that stage it ran the original 15 tests, used the saved official calendar after the live host denial, successfully requested the BLS API, and detected unchanged data. The no-change commit step passed. This verifies hosted collection and the no-change path; a future release still needs observation to confirm a new-data bot commit and live app refresh. [Project checks, run 48371410851](https://github.com/Abhijithreddy07/workworth-labor-dashboard/actions/runs/48371410851) also passed. The dashboard is deployed at https://workworth-labor-dashboard-us.streamlit.app/. Live checks confirmed all three sections, date changes, both earnings views and all three comparison modes. The downloaded 35-month CSV matched the selected stored rows and every column. The later tab-persistence fix was tested with 16 passing local tests and verified on the public app in both non-default tabs. Local tests validate workflow configuration and collector behavior, not an actual future scheduled event. The next BLS release must still be monitored to verify real-world schedule timing.


## Current 16-test suite

[Project checks, run 48421856743](https://github.com/Abhijithreddy07/workworth-labor-dashboard/actions/runs/48421856743) passed for the tab-persistence update (commit `7dd0238`). The current suite has 16 tests. The earlier update-run count of 15 above is a historical result, not the current total.
