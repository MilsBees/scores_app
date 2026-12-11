"""Tests for `manage.py load_demo_data` (shared-009): made-up data for a local database."""
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.db import transaction
from django.db.models import Avg
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import Player
from accounts.services.players import name_key, normalise
from sjoelen.models import SjoelenGame, SjoelenScore
from squash.models import SquashMatch, SquashSession, SquashSet
from yamb.models import Game, Score, YambGame, YambScoresheet

YAMB_ROW_TOTALS = [
    'row_1_total', 'row_2_total', 'row_3_total', 'row_4_total', 'row_5_total', 'row_6_total',
    'row_h_total', 'row_l_total', 'row_fh_total', 'row_c_total', 'row_s_total', 'row_p_total',
]


def run_command():
    out = StringIO()
    call_command('load_demo_data', stdout=out)
    return out.getvalue()


def all_game_counts():
    return {
        'yamb games': Game.objects.count(),
        'yamb scores': Score.objects.count(),
        'yamb scoresheet games': YambGame.objects.count(),
        'squash sessions': SquashSession.objects.count(),
        'squash matches': SquashMatch.objects.count(),
        'sjoelen games': SjoelenGame.objects.count(),
        'players': Player.objects.count(),
    }


class RefusalTests(TestCase):
    def test_refuses_when_debug_is_off(self):
        # Tests run with DEBUG=False, like production.
        with self.assertRaisesMessage(CommandError, 'DEBUG'):
            run_command()
        self.assertEqual(Player.objects.count(), 0)

    @override_settings(DEBUG=True)
    def test_refuses_when_any_player_or_game_already_exists(self):
        def squash_match():
            p1 = Player.objects.create(name='Real One')
            p2 = Player.objects.create(name='Real Two')
            SquashMatch.objects.create(player_1=p1, player_2=p2, date_played=timezone.localdate())

        makers = {
            'a player without games': lambda: Player.objects.create(name='Real One'),
            'yamb quick game': lambda: Game.objects.create(),
            'yamb scoresheet game': lambda: YambGame.objects.create(),
            'squash session': lambda: SquashSession.objects.create(date_played=timezone.localdate()),
            'squash match': squash_match,
            'sjoelen game': lambda: SjoelenGame.objects.create(),
        }
        for label, make in makers.items():
            with self.subTest(label):
                with transaction.atomic():  # roll back each case so they stay independent
                    make()
                    before = all_game_counts()
                    with self.assertRaisesMessage(CommandError, 'already'):
                        run_command()
                    self.assertEqual(all_game_counts(), before)
                    transaction.set_rollback(True)

    @override_settings(DEBUG=True)
    def test_second_run_refuses(self):
        run_command()
        before = all_game_counts()
        with self.assertRaisesMessage(CommandError, 'already'):
            run_command()
        self.assertEqual(all_game_counts(), before)

    @override_settings(DEBUG=True)
    def test_failure_halfway_leaves_database_untouched(self):
        with mock.patch(
            'home.services.demo_data.sjoelen.create_sjoelen_games', side_effect=RuntimeError('boom')
        ):
            with self.assertRaises(RuntimeError):
                run_command()
        self.assertEqual(set(all_game_counts().values()), {0})


@override_settings(DEBUG=True)
class FillsEmptyDatabaseTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser('localadmin', 'a@example.com', 'pw-123456!')
        cls.output = run_command()

    def test_reports_what_it_made(self):
        self.assertIn('Demo data loaded', self.output)

    def test_creates_enough_games_in_every_app(self):
        self.assertGreaterEqual(Player.objects.count(), 8)
        self.assertGreaterEqual(Game.objects.count(), 30)
        self.assertGreaterEqual(YambGame.objects.count(), 15)
        # yamb-002: demo scoresheets are linked to their recorded game, like new ones in the app.
        self.assertFalse(YambGame.objects.filter(recorded_game__isnull=True).exists())
        self.assertGreaterEqual(SquashSession.objects.count(), 10)
        self.assertGreaterEqual(SquashMatch.objects.count(), 40)
        self.assertGreaterEqual(SjoelenGame.objects.count(), 25)

    def test_leaves_login_accounts_alone(self):
        users = get_user_model().objects.all()
        self.assertEqual(list(users.values_list('username', flat=True)), ['localadmin'])
        self.assertFalse(Player.objects.filter(user__isnull=False).exists())

    def test_games_are_spread_over_past_months(self):
        now = timezone.now()
        dates = list(Game.objects.values_list('played_at', flat=True))
        dates += list(YambGame.objects.values_list('created_at', flat=True))
        dates += list(SjoelenGame.objects.values_list('played_at', flat=True))
        self.assertTrue(all(d <= now for d in dates))
        self.assertLess(min(dates), now - timedelta(days=90))
        squash_dates = SquashMatch.objects.values_list('date_played', flat=True)
        self.assertLess(min(squash_dates), timezone.localdate() - timedelta(days=90))
        self.assertLessEqual(max(squash_dates), timezone.localdate())

    def test_tricky_names(self):
        names = set(Player.objects.values_list('name', flat=True))
        # Never two names the app itself would treat as the same person (spaces or capitals).
        self.assertEqual(len({name_key(n) for n in names}), len(names))
        self.assertTrue(all(n == normalise(n) for n in names))
        # Look-alikes.
        self.assertTrue({'Jan de Vries', 'Jan de Vries Jr.', 'Jaap de Vries'} <= names)

    def test_guest_played_exactly_once(self):
        guest = Player.objects.get(name='Guest Sam')
        total = (
            guest.yamb_scores.count()
            + guest.yamb_scoresheets.count()
            + guest.sjoelen_scores.count()
            + guest.squash_matches_as_p1.count()
            + guest.squash_matches_as_p2.count()
        )
        self.assertEqual(total, 1)

    def test_every_player_played_something(self):
        for player in Player.objects.all():
            with self.subTest(player.name):
                self.assertTrue(
                    player.yamb_scores.exists() or player.sjoelen_scores.exists()
                    or player.squash_matches_as_p1.exists() or player.squash_matches_as_p2.exists()
                )

    def test_squash_has_both_set_types_and_unfinished_sets(self):
        self.assertTrue(SquashMatch.objects.filter(set_type='11').exists())
        self.assertTrue(SquashMatch.objects.filter(set_type='21').exists())
        self.assertTrue(SquashSet.objects.filter(is_incomplete=True).exists())
        self.assertTrue(SquashSet.objects.filter(is_incomplete=False).exists())
        for match in SquashMatch.objects.select_related('session'):
            self.assertEqual(match.session.date_played, match.date_played)
            self.assertTrue(match.sets.exists())

    def test_yamb_scoresheets_add_up(self):
        for sheet in YambScoresheet.objects.all():
            with self.subTest(sheet.pk):
                totals = [getattr(sheet, f) for f in YAMB_ROW_TOTALS]
                self.assertNotIn(None, totals)
                self.assertEqual(sheet.final_score, sum(totals))

    def test_yamb_averages_look_like_real_games(self):
        # The owner's real games average 500-600: over 600 is really good, 500 not so good.
        self.assertTrue(500 <= Score.objects.aggregate(avg=Avg('score'))['avg'] <= 600)
        averages = dict(
            Player.objects.annotate(avg=Avg('yamb_scores__score'))
            .filter(avg__isnull=False).values_list('name', 'avg')
        )
        for name, avg in averages.items():
            with self.subTest(name):
                self.assertTrue(480 <= avg <= 680, avg)
        self.assertGreater(averages['Jan de Vries'], 600)  # the strongest player
        self.assertLess(averages['Pieter Smit'], 550)      # one of the weakest

    def test_yamb_scoresheet_games_also_have_quick_scores(self):
        # The real flow: after a scoresheet game, the final scores are saved as a quick game too.
        sheet_finals = sorted(YambScoresheet.objects.values_list('final_score', flat=True))
        quick = sorted(Score.objects.values_list('score', flat=True))
        for final in sheet_finals:
            self.assertIn(final, quick)

    def test_sjoelen_has_a_few_blank_rounds(self):
        self.assertTrue(SjoelenScore.objects.filter(round_3__isnull=True).exists())
        self.assertTrue(SjoelenScore.objects.filter(round_3__isnull=False).exists())

    def test_leaderboard_and_statistics_pages_show_the_data(self):
        self.client.force_login(self.admin)
        for name in [
            'scores:leaderboard', 'scores:yamb_statistics', 'scores:yamb_dashboard',
            'squash:leaderboard', 'squash:statistics', 'squash:h2h',
            'sjoelen:leaderboard', 'sjoelen:statistics',
        ]:
            with self.subTest(name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'Jan de Vries')
