import unittest
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

import app as site


DUBAI = ZoneInfo('Asia/Dubai')


class ChristmasThemeTests(unittest.TestCase):
    def setUp(self):
        self.client = site.app.test_client()

    def test_seasonal_window_uses_inclusive_start_and_exclusive_midnight_expiry(self):
        active_check = getattr(site, 'is_christmas_theme_active', None)
        self.assertTrue(callable(active_check), 'the timezone-aware seasonal activation helper must exist')
        cases = (
            (datetime(2026, 11, 30, 23, 59, 59, tzinfo=DUBAI), False),
            (datetime(2026, 12, 1, 0, 0, 0, tzinfo=DUBAI), True),
            (datetime(2026, 12, 10, 18, 0, 0, tzinfo=DUBAI), True),
            (datetime(2026, 12, 24, 12, 0, 0, tzinfo=DUBAI), True),
            (datetime(2026, 12, 31, 23, 59, 59, tzinfo=DUBAI), True),
            (datetime(2027, 1, 1, 0, 0, 0, tzinfo=DUBAI), False),
            (datetime(2027, 1, 2, 12, 0, 0, tzinfo=DUBAI), False),
            (datetime(2026, 11, 30, 20, 0, 0, tzinfo=ZoneInfo('UTC')), True),
            (datetime(2026, 12, 31, 20, 0, 0, tzinfo=ZoneInfo('UTC')), False),
        )
        for now, expected in cases:
            with self.subTest(now=now):
                self.assertEqual(active_check(now), expected)

    def test_positive_sub_millisecond_time_to_expiry_rounds_up(self):
        clock = datetime(2026, 12, 31, 23, 59, 59, 999500, tzinfo=DUBAI)
        self.assertTrue(site.is_christmas_theme_active(clock))
        self.assertEqual(site.christmas_theme_remaining_ms(clock), 1)

    def test_status_endpoint_uses_server_clock_and_disables_caching(self):
        self.assertIn('/api/seasonal-theme-status', {rule.rule for rule in site.app.url_map.iter_rules()})
        cases = (
            (datetime(2026, 12, 10, 12, 0, tzinfo=DUBAI), True),
            (datetime(2026, 12, 31, 23, 59, 59, 999500, tzinfo=DUBAI), True),
            (datetime(2027, 1, 1, 0, 0, tzinfo=DUBAI), False),
        )
        for now, expected in cases:
            with self.subTest(now=now), patch.object(site, 'dubai_now', return_value=now):
                response = self.client.get('/api/seasonal-theme-status')
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json['active'], expected)
                self.assertIn('no-store', response.headers.get('Cache-Control', ''))
                if now.microsecond:
                    self.assertEqual(response.json['remaining_ms'], 1)

    def test_rendered_seasonal_resources_follow_server_eligibility(self):
        for now, expected in (
            (datetime(2026, 12, 24, 12, 0, tzinfo=DUBAI), True),
            (datetime(2027, 1, 1, 0, 0, tzinfo=DUBAI), False),
        ):
            with self.subTest(now=now), patch.object(site, 'dubai_now', return_value=now):
                response = self.client.get('/')
                markup = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 200)
                self.assertEqual('data-christmas-active="true"' in markup, expected)
                self.assertEqual('christmas-2026.css' in markup, expected)
                self.assertEqual('christmas-2026.js' in markup, expected)
                self.assertEqual('MERRY CHRISTMAS FROM DESERT CUBS' in markup, expected)
                self.assertEqual('mascot-christmas' in markup, expected)
                if expected:
                    self.assertIn('no-store', response.headers.get('Cache-Control', ''))


if __name__ == '__main__':
    unittest.main()
