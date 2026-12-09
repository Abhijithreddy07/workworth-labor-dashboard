"""Use official calendar timestamps, including DST and rescheduled releases."""
from datetime import datetime, timedelta, timezone
from icalendar import Calendar
import requests

URL = 'https://www.bls.gov/schedule/news_release/bls.ics'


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
    response = requests.get(URL, timeout=60)
    response.raise_for_status()
    return parse_calendar(response.content)


def due(events, now):
    """Start ten minutes after release; retry for 72 hours for delayed API data."""
    return [event for event in events if timedelta(minutes=10) <=
            now - datetime.fromisoformat(event['release_at']) <= timedelta(hours=72)]
