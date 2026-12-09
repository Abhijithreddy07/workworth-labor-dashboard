"""Six seasonally adjusted national BLS series from the submitted proposal."""
SERIES = {
    'CES0000000001': ('payroll_thousands', 'Total nonfarm payroll employment', 'Thousands of jobs'),
    'LNS14000000': ('unemployment_rate', 'Unemployment rate', 'Percent'),
    'LNS11300000': ('participation_rate', 'Labor force participation rate', 'Percent'),
    'CES0500000003': ('hourly_earnings', 'Average hourly earnings, all private employees', 'Dollars/hour'),
    'CES0500000002': ('weekly_hours', 'Average weekly hours, all private employees', 'Hours/week'),
    'CUSR0000SA0': ('cpi', 'CPI-U, all items, U.S. city average', 'Index, 1982-84=100'),
}
COLUMNS = [value[0] for value in SERIES.values()]
