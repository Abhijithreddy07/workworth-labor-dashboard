from datetime import datetime, timezone
from pathlib import Path
import json
import pandas as pd
import pytest
import yaml
from workworth.series import SERIES
from workworth.transform import parse_response, merge_observations, prepare
from workworth.calendar import parse_calendar, due
from scripts import update_data

ROOT = Path(__file__).resolve().parents[1]


def response():
    return {'status': 'REQUEST_SUCCEEDED', 'Results': {'series': [
        {'seriesID': sid, 'data': [{'year': '2025', 'period': 'M01', 'value': '100', 'footnotes': [{}]}]}
        for sid in SERIES]}}


def raw_history():
    # 49 months ensure three displayed years with prior-year comparison values.
    rows = []
    for i, date in enumerate(pd.date_range('2022-01-01', periods=49, freq='MS')):
        for sid, value in zip(SERIES, [150000+i*100, 4, 62, 30+i/10, 35, 300+i]):
            rows.append({'date': date.strftime('%Y-%m-%d'), 'series_id': sid, 'value': value, 'footnotes': ''})
    return pd.DataFrame(rows)


def test_real_earnings_and_exact_growth():
    raw = raw_history()
    df = prepare(raw)
    assert df.iloc[0].nominal_weekly_earnings == 1050
    assert df.iloc[0].real_weekly_earnings == 350
    now, before = df.iloc[12], df.iloc[0]
    assert now.real_weekly_earnings_yoy_pct == pytest.approx((31.2/30 * 300/312 - 1)*100)
    assert now.real_weekly_earnings_mom_pct == pytest.approx((now.real_weekly_earnings/df.iloc[11].real_weekly_earnings-1)*100)
    assert df.iloc[1].payroll_change_thousands == 100
    assert pd.isna(before.real_weekly_earnings_yoy_pct)


def test_missing_cpi_and_calendar_gap_not_filled():
    raw = raw_history()
    raw = raw[~((raw.series_id == 'CUSR0000SA0') & (raw.date == '2023-01-01'))]
    raw = raw[raw.date != '2023-02-01']
    df = prepare(raw).set_index('date')
    assert pd.isna(df.loc['2023-01-01', 'real_weekly_earnings'])
    assert pd.isna(df.loc['2023-02-01', 'nominal_weekly_earnings'])
    assert pd.isna(df.loc['2023-03-01', 'real_weekly_earnings_mom_pct'])
    assert pd.isna(df.loc['2024-01-01', 'real_weekly_earnings_yoy_pct'])


def test_revisions_appends_and_idempotence():
    old = raw_history()
    new = old.iloc[-6:].copy()
    new.loc[new.series_id == 'CES0000000001', 'value'] = 999
    future = new.copy(); future['date'] = '2026-02-01'
    merged = merge_observations(old, pd.concat([new, future, future]))
    assert len(merged) == len(old) + 6
    assert merged[(merged.date == '2026-01-01') & (merged.series_id == 'CES0000000001')].value.iloc[0] == 999
    pd.testing.assert_frame_equal(merged, merge_observations(merged, pd.concat([new, future])))
    missing = new.copy(); missing['value'] = float('nan')
    pd.testing.assert_frame_equal(merged, merge_observations(merged, missing))


def test_api_failure_missing_series_and_duplicates():
    with pytest.raises(ValueError): parse_response({'status': 'REQUEST_FAILED', 'message': ['quota']})
    payload = response(); payload['Results']['series'].pop()
    with pytest.raises(ValueError): parse_response(payload)
    payload = response(); item = payload['Results']['series'][0]['data'][0]
    payload['Results']['series'][0]['data'].append(dict(item))
    assert len(parse_response(payload)) == 6
    payload['Results']['series'][0]['data'].append(dict(item, value='101'))
    with pytest.raises(ValueError): parse_response(payload)


@pytest.mark.parametrize('value', ['inf', 'NaN', '-1', '0'])
def test_invalid_cpi_rejected(value):
    payload = response(); payload['Results']['series'][-1]['data'][0]['value'] = value
    with pytest.raises(ValueError): parse_response(payload)


def test_annual_average_ignored_missing_marker_supported():
    payload = response()
    payload['Results']['series'][0]['data'] += [dict(year='2025', period='M13', value='999'), dict(year='2025', period='M02', value='-')]
    frame = parse_response(payload)
    assert len(frame) == 7
    assert frame.value.isna().sum() == 1


def calendar_fixture():
    return b'''BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nDTSTART;TZID=America/New_York:20260306T083000\r\nSUMMARY:Employment Situation\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nDTSTART;TZID=America/New_York:20260714T083000\r\nSUMMARY:Consumer Price Index\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nDTSTART:20260714T140000Z\r\nSUMMARY:Other survey\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n'''


def test_release_timing_dst_and_retries():
    events = parse_calendar(calendar_fixture())
    assert events[0]['release_at'] == '2026-03-06T13:30:00+00:00'
    assert events[1]['release_at'] == '2026-07-14T12:30:00+00:00'
    assert not due(events, datetime(2026, 7, 14, 12, 39, tzinfo=timezone.utc))
    assert due(events, datetime(2026, 7, 14, 12, 40, tzinfo=timezone.utc))
    assert due(events, datetime(2026, 7, 15, 12, 40, tzinfo=timezone.utc))
    assert not due(events, datetime(2026, 7, 18, 12, 40, tzinfo=timezone.utc))
    with pytest.raises(ValueError): parse_calendar(b'BEGIN:VCALENDAR\r\nVERSION:2.0\r\nEND:VCALENDAR')


def test_collector_idempotent_and_failure_preserves_files(tmp_path, monkeypatch):
    monkeypatch.setattr(update_data, 'fetch_calendar', lambda: [])
    monkeypatch.setattr(update_data, 'collect', lambda now: raw_history())
    assert update_data.run(force=True, data_dir=tmp_path)
    before = {f.name: f.read_bytes() for f in tmp_path.iterdir()}
    assert not update_data.run(force=True, data_dir=tmp_path)
    assert before == {f.name: f.read_bytes() for f in tmp_path.iterdir()}
    def fail(now): raise ValueError('API unavailable')
    monkeypatch.setattr(update_data, 'collect', fail)
    with pytest.raises(ValueError): update_data.run(force=True, data_dir=tmp_path)
    assert before == {f.name: f.read_bytes() for f in tmp_path.iterdir()}
    assert not update_data.run(force=False, data_dir=tmp_path)  # no fetch on non-release days


def test_workflows_and_saved_data():
    for path in (ROOT / '.github/workflows').glob('*.yml'):
        workflow = yaml.safe_load(path.read_text())
        assert 'jobs' in workflow
    update = yaml.safe_load((ROOT / '.github/workflows/update-data.yml').read_text())
    # PyYAML's YAML 1.1 treats the unquoted key 'on' as True.
    triggers = update.get('on', update.get(True))
    assert triggers['schedule'][0]['cron'] == '40 12,13,14,15 * * *'
    assert update['permissions'] == {'contents': 'write'}
    assert update['concurrency']['cancel-in-progress'] is False
    frame = pd.read_csv(ROOT / 'data/dashboard.csv')
    assert not frame.date.duplicated().any()
    assert len(frame) >= 36
    assert frame.real_weekly_earnings.notna().sum() >= 36
    assert set(pd.read_csv(ROOT / 'data/observations.csv').series_id) == set(SERIES)


def test_calendar_host_denial_uses_saved_official_dates(tmp_path, monkeypatch):
    from datetime import timedelta
    import requests
    from workworth import calendar
    snapshot = tmp_path / 'release_calendar.json'
    now = datetime.now(timezone.utc)
    events = [{'title': 'Consumer Price Index', 'release_at': (now + timedelta(days=2)).isoformat()}]
    snapshot.write_text(json.dumps({'source': calendar.URL, 'saved_at': now.isoformat(), 'events': events}))
    monkeypatch.setattr(calendar, 'CACHE', snapshot)
    monkeypatch.setattr(calendar, 'STATUS', {})
    def denied(*args, **kwargs): raise requests.HTTPError('403 Forbidden')
    monkeypatch.setattr(calendar.requests, 'get', denied)
    assert calendar.fetch_calendar() == events
    assert calendar.STATUS['source'] == 'saved official calendar'
    assert not calendar.STATUS['poll_fallback']
    snapshot.write_text(json.dumps({'source': calendar.URL, 'saved_at': (now-timedelta(days=8)).isoformat(), 'events': events}))
    calendar.fetch_calendar()
    assert calendar.STATUS['poll_fallback']
    assert calendar.fallback_due(datetime(2026, 7, 14, 12, 40, tzinfo=timezone.utc))
    assert not calendar.fallback_due(datetime(2026, 12, 14, 12, 40, tzinfo=timezone.utc))
    assert calendar.fallback_due(datetime(2026, 12, 14, 13, 40, tzinfo=timezone.utc))
    snapshot.unlink()
    with pytest.raises(ValueError): calendar.fetch_calendar()


def test_live_calendar_wins_and_does_not_rewrite_unchanged_schedule(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from workworth import calendar
    snapshot = tmp_path / 'release_calendar.json'
    monkeypatch.setattr(calendar, 'CACHE', snapshot)
    monkeypatch.setattr(calendar, 'STATUS', {})
    monkeypatch.setattr(calendar.requests, 'get', lambda *a, **kw: SimpleNamespace(content=calendar_fixture(), raise_for_status=lambda: None))
    assert len(calendar.fetch_calendar()) == 2
    assert calendar.STATUS['source'] == 'live official calendar'
    before = snapshot.read_bytes()
    calendar.fetch_calendar()
    assert before == snapshot.read_bytes()
