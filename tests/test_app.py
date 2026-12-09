"""Exercise actual widgets and confirm visits cannot fetch BLS data."""
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
ROOT = Path(__file__).resolve().parents[1]


def test_dashboard_offline_filters_and_modes():
    with patch('requests.sessions.Session.request', side_effect=AssertionError('Dashboard attempted network request')):
        app = AppTest.from_file(str(ROOT / 'app.py')).run(timeout=30)
        assert not app.exception
        assert len(app.tabs) == 3
        assert len(app.metric) == 6
        app.radio[0].set_value('Selected starting month dollars').run()
        assert not app.exception
        app.radio[1].set_value('Month over month').run()
        assert not app.exception
        app.radio[1].set_value('Index: first common month = 100').run()
        assert not app.exception
        bounds = app.select_slider[0].value
        app.select_slider[0].set_value((bounds[1], bounds[1])).run()
        assert not app.exception


def test_selected_section_survives_date_changes():
    app = AppTest.from_file(str(ROOT / 'app.py')).run(timeout=30)
    bounds = app.select_slider[0].value
    options = app.select_slider[0].options
    # End one month earlier: the incomplete-data notice disappears, changing
    # the layout above the tabs. Switching back inserts that notice again.
    earlier_end = options[-2]
    for section in ['Paycheck Reality', 'Jobs vs. Purchasing Power']:
        app.session_state['dashboard_section'] = section
        app.run()
        for end in [earlier_end, bounds[1]]:
            app.select_slider[0].set_value((bounds[0], end)).run()
            assert not app.exception
            assert app.session_state['dashboard_section'] == section
            container = app.get('tab_container')[0]
            assert container.proto.tab_container.default_tab_index == (1 if section == 'Paycheck Reality' else 2)
