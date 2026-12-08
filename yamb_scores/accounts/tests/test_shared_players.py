from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from accounts.models import Player
from accounts.services.merge_players import apply_plan, build_plan
from sjoelen.models import SjoelenPlayer, SjoelenScore
from sjoelen.tests.factories import make_game as make_sjoelen_game
from squash.models import SquashMatch, SquashPlayer, SquashSet
from squash.tests.factories import make_match
from yamb.models import Player as YambPlayer, Score
from yamb.tests.factories import make_game as make_yamb_game


def unlinked(model, name):
    """A per-game player as it exists before the merge: no shared player yet."""
    obj = model.objects.create(name=name)
    model.objects.filter(pk=obj.pk).update(person=None)
    Player.objects.filter(name__iexact=' '.join(name.split())).delete()
    obj.refresh_from_db()
    return obj


def run(*args):
    out = StringIO()
    call_command('merge_players', *args, stdout=out)
    return out.getvalue()


class SharedPlayerModelTests(TestCase):
    def test_names_are_unique_ignoring_capitals(self):
        Player.objects.create(name='Guus')
        with self.assertRaises(IntegrityError):
            Player.objects.create(name='guus')

    def test_deleting_the_login_account_keeps_the_player_and_their_games(self):
        user = get_user_model().objects.create_user('guus', password='x-123456789')
        person = Player.objects.create(name='Guus', user=user)
        make_match(person, Player.objects.create(name='Milan'), [(11, 5)])

        user.delete()

        person.refresh_from_db()
        self.assertIsNone(person.user)
        self.assertEqual(SquashMatch.objects.count(), 1)


class NewPerGamePlayersLinkThemselvesTests(TestCase):
    def test_new_player_in_each_game_gets_one_shared_player(self):
        yamb = YambPlayer.objects.create(name='Mama')
        squash = SquashPlayer.objects.create(name='mama ')
        sjoelen = SjoelenPlayer.objects.create(name='MAMA')
        self.assertEqual(Player.objects.count(), 1)
        self.assertEqual({yamb.person_id, squash.person_id, sjoelen.person_id}, {Player.objects.get().pk})

    def test_saving_again_keeps_the_link(self):
        yamb = YambPlayer.objects.create(name='Papa')
        person = yamb.person
        yamb.name = 'Pa'
        yamb.save()
        yamb.refresh_from_db()
        self.assertEqual(yamb.person, person)


class MergePlayersCommandTests(TestCase):
    def setUp(self):
        self.yamb_milan = unlinked(YambPlayer, 'Milan')
        self.squash_milan = unlinked(SquashPlayer, 'milan ')
        self.sjoelen_milan = unlinked(SjoelenPlayer, 'MILAN')
        self.squash_guus = unlinked(SquashPlayer, 'Guus')
        self.yamb_milan_b = unlinked(YambPlayer, 'Milan B.')

    def _counts(self):
        return (Score.objects.count(), SquashMatch.objects.count(), SquashSet.objects.count(), SjoelenScore.objects.count())

    def test_dry_run_reports_and_changes_nothing(self):
        output = run()
        self.assertIn('DRY RUN', output)
        self.assertIn('Milan  (NEW)', output)
        self.assertIn('Yamb: "Milan"', output)
        self.assertIn('Squash: "milan "', output)
        self.assertIn('"Milan"  /  "Milan B."', output)  # look-alikes are flagged
        self.assertEqual(Player.objects.count(), 0)
        self.assertIsNone(YambPlayer.objects.get(pk=self.yamb_milan.pk).person)

    def test_apply_merges_by_name_ignoring_spaces_and_capitals(self):
        output = run('--apply')
        self.assertIn('created 3 shared player(s), linked 5', output)
        milan = Player.objects.get(name='Milan')
        for model, obj in [(YambPlayer, self.yamb_milan), (SquashPlayer, self.squash_milan), (SjoelenPlayer, self.sjoelen_milan)]:
            self.assertEqual(model.objects.get(pk=obj.pk).person, milan)
        self.assertEqual(sorted(Player.objects.values_list('name', flat=True)), ['Guus', 'Milan', 'Milan B.'])

    def test_games_and_scores_are_untouched(self):
        # Since part 2 the games point at shared players; the merge only touches the old records.
        zed, yan = Player.objects.create(name='Zed'), Player.objects.create(name='Yan')
        game = make_yamb_game({zed: 300, yan: 250})
        make_match(zed, yan, [(11, 7), (9, 11)])
        make_sjoelen_game({zed: (20, 30, 40)})
        counts = self._counts()

        run('--apply')

        self.assertEqual(self._counts(), counts)
        self.assertEqual(sorted(s.player.name for s in game.scores.all()), ['Yan', 'Zed'])

    def test_running_again_is_safe(self):
        run('--apply')
        output = run('--apply')
        self.assertIn('Nothing to do', output)
        self.assertEqual(Player.objects.count(), 3)

    def test_existing_shared_player_is_reused(self):
        person = Player.objects.create(name='Guus')
        run('--apply')
        self.assertEqual(SquashPlayer.objects.get(pk=self.squash_guus.pk).person, person)

    def test_report_shows_per_game_records_renamed_after_linking(self):
        run('--apply')
        SquashPlayer.objects.filter(pk=self.squash_guus.pk).update(name='Guusje')
        self.assertIn('Squash: "Guusje"  ->  shared player "Guus"', run())

    def test_failure_halfway_changes_nothing(self):
        plan = build_plan()
        Player.objects.create(name='Milan')  # makes the group "existing" without changing the plan
        with self.assertRaises(IntegrityError):
            apply_plan(plan)  # tries to create a second "Milan"
        self.assertEqual(Player.objects.count(), 1)
        self.assertIsNone(YambPlayer.objects.get(pk=self.yamb_milan_b.pk).person)


class PlayerAdminTests(TestCase):
    def test_admin_list_shows_which_games_someone_plays(self):
        get_user_model().objects.create_superuser('owner', password='owner-password-1')
        self.client.login(username='owner', password='owner-password-1')
        mama = Player.objects.create(name='Mama')
        make_yamb_game({mama: 300})
        make_sjoelen_game({mama: (20, 30, 40)})
        response = self.client.get(reverse('admin:accounts_player_changelist'))
        self.assertContains(response, 'Yamb, Sjoelen')


class MergeReportWarningsTests(TestCase):
    def test_two_records_in_the_same_game_are_flagged(self):
        unlinked(YambPlayer, 'Milan')
        unlinked(YambPlayer, 'milan')
        output = run()
        self.assertIn('more than once in the SAME game', output)
        self.assertIn('Yamb: "Milan", "milan"', output)

    def test_look_alikes_are_only_reported_while_something_is_left_to_merge(self):
        unlinked(YambPlayer, 'Milan')
        unlinked(YambPlayer, 'Milan B.')
        self.assertIn('look-alike', run())
        run('--apply')
        self.assertNotIn('look-alike', run())

    def test_failed_save_leaves_no_orphan_shared_player(self):
        YambPlayer.objects.create(name='Mama')
        with self.assertRaises(IntegrityError):
            YambPlayer.objects.create(name='Mama')  # second per-game "Mama" fails
        self.assertEqual(Player.objects.count(), 1)
