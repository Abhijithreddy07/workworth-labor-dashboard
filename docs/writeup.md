# WorkWorth: U.S. Employment and Purchasing Power Dashboard

Abhijith Reddy Patlori | ECON 8320 - Tools for Data Analysis | December 12, 2026

## 1. Project purpose and data

WorkWorth answers a simple question: when the U.S. adds jobs, does an average worker's weekly pay also buy more? More jobs and higher wages can be good signs. However, prices may rise at the same time, and workers may work fewer hours. This project brings employment, wages, hours and prices together so users can compare them.

The dashboard uses Python and pandas to collect and prepare official monthly data from the U.S. Bureau of Labor Statistics (BLS). Streamlit displays the results as an interactive website, and Plotly creates the charts. The code and saved data are stored in GitHub. The working dashboard is available at https://workworth-labor-dashboard-us.streamlit.app/.

The project includes six BLS series. Total nonfarm payroll employment shows the number of jobs. The unemployment rate shows the share of the labor force that is unemployed. Labor force participation shows the share of the civilian noninstitutional population, age 16 and older, that is working or looking for work. Average hourly earnings and average weekly hours describe employees on private nonfarm payrolls. The Consumer Price Index for All Urban Consumers, called CPI-U, measures changes in consumer prices.

Employment and unemployment are the two required measures for the assignment. Participation, hourly earnings and weekly hours provide three additional measures from the jobs report. CPI-U is the sixth series and is released separately. All six selected series are seasonally adjusted, meaning that BLS has adjusted for usual seasonal patterns.

The dashboard shows three years by default and stores 48 months of processed data. The extra year helps calculate annual changes at the beginning of the displayed period. A separate source file keeps all the history collected by the script. Users can change the date range, inspect charts and download the selected data as a CSV file.

The measures have different meanings. Payroll employment counts jobs, while unemployment and participation describe people. Wages and hours cover private-sector employees, while total payroll employment also includes government jobs. For this reason, the dashboard compares broad economic trends. It does not describe the exact income or living costs of an individual worker.

## 2. Collecting and preparing the data

The collection script requests the six series through the BLS Public API. It checks the response, converts values to numbers and matches observations by month. Each source observation is identified by its month and series ID. This prevents the same observation from being added more than once. When BLS revises an older value, the next refresh replaces it with the newest valid value. Annual-average records are excluded because the dashboard uses monthly data.

---PAGE---

## 3. Calculating earnings and purchasing power

Estimated weekly earnings are calculated in two steps. First, average hourly earnings are multiplied by average weekly hours. This gives nominal weekly earnings, which are measured in the dollars of that month. Second, nominal weekly earnings are divided by CPI-U and multiplied by 100. This gives real weekly earnings, which show purchasing power after adjusting for prices.

Nominal weekly earnings = average hourly earnings x average weekly hours.

Real weekly earnings = nominal weekly earnings x 100 / CPI-U.

CPI-U uses 1982-84 as its base period, with an index value of 100. Therefore, the real earnings calculation is expressed in 1982-84 dollars. These are constant dollars used for comparison, rather than the amount of cash a worker receives. The dashboard also offers a view that expresses real earnings in the first complete selected month's dollars.

For example, October 2026 hourly earnings were $38.02 and weekly hours were 34.4 in the stored data. Multiplying them gives $1,307.888, displayed as $1,307.89 per week. Using the CPI-U value of 337.476 gives real weekly earnings of about $387.55 in 1982-84 dollars. The calculations keep their precision until the result is displayed. Small differences from BLS published real earnings are possible because the input values are already rounded.

Missing data are left blank. The script does not fill a missing CPI value with the previous month's price. If any required input is unavailable, real earnings are unavailable for that month. Monthly changes compare consecutive calendar months. Annual changes compare the same month one year earlier. A change is left blank when either required observation is missing.

## 4. Dashboard sections and results

Labor Market Overview shows employment, unemployment and participation. Paycheck Reality shows hourly wages, weekly hours, inflation and real weekly earnings. Jobs vs. Purchasing Power compares changes in employment with changes in real weekly earnings. It includes monthly changes, annual changes and an index that starts both measures at 100 in the first common month.

One useful comparison is December 2023 to October 2026. In the stored data, payroll employment increased from 156.857 million to 159.215 million jobs, about 1.50 percent. Nominal weekly earnings increased by about 10.88 percent, while CPI-U increased by about 9.31 percent. Real weekly earnings increased by only about 1.44 percent. This shows that much of the nominal pay increase was offset by higher prices.

These results describe that period and national averages. They do not show that every worker experienced the same change. A relationship between job growth and earnings also does not prove that one caused the other.

---PAGE---

## 5. Automatic updates and testing

The website reads saved CSV files from the repository. Opening the dashboard does not request data from BLS. GitHub Actions handles collection separately and updates the saved dataset when new values become available. Streamlit Community Cloud then picks up the repository changes.

The workflow checks the official BLS release calendar and targets collection shortly after jobs and CPI releases. Additional checks allow for delays in the BLS API. The first hosted run received an access error from the calendar website. To handle this, the project keeps a saved copy of the official schedule. If that schedule becomes old or has no future dates, the workflow checks the data API during its scheduled release-hour checks. Logs identify when this fallback is used.

The update process refreshes recent history as well as new months, so it can include revisions. If the data have not changed, it does not create another data commit. If collection fails, the existing dataset remains available. Scheduled jobs can be delayed, so their status still needs monitoring. By December 11, November 2026 CPI had been added to the saved dataset. This allowed November real weekly earnings to be calculated at about $388.69 in 1982-84 dollars.

All 16 automated tests passed. They check earnings calculations, monthly and annual changes, missing months, duplicate observations, revisions, failed responses and release timing. Dashboard tests check the controls and confirm that the app works without requesting BLS data. Another test checks that the selected tab stays open when the date range changes. The public app was also checked, and its CSV download matched the selected stored data.

## 6. What I learned and would improve

This project helped me understand how data collection, cleaning, calculations and presentation fit together. A chart depends on the quality of the data behind it. Units and dates must be checked before comparing values. For example, using a current wage with an older month's CPI would give a misleading purchasing-power measure.

The main challenges were handling different release dates, missing values and revised data. Another challenge was making the dashboard easy to use. The date filter originally returned users to the first tab. That issue was fixed so users can stay in the section they are exploring. The project also showed why code should be tested both locally and in GitHub Actions, since access to an outside data source can differ between the two environments.

If I did a similar project again, I would add clearer alerts for delayed updates. I would also save separate copies of each data release, making it easier to compare original estimates with later revisions. Industry-level comparisons would be another useful improvement. These additions could help explain differences that national averages hide.

Overall, WorkWorth shows why higher wages alone do not tell the full story. Working hours and prices also matter. The dashboard provides a practical way to compare job growth with changes in average weekly purchasing power.

Sources: BLS Public API (https://www.bls.gov/developers/), BLS Real Earnings technical note (https://www.bls.gov/news.release/realer.tn.htm), BLS release calendar (https://www.bls.gov/schedule/), GitHub Actions documentation (https://docs.github.com/en/actions) and Streamlit Community Cloud documentation (https://docs.streamlit.io/deploy/streamlit-community-cloud).
