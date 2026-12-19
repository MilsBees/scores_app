"""shared-021: the "Games Over Time" chart data, shared by Yamb, Squash and Sjoelen."""
from datetime import date

from django.test import SimpleTestCase

from home.services.games_over_time import DEFAULT_PERIOD, PERIODS, games_over_time, period_start


class PeriodStartTests(SimpleTestCase):
    def test_every_period(self):
        today = date(2026, 12, 19)
        first_game = date(2024, 5, 3)
        expected = {
            '3m': date(2026, 9, 20), '6m': date(2026, 6, 20), '1y': date(2025, 12, 20),
            'ytd': date(2026, 1, 1), 'all': first_game,
        }
        self.assertEqual(list(PERIODS), list(expected))
        for period, start in expected.items():
            with self.subTest(period=period):
                self.assertEqual(period_start(period, today, first_game), start)

    def test_short_months_and_leap_years(self):
        self.assertEqual(period_start('3m', date(2026, 5, 31), None), date(2026, 3, 1))  # 28 Feb + 1 day
        self.assertEqual(period_start('3m', date(2028, 5, 31), None), date(2028, 3, 1))  # 29 Feb + 1 day
        self.assertEqual(period_start('1y', date(2028, 2, 29), None), date(2027, 3, 1))

    def test_all_without_games_is_just_today(self):
        self.assertEqual(period_start('all', date(2026, 12, 19), None), date(2026, 12, 19))

    def test_default_is_the_past_year(self):
        self.assertEqual(DEFAULT_PERIOD, '1y')


class GamesOverTimeTests(SimpleTestCase):
    def test_new_year_shows_the_new_games(self):
        # The old charts stopped at 31 December 2026 (shared-021).
        chart = games_over_time([date(2026, 12, 31), date(2027, 1, 2), date(2027, 1, 2)], date(2027, 1, 4))
        self.assertEqual(chart['total'], 3)
        self.assertEqual(chart['buckets'][-2:], [
            {'label': '28 Dec', 'title': 'Week of 28 Dec 2026', 'count': 3},
            {'label': '4 Jan', 'title': 'Week of 4 Jan 2027', 'count': 0},
        ])

    def test_past_year_in_weeks_from_monday_including_empty_weeks(self):
        chart = games_over_time([], date(2026, 12, 19))
        self.assertEqual((chart['period'], chart['period_label'], chart['bucket']), ('1y', 'Past year', 'week'))
        self.assertEqual((chart['start'], chart['end']), ('2025-12-20', '2026-12-19'))
        self.assertEqual(chart['buckets'][0]['title'], 'Week of 15 Dec 2025')  # the Monday before the start
        self.assertEqual(chart['buckets'][-1]['title'], 'Week of 14 Dec 2026')
        self.assertEqual(len(chart['buckets']), 53)
        self.assertEqual(chart['total'], 0)

    def test_games_outside_the_period_are_left_out(self):
        today = date(2026, 12, 19)
        games = [date(2025, 12, 19), date(2025, 12, 20), today, date(2026, 12, 20)]  # before, first, last, after
        chart = games_over_time(games, today)
        self.assertEqual(chart['total'], 2)
        self.assertEqual((chart['buckets'][0]['count'], chart['buckets'][-1]['count']), (1, 1))

    def test_past_3_months_in_days(self):
        chart = games_over_time([date(2026, 12, 19)] * 2, date(2026, 12, 19), '3m')
        self.assertEqual(chart['bucket'], 'day')
        self.assertEqual(len(chart['buckets']), 91)
        self.assertEqual(chart['buckets'][-1], {'label': '19 Dec', 'title': 'Sat 19 Dec 2026', 'count': 2})

    def test_all_uses_months_once_it_covers_more_than_a_year(self):
        long = games_over_time([date(2024, 5, 3), date(2024, 5, 30)], date(2026, 12, 19), 'all')
        self.assertEqual(long['bucket'], 'month')
        self.assertEqual(long['buckets'][0], {'label': 'May 2024', 'title': 'May 2024', 'count': 2})
        self.assertEqual(long['buckets'][-1]['title'], 'December 2026')
        self.assertEqual(len(long['buckets']), 32)
        short = games_over_time([date(2026, 6, 1)], date(2026, 12, 19), 'all')
        self.assertEqual((short['bucket'], short['start']), ('week', '2026-06-01'))

    def test_year_to_date_and_6_months(self):
        self.assertEqual(games_over_time([], date(2026, 1, 1), 'ytd')['buckets'][0]['title'], 'Week of 29 Dec 2025')
        self.assertEqual(games_over_time([], date(2026, 12, 19), '6m')['bucket'], 'week')

    def test_unknown_period_falls_back_to_the_default(self):
        self.assertEqual(games_over_time([], date(2026, 12, 19), 'nonsense')['period'], DEFAULT_PERIOD)
