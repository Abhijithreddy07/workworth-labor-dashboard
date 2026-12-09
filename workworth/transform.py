"""Pure, testable monthly transformations. Never forward-fill unavailable prices."""
import math
import pandas as pd
from workworth.series import SERIES, COLUMNS


def parse_response(payload):
    if payload.get('status') != 'REQUEST_SUCCEEDED':
        raise ValueError(f"BLS request failed: {payload.get('message')}")
    records = []
    returned = set()
    for series in payload.get('Results', {}).get('series', []):
        sid = series['seriesID']
        if sid not in SERIES:
            raise ValueError(f'Unexpected series: {sid}')
        returned.add(sid)
        for item in series.get('data', []):
            period = item['period']
            if period == 'M13':  # annual averages are not monthly observations
                continue
            if period not in [f'M{i:02}' for i in range(1, 13)]:
                raise ValueError(f'Unexpected period: {period}')
            text = str(item['value']).replace(',', '').strip()
            value = None if text in ('', '-', '—', '(NA)', 'NA') else float(text)
            if value is not None and (not math.isfinite(value) or value < 0):
                raise ValueError(f'Invalid value for {sid}: {text}')
            if value == 0 and SERIES[sid][0] not in ('unemployment_rate',):
                raise ValueError(f'Zero denominator or invalid level for {sid}')
            if SERIES[sid][0].endswith('_rate') and value is not None and value > 100:
                raise ValueError(f'Invalid percentage for {sid}')
            records.append({'date': f"{int(item['year']):04}-{period[1:]}-01", 'series_id': sid,
                            'value': value, 'footnotes': '; '.join(
                                f"{f.get('code', '')}: {f.get('text', '')}" for f in item.get('footnotes', []) if f.get('text'))})
    if returned != set(SERIES):
        raise ValueError(f'Missing requested series: {set(SERIES) - returned}')
    frame = pd.DataFrame(records)
    if frame.empty:
        raise ValueError('Empty BLS response')
    # Identical duplicates are harmless; contradictory values are ambiguous and fail.
    for _, group in frame.groupby(['date', 'series_id']):
        if group['value'].nunique(dropna=False) > 1:
            raise ValueError('Conflicting duplicate observations')
    frame = frame.drop_duplicates(['date', 'series_id'], keep='last')
    for sid in SERIES:
        if frame.loc[frame.series_id.eq(sid), 'value'].notna().sum() == 0:
            raise ValueError(f'No usable data for {sid}')
    return frame.sort_values(['date', 'series_id']).reset_index(drop=True)


def merge_observations(old, new):
    """Replace revisions, retain history and preserve old values if API omits them."""
    combined = pd.concat([old, new], ignore_index=True)
    combined = combined.dropna(subset=['value'])
    return combined.drop_duplicates(['date', 'series_id'], keep='last').sort_values(
        ['date', 'series_id']).reset_index(drop=True)


def prepare(raw):
    if raw.duplicated(['date', 'series_id']).any():
        raise ValueError('Duplicate monthly keys')
    wide = raw.pivot(index='date', columns='series_id', values='value').rename(
        columns={sid: value[0] for sid, value in SERIES.items()})
    wide.index = pd.to_datetime(wide.index)
    wide = wide.reindex(pd.date_range(wide.index.min(), wide.index.max(), freq='MS'))
    wide = wide.reindex(columns=COLUMNS).astype(float)
    wide.index.name = 'date'
    wide['nominal_weekly_earnings'] = wide.hourly_earnings * wide.weekly_hours
    # CPI-U has 1982-84=100: dollars / (index / 100).
    wide['real_weekly_earnings'] = wide.nominal_weekly_earnings / wide.cpi.where(wide.cpi.gt(0)) * 100
    for column in COLUMNS + ['nominal_weekly_earnings', 'real_weekly_earnings']:
        wide[column + '_mom_pct'] = wide[column].pct_change(fill_method=None) * 100
        wide[column + '_yoy_pct'] = wide[column].pct_change(12, fill_method=None) * 100
    wide['payroll_change_thousands'] = wide.payroll_thousands.diff()
    for column in ('unemployment_rate', 'participation_rate'):
        wide[column + '_mom_pp'] = wide[column].diff()
    return wide.reset_index()
