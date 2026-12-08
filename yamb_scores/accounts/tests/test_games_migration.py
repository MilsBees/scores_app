"""The part 2 migrations move every game to the shared player, and back again (shared-004b)."""
from datetime import date

from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

PART_1 = [('yamb', '0002_player_person'), ('squash', '0006_squashplayer_person'),
          ('sjoelen', '0003_sjoelenplayer_person'), ('accounts', '0002_player')]
PART_2 = [('yamb', '0003'), ('squash', '0007'), ('sjoelen', '0004')]


def migrate_to(targets):
    for app, target in targets:
        call_command('migrate', app, target, verbosity=0)


def models_at(targets):
    """The models exactly as they were at these migrations."""
    return MigrationExecutor(connection).loader.project_state(targets).apps


class GamesMigrationTests(TransactionTestCase):
    def tearDown(self):
        migrate_to(PART_2)  # leave the database at the current schema for other tests

    def make_part_1_data(self):
        old = models_at(PART_1)
        Person = old.get_model('accounts', 'Player')
        YambPlayer = old.get_model('yamb', 'Player')
        SquashPlayer = old.get_model('squash', 'SquashPlayer')
        SjoelenPlayer = old.get_model('sjoelen', 'SjoelenPlayer')

        guus = Person.objects.create(name='Guus')
        yamb_guus = YambPlayer.objects.create(name='Guus', person=guus)
        yamb_anna = YambPlayer.objects.create(name='anna ')  # never linked: no person yet
        squash_guus = SquashPlayer.objects.create(name='guus', person=guus)
        squash_milan = SquashPlayer.objects.create(name='Milan', person=Person.objects.create(name='Milan'))
        sjoelen_guus = SjoelenPlayer.objects.create(name='GUUS', person=guus)

        game = old.get_model('yamb', 'Game').objects.create()
        old.get_model('yamb', 'Score').objects.create(game=game, player=yamb_guus, score=300)
        old.get_model('yamb', 'Score').objects.create(game=game, player=yamb_anna, score=200)
        yamb_game = old.get_model('yamb', 'YambGame').objects.create()
        old.get_model('yamb', 'YambScoresheet').objects.create(game=yamb_game, player=yamb_anna, final_score=500)
        old.get_model('squash', 'SquashMatch').objects.create(
            player_1=squash_guus, player_2=squash_milan, date_played=date(2026, 12, 1))
        sjoelen_game = old.get_model('sjoelen', 'SjoelenGame').objects.create()
        old.get_model('sjoelen', 'SjoelenScore').objects.create(game=sjoelen_game, player=sjoelen_guus, round_1=10)

    def test_forward_every_game_points_at_the_shared_player(self):
        migrate_to(PART_1)
        self.make_part_1_data()

        migrate_to(PART_2)

        from accounts.models import Player
        from sjoelen.models import SjoelenScore
        from squash.models import SquashMatch
        from yamb.models import Score, YambScoresheet
        self.assertEqual(sorted(s.player.name for s in Score.objects.all()), ['Guus', 'anna'])
        self.assertEqual(YambScoresheet.objects.get().player.name, 'anna')
        match = SquashMatch.objects.get()
        self.assertEqual((match.player_1.name, match.player_2.name), ('Guus', 'Milan'))
        self.assertEqual(SjoelenScore.objects.get().player.name, 'Guus')
        self.assertEqual(Player.objects.count(), 3)  # Guus, Milan, and anna (linked on the way)

    def test_backward_restores_the_old_links(self):
        migrate_to(PART_1)
        self.make_part_1_data()
        migrate_to(PART_2)

        # A player added after the switch has no old per-game record yet.
        from accounts.models import Player
        from sjoelen.models import SjoelenGame, SjoelenScore
        newcomer = Player.objects.create(name='Newcomer')
        SjoelenScore.objects.create(game=SjoelenGame.objects.create(), player=newcomer, round_1=5)

        migrate_to(PART_1)

        old = models_at(PART_1)
        names = sorted(s.player.name for s in old.get_model('yamb', 'Score').objects.all())
        self.assertEqual(names, ['Guus', 'anna '])
        match = old.get_model('squash', 'SquashMatch').objects.get()
        self.assertEqual((match.player_1.name, match.player_2.name), ('guus', 'Milan'))
        sjoelen_names = sorted(s.player.name for s in old.get_model('sjoelen', 'SjoelenScore').objects.all())
        self.assertEqual(sjoelen_names, ['GUUS', 'Newcomer'])
        newcomer_record = old.get_model('sjoelen', 'SjoelenPlayer').objects.get(name='Newcomer')
        self.assertEqual(newcomer_record.person.name, 'Newcomer')

    def test_backward_never_hands_games_to_someone_elses_old_record(self):
        migrate_to(PART_1)
        self.make_part_1_data()
        migrate_to(PART_2)

        # Milan plays Sjoelen for the first time, then someone else takes over his old squash name.
        from accounts.models import Player
        from squash.models import SquashMatch
        milan = Player.objects.get(name='Milan')
        newcomer = Player.objects.create(name='Newcomer')
        SquashMatch.objects.create(player_1=newcomer, player_2=milan, date_played=date(2026, 12, 2))
        milan.name = 'Milan Old'
        milan.save()
        newcomer.name = 'Milan'
        newcomer.save()

        migrate_to(PART_1)

        old = models_at(PART_1)
        match = old.get_model('squash', 'SquashMatch').objects.get(date_played=date(2026, 12, 2))
        self.assertNotEqual(match.player_1_id, match.player_2_id)
        self.assertEqual(match.player_1.person.name, 'Milan')
        self.assertEqual(match.player_1.name, 'Milan (%d)' % newcomer.pk)
