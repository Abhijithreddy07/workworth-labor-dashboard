"""WorkWorth: an offline, three-section Streamlit dashboard."""
import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from workworth.series import SERIES

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='WorkWorth | Jobs & purchasing power', page_icon='📊', layout='wide')
st.markdown('''<style>.block-container {padding-top:2.2rem;max-width:1400px}
[data-testid="stMetric"] {background:#152238;padding:20px;border-radius:12px;border:1px solid #2c405b}
h1 {letter-spacing:-1.5px} footer {visibility:hidden}</style>''', unsafe_allow_html=True)


def load_data():
    # Local files only. No requests, BLS client, API key, or collection import here.
    frame = pd.read_csv(ROOT / 'data/dashboard.csv', parse_dates=['date'])
    metadata = json.loads((ROOT / 'data/metadata.json').read_text())
    if frame.empty or frame.date.duplicated().any():
        raise ValueError('The stored dataset is empty or contains duplicate months.')
    return frame.sort_values('date'), metadata


try:
    all_data, meta = load_data()
except (OSError, ValueError) as exc:
    st.error(f'Stored data could not be loaded: {exc}')
    st.stop()

st.caption('U.S. EMPLOYMENT & PURCHASING POWER')
st.title('WorkWorth')
st.markdown('### More jobs. More pay. More purchasing power?')
st.write('Explore how employment, working hours, wages, and prices move together across the U.S. economy.')

with st.sidebar:
    st.header('Explore the data')
    available = all_data.date.dt.strftime('%Y-%m').tolist()
    # Show 36 months by default, retaining additional history for comparisons.
    chosen = st.select_slider('Date range', options=available,
                              value=(available[max(0, len(available)-36)], available[-1]))
    st.caption('Changes use calendar months and the full saved history, even when the chart is filtered.')
    st.divider()
    st.markdown('**Source: U.S. Bureau of Labor Statistics**')
    st.caption('All six series are seasonally adjusted. Payrolls count jobs; household survey rates count people.')
    st.caption(f"Dataset updated (UTC): {meta['updated_at'][:19].replace('T', ' ')}")
    st.caption('Charts read stored files. Opening this page does not collect data.')
    st.link_button('View code & methods', 'https://github.com/Abhijithreddy07/workworth-labor-dashboard')

mask = all_data.date.dt.strftime('%Y-%m').between(*chosen)
data = all_data.loc[mask].copy()
latest = data.iloc[-1]
complete = data.dropna(subset=['real_weekly_earnings', 'payroll_thousands'])
st.caption(f"Selected period: {chosen[0]} to {chosen[1]} • {len(data)} calendar months")
if pd.isna(latest.real_weekly_earnings):
    st.info('The latest selected month has incomplete wage, hours, or CPI data. Real earnings are shown only where all inputs are available; prices are never carried forward.')


def chart(frame, columns, labels, title, unit):
    plot = frame[['date'] + columns].rename(columns=labels).melt('date', var_name='Measure', value_name=unit)
    fig = px.line(plot, x='date', y=unit, color='Measure', title=title,
                  color_discrete_sequence=['#4fd1c5', '#f6bd60', '#91a7ff'], template='plotly_dark')
    fig.update_traces(connectgaps=False)
    fig.update_layout(xaxis_title=None, legend_title=None, margin=dict(l=10, r=10, t=55, b=20),
                      hovermode='x unified', height=360, paper_bgcolor='rgba(0,0,0,0)',
                      plot_bgcolor='#0b1220', font_color='#e6edf7',
                      xaxis_gridcolor='#26354a', yaxis_gridcolor='#26354a')
    st.plotly_chart(fig, use_container_width=True)


def metric(container, label, value, delta=None, fmt=',.2f', suffix='', delta_suffix=''):
    shown = 'Not available' if pd.isna(value) else f'{value:{fmt}}{suffix}'
    difference = None if delta is None or pd.isna(delta) else f'{delta:+.2f}{delta_suffix} vs previous month'
    container.metric(label, shown, difference, delta_color='off')


# Keep the active section stable when filters add/remove the missing-data notice.
labor, paycheck, comparison = st.tabs(
    ['Labor Market Overview', 'Paycheck Reality', 'Jobs vs. Purchasing Power'],
    key='dashboard_section', on_change='rerun',
)
with labor:
    st.subheader('The national labor market')
    st.caption(f"Snapshot: {latest.date:%B %Y}. Employment is in millions of jobs; changes in rates are percentage points.")
    cards = st.columns(3)
    metric(cards[0], 'Nonfarm payrolls (millions)', latest.payroll_thousands/1000,
           latest.payroll_change_thousands/1000, fmt=',.3f', delta_suffix=' million')
    metric(cards[1], 'Unemployment rate', latest.unemployment_rate, latest.unemployment_rate_mom_pp,
           suffix='%', delta_suffix=' pp')
    metric(cards[2], 'Labor force participation', latest.participation_rate, latest.participation_rate_mom_pp,
           suffix='%', delta_suffix=' pp')
    plot = data.assign(payroll_millions=data.payroll_thousands / 1000)
    chart(plot, ['payroll_millions'], {'payroll_millions': 'Nonfarm jobs'}, 'Payroll employment', 'Millions of jobs')
    left, right = st.columns(2)
    with left:
        chart(data, ['unemployment_rate'], {'unemployment_rate': 'Unemployment'}, 'Unemployment rate', 'Percent of labor force')
    with right:
        chart(data, ['participation_rate'], {'participation_rate': 'Participation'}, 'Labor force participation', 'Percent of population age 16+')
    st.caption('The two rates use different denominators. Participation is the labor force as a share of the civilian noninstitutional population age 16+; unemployment is the unemployed share of the labor force.')
with paycheck:
    st.subheader('What does a weekly paycheck buy?')
    st.caption('Wages and hours cover all employees on private nonfarm payrolls; they do not cover government employees.')
    cards = st.columns(3)
    metric(cards[0], 'Average hourly earnings', latest.hourly_earnings, fmt=',.2f', suffix=' USD/hour')
    metric(cards[1], 'Average weekly hours', latest.weekly_hours, fmt='.1f', suffix=' hours')
    metric(cards[2], 'CPI-U inflation, year over year', latest.cpi_yoy_pct, suffix='%')
    if not complete.empty:
        last = complete.iloc[-1]
        st.markdown(f"**Latest comparable month in selection: {last.date:%B %Y}** — estimated nominal weekly earnings: "
                    f"**${last.nominal_weekly_earnings:,.2f}**; real weekly earnings: **${last.real_weekly_earnings:,.2f} in 1982–84 dollars**.")
    mode = st.radio('Earnings view', ['Constant 1982–84 dollars', 'Selected starting month dollars'], horizontal=True)
    if mode.startswith('Selected'):
        valid = data.dropna(subset=['cpi', 'real_weekly_earnings'])
        if not valid.empty:
            base = valid.iloc[0]
            plot = data.assign(rebased_real=data.real_weekly_earnings * base.cpi/100)
            chart(plot, ['nominal_weekly_earnings', 'rebased_real'],
                  {'nominal_weekly_earnings': 'Nominal weekly earnings', 'rebased_real': f'Real weekly earnings ({base.date:%Y-%m} dollars)'},
                  'Nominal pay and purchasing power', 'Dollars per week')
        else:
            st.info('No common earnings and CPI observations in this selection.')
    else:
        chart(data, ['real_weekly_earnings'], {'real_weekly_earnings': 'Real weekly earnings'},
              'Inflation-adjusted weekly earnings', '1982–84 dollars per week')
    left, right = st.columns(2)
    with left:
        chart(data, ['hourly_earnings'], {'hourly_earnings': 'Hourly earnings'}, 'Hourly earnings', 'Dollars/hour')
    with right:
        chart(data, ['weekly_hours'], {'weekly_hours': 'Weekly hours'}, 'Working hours', 'Hours/week')
    st.latex(r'W_t = H_t \times A_t \qquad R_t = W_t\frac{100}{CPI_t}')
    st.caption('H = average hourly earnings; A = average weekly hours. This estimate uses published rounded components and can differ slightly from BLS published real earnings. It measures aggregate average pay, not individual take-home pay, household income, or median earnings.')
with comparison:
    st.subheader('Do jobs and purchasing power grow together?')
    growth = st.radio('Compare changes', ['Year over year', 'Month over month', 'Index: first common month = 100'], horizontal=True)
    if growth.startswith('Index'):
        if complete.empty:
            st.info('No common observations for indexing.')
        else:
            baseline = complete.iloc[0]
            plot = data.assign(jobs_index=data.payroll_thousands / baseline.payroll_thousands * 100,
                               real_index=data.real_weekly_earnings / baseline.real_weekly_earnings * 100)
            plot = plot[plot.date.ge(baseline.date)]
            chart(plot, ['jobs_index', 'real_index'], {'jobs_index': 'Employment', 'real_index': 'Real weekly earnings'},
                  f'Growth since {baseline.date:%B %Y}', 'Index')
    else:
        suffix = '_yoy_pct' if growth.startswith('Year') else '_mom_pct'
        cols = ['payroll_thousands'+suffix, 'real_weekly_earnings'+suffix]
        chart(data, cols, {cols[0]: 'Employment growth', cols[1]: 'Real weekly earnings growth'}, growth+' changes', 'Percent change')
        pairs = data.dropna(subset=cols)
        if len(pairs) >= 3:
            corr = pairs[cols[0]].corr(pairs[cols[1]])
            st.caption(f'Descriptive correlation within selection: {corr:.2f} across {len(pairs)} paired months. Shared trends, composition changes, and timing can affect this statistic; it does not establish causation.')
    st.write('Payroll growth describes the number of jobs. Real weekly earnings describe average private-sector pay after adjusting for prices. A growing number of jobs can coexist with falling purchasing power.')

with st.expander('Data, definitions, and download'):
    st.dataframe(data, use_container_width=True, hide_index=True)
    st.download_button('Download selected months (CSV)', data.to_csv(index=False).encode(), 'workworth_selected.csv', 'text/csv')
    st.dataframe(pd.DataFrame([{'Series ID': sid, 'Measure': v[1], 'Unit': v[2],
                                'Latest stored month': meta['latest_by_series'][sid][:7]} for sid, v in SERIES.items()]), hide_index=True)
    st.markdown('[BLS API](https://www.bls.gov/developers/) · [Employment Situation](https://www.bls.gov/news.release/empsit.htm) · [CPI](https://www.bls.gov/cpi/) · [Real earnings methods](https://www.bls.gov/news.release/realer.tn.htm)')
    st.caption('Monthly gaps stay missing; annual changes compare the same calendar month one year earlier. BLS preliminary observations and later revisions are retained in the source file with footnotes. National averages can change as the mix of workers and industries changes.')
