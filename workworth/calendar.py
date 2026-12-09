"""Official calendar timestamps, with a transparent fallback for BLS host denials."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo
from icalendar import Calendar
import requests

URL = 'https://www.bls.gov/schedule/news_release/bls.ics'
CACHE = Path(__file__).resolve().parents[1] / 'data/release_calendar.json'
STATUS = {}


def parse_calendar(content):
    events = []
    for event in Calendar.from_ical(content).walk('VEVENT'):
        title = str(event.get('summary', ''))
        if not any(term in title.lower() for term in ('employment situation', 'consumer price index')):
            continue
        start = event.decoded('dtstart')
        if not isinstance(start, datetime) or start.tzinfo is None:
            raise ValueError('Release timestamp must include a timezone')
        events.append({'title': title, 'release_at': start.astimezone(timezone.utc).isoformat()})
    if not events:
        raise ValueError('No Employment Situation or CPI dates in official calendar')
    return sorted(events, key=lambda x: x['release_at'])


def fetch_calendar():
    global STATUS
    now = datetime.now(timezone.utc)
    try:
        response = requests.get(URL, timeout=60)
        response.raise_for_status()
        events = parse_calendar(response.content)
    except (requests.RequestException, ValueError) as exc:
        if not CACHE.exists():
            raise ValueError('Official calendar unavailable and no saved official snapshot exists') from exc
        snapshot = json.loads(CACHE.read_text())
        events = snapshot['events']
        if not events or snapshot['source'] != URL:
            raise ValueError('Invalid saved official calendar') from exc
        age = now - datetime.fromisoformat(snapshot['saved_at'])
        covered = any(datetime.fromisoformat(e['release_at']) >= now for e in events)
        STATUS = {'source': 'saved official calendar', 'saved_at': snapshot['saved_at'],
                  'poll_fallback': age > timedelta(days=7) or not covered,
                  'warning': f'Live calendar unavailable ({type(exc).__name__}); saved dates may have changed.'}
        print('WARNING:', STATUS['warning'])
        if STATUS['poll_fallback']:
            print('Calendar older than 7 days or lacks future events: using release-hour data polling until live calendar recovers.')
        return events
    STATUS = {'source': 'live official calendar', 'poll_fallback': False}
    snapshot = {'source': URL, 'saved_at': now.isoformat(), 'events': events}
    # Avoid timestamp-only commits on daily checks. The age records when this
    # particular schedule was saved; a live response always takes precedence.
    existing = json.loads(CACHE.read_text()) if CACHE.exists() else None
    if not existing or existing.get('events') != events:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        temporary = CACHE.with_suffix('.tmp')
        temporary.write_text(json.dumps(snapshot, indent=2) + '\n')
        temporary.replace(CACHE)
    return events


def due(events, now):
    """Start ten minutes after release; retry for 72 hours for delayed API data."""
    return [event for event in events if timedelta(minutes=10) <=
            now - datetime.fromisoformat(event['release_at']) <= timedelta(hours=72)]


def fallback_due(now):
    """An old/uncovered snapshot cannot suppress a rescheduled release forever.
    Only poll after 08:40 ET, within the existing workflow's four daily checks.
    One six-series POST per check stays below unregistered API daily limits.
    """
    eastern = now.astimezone(ZoneInfo('America/New_York'))
    return STATUS.get('poll_fallback', False) and eastern.time().replace(tzinfo=None) >= datetime.strptime('08:40', '%H:%M').time()
