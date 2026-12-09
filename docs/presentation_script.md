# WorkWorth: five-minute dashboard presentation

Presenter: Abhijith Reddy Patlori | ECON 8320, Tools for Data Analysis

Use this as a draft narration in your own voice. Figures below refer to the December 9, 2026 stored snapshot. Recheck them immediately before recording if the dataset changes. Record the deployed app, or clearly label a local demonstration if deployment is pending. Aim for about 120-130 words per minute and leave time to click.

## 0:00-0:35 | Introduce the question

**Show:** Dashboard title and three tabs.

“Hi everyone, I'm Abhijith, and my project is WorkWorth, a U.S. Employment and Purchasing Power Dashboard. My question is simple: when the economy adds jobs, does an average worker's weekly pay buy more goods and services? A higher wage alone does not answer that question. Working hours and prices also matter. I built this dashboard to bring those measures together in one place.”

## 0:35-1:20 | Explain the six series

**Show:** Labor Market Overview, then expand the series table briefly.

“I used six official monthly series from the Bureau of Labor Statistics. Total nonfarm employment and the unemployment rate meet the required measures. I also included labor force participation, average hourly earnings, and average weekly hours from the jobs report. CPI-U is the sixth series, and I use it to adjust earnings for inflation. All six series are seasonally adjusted. The dashboard displays three years by default and stores extra history for annual comparisons. Payroll employment counts jobs, while unemployment and participation come from the household survey, so their definitions are different.”

## 1:20-2:00 | Demonstrate the labor market view

**Show:** Date selector and payroll chart; hover over a month.

“The first section shows the labor market. I can change the date range and hover over a chart to inspect a month. The cards show employment, unemployment, and participation for the last selected month. Payroll employment is displayed in millions of jobs. Changes in the rates are percentage points. In the current snapshot, jobs data reach November 2026. The source table also shows the latest month for each series, which helps us see whether the data are aligned.”

## 2:00-2:55 | Explain purchasing power

**Show:** Paycheck Reality. Switch from constant dollars to selected starting month dollars.

“The second section looks at the paycheck. First, I multiply average hourly earnings by average weekly hours to estimate nominal weekly earnings. Then I divide by CPI-U over 100. This expresses real weekly earnings in constant 1982-to-1984 dollars. I can also display real earnings in the first complete selected month's dollars, which makes nominal and real pay easier to compare. For October 2026, the stored inputs give about 1,307 dollars and 89 cents in nominal weekly earnings, and 387 dollars and 55 cents in constant dollars. Those are different dollar bases, not two different actual paychecks. November CPI is not available yet in this snapshot, so the app leaves November real earnings blank.”

## 2:55-3:40 | Compare jobs and purchasing power

**Show:** Jobs vs. Purchasing Power. Select index, then annual change.

“The third section compares employment and real pay growth. An index starts both at 100 in the first common month, so I can compare changes without mixing job counts and dollar amounts. Between December 2023 and October 2026, payrolls increased about 1.50 percent. Nominal weekly earnings rose about 10.88 percent, but real weekly earnings rose about 1.44 percent. Prices absorbed much of the nominal increase. This is a descriptive comparison of national averages; it does not show that job growth caused a particular change in pay.”

## 3:40-4:25 | Explain the pipeline and challenges

**Show:** GitHub update workflow and stored CSV. Open a successful run if one has been verified.

“One challenge was separating data collection from the website. The dashboard reads stored CSV files, so each visitor does not trigger a BLS request. GitHub Actions checks the official release calendar and targets ten minutes after jobs and CPI releases, with additional retries. The collector refreshes recent history to capture revisions, merges by series and month, and avoids duplicate rows. Another challenge was missing data. October 2025 CPI is absent from the retrieved source, and the app does not invent a price for that month. Tests check these gaps, calculations, revisions, release timing, and the dashboard itself.”

## 4:25-5:00 | Reflection and future improvements

**Show:** Return to the dashboard and comparison chart.

“This project helped me connect API collection, pandas transformations, automation, and interactive charts. It also showed why units, release dates, and missing values matter as much as drawing a chart. If I repeated the project, I would add better alerts for delayed releases, preserve separate historical data vintages, and include more detail about differences across industries. WorkWorth gives a useful starting point for comparing jobs with purchasing power, while keeping the definitions and limitations visible. Thank you.”

## Recording checks

- Review reflection wording so it accurately describes what you learned.
- Rehearse with a timer; cut a sentence if chart navigation takes extra time.
- Use a readable browser zoom and hide unrelated tabs or notifications.
- Verify the deployed app and Actions run before describing either as successful.
- Upload to YouTube as **unlisted** or **public**, never private.
- Test the video and dashboard links in a signed-out browser before submitting.
