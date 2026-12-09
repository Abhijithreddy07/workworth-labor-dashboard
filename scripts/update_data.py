"""Collect all six series in one request; safely refresh revisions and stored data.
Run from any directory with: python -m scripts.update_data [--force]
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from workworth.calendar import fetch_calendar, due, fallback_due
from workworth import calendar as release_calendar
from workworth.series import SERIES
from workworth.transform import parse_response, merge_observations, prepare

ROOT = Path(__file__).resolve().parents[1]
API = 'https://api.bls.gov/publicAPI/v2/timeseries/data/'


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as f:
        f.write(text)
        tmp = f.name
    os.replace(tmp, path)


def collect(now):
    # Four preceding calendar years provide 36 displayed months plus YoY warm-up.
    payload = {'seriesid': list(SERIES), 'startyear': str(now.year - 4), 'endyear': str(now.year)}
    if os.environ.get('BLS_API_KEY'):
        payload['registrationkey'] = os.environ['BLS_API_KEY']
    session = requests.Session()
    session.mount('https://', HTTPAdapter(max_retries=Retry(total=3, backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504], allowed_methods=['POST'])))
    response = session.post(API, json=payload, timeout=90)
    response.raise_for_status()
    return parse_response(response.json())


def run(force=False, data_dir=None):
    now = datetime.now(timezone.utc)
    data_dir = Path(data_dir or ROOT / 'data')
    events = fetch_calendar()  # official live schedule, or a labeled saved snapshot
    relevant = due(events, now)
    if not force and not relevant and not fallback_due(now):
        print('No release in the 10-minute to 72-hour update window. No API call.')
        return False
    incoming = collect(now)
    if pd.to_datetime(incoming.date).max() > pd.Timestamp(now.date()).replace(day=1):
        raise ValueError('BLS returned a future observation')
    raw_path = data_dir / 'observations.csv'
    old = pd.read_csv(raw_path, keep_default_na=False) if raw_path.exists() else incoming.iloc[:0].copy()
    if not old.empty:
        old['value'] = pd.to_numeric(old.value, errors='raise')
    merged = merge_observations(old, incoming)
    processed = prepare(merged)
    # Keep full source history and at least 48 calendar months in saved dashboard CSV.
    cutoff = processed.date.max() - pd.DateOffset(months=47)
    processed = processed[processed.date.ge(cutoff)]
    if len(processed) < 36 or processed.real_weekly_earnings.notna().sum() < 36:
        raise ValueError('Fewer than 36 months of usable history')
    raw_csv = merged.to_csv(index=False, float_format='%.10g')
    clean_csv = processed.to_csv(index=False, date_format='%Y-%m-%d', float_format='%.10g')
    clean_path = data_dir / 'dashboard.csv'
    changed = not raw_path.exists() or raw_path.read_text() != raw_csv or not clean_path.exists() or clean_path.read_text() != clean_csv
    if changed:
        previous = old.set_index(['date', 'series_id']).value
        current = merged.set_index(['date', 'series_id']).value
        common = previous.index.intersection(current.index)
        revisions = int(previous.loc[common].ne(current.loc[common]).sum())
        metadata = {'updated_at': now.isoformat(), 'source': API, 'seasonal_adjustment': 'All six series seasonally adjusted',
                    'real_dollars': '1982-84 dollars', 'revised_observations': revisions,
                    'latest_by_series': merged.groupby('series_id').date.max().to_dict(),
                    'release_events': relevant, 'calendar_status': release_calendar.STATUS, 'calendar_url': 'https://www.bls.gov/schedule/news_release/bls.ics',
                    'series': {sid: {'column': v[0], 'label': v[1], 'unit': v[2]} for sid, v in SERIES.items()}}
        # All validation completes before replacing any stored file. Individual writes are atomic.
        atomic_write(raw_path, raw_csv)
        atomic_write(clean_path, clean_csv)
        atomic_write(data_dir / 'metadata.json', json.dumps(metadata, indent=2) + '\n')
    print(f"{'Updated' if changed else 'Unchanged'}: {len(processed)} months; latest {processed.date.max():%Y-%m}; {len(incoming)} incoming observations")
    return changed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--force', action='store_true', help='Refresh outside official release windows')
    args = parser.parse_args()
    run(force=args.force)
