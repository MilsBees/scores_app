"""yamb-002: link_yamb_scoresheets sorts old scoresheets and only changes things with --apply."""
from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone

from yamb.models import Game, YambGame, YambScoresheet
from yamb.services import old_scoresheets as old

from .factories import COMPLETE_SHEET_FINAL_SCORE as FULL, make_game, make_player, make_yamb_game


def run(*args):
    out = StringIO()
    call_command('link_yamb_scoresheets', *args, stdout=out)
    return out.getvalue()


def recorded_game_at(scores, minutes_after_now):
    game = make_game(scores)
    Game.objects.filter(pk=game.pk).update(played_at=timezone.now() + timedelta(minutes=minutes_after_now))
    return Game.objects.get(pk=game.pk)


class SortingOldScoresheetsTests(TestCase):
    def setUp(self):
        self.anna, self.bram = make_player('Anna'), make_player('Bram')

    def kinds(self):
        return {f.yamb_game.pk: f.kind for f in old.find_unlinked()}

    def test_one_matching_recorded_game_is_certain(self):
        yamb_game = make_yamb_game([self.anna, self.bram], [FULL, 610])
        recorded_game_at({self.anna: FULL, self.bram: 610}, 2)
        self.assertEqual(self.kinds(), {yamb_game.pk: old.CERTAIN})

    def test_same_score_twice_is_not_certain(self):
        yamb_game = make_yamb_game([self.anna])
        recorded_game_at({self.anna: FULL}, 2)
        recorded_game_at({self.anna: FULL}, 9)
        self.assertEqual(self.kinds(), {yamb_game.pk: old.SEVERAL_EXACT})

    def test_old_score_after_an_edit_is_listed_next_to_the_match(self):
        yamb_game = make_yamb_game([self.anna])
        recorded_game_at({self.anna: FULL - 100}, 2)
        match = recorded_game_at({self.anna: FULL}, 9)
        finding = old.find_unlinked()[0]
        self.assertEqual((finding.kind, finding.exact), (old.CERTAIN, [match]))
        self.assertEqual(len(finding.others), 1)

    def test_only_a_different_score(self):
        yamb_game = make_yamb_game([self.anna])
        recorded_game_at({self.anna: FULL - 100}, 2)
        self.assertEqual(self.kinds(), {yamb_game.pk: old.DIFFERENT_SCORE})

    def test_other_players_or_another_week_dont_count(self):
        yamb_game = make_yamb_game([self.anna])
        recorded_game_at({self.bram: FULL}, 2)
        recorded_game_at({self.anna: FULL}, 60 * 24 * 7)
        recorded_game_at({self.anna: FULL, self.bram: FULL}, 60 * 24 * 7)
        self.assertEqual(self.kinds(), {yamb_game.pk: old.NOT_RECORDED})

    def test_sheet_for_one_player_of_a_bigger_recorded_game(self):
        """Anna's sheet was filled in here, Bram's score was typed in on New game (yamb-010)."""
        yamb_game = make_yamb_game([self.anna])
        match = recorded_game_at({self.anna: FULL, self.bram: 610}, 2)
        finding = old.find_unlinked()[0]
        self.assertEqual((finding.yamb_game, finding.kind, finding.partial), (yamb_game, old.PART_OF_GAME, [match]))

    def test_bigger_game_with_another_score_doesnt_count(self):
        yamb_game = make_yamb_game([self.anna])
        recorded_game_at({self.anna: FULL - 100, self.bram: 610}, 2)
        self.assertEqual(self.kinds(), {yamb_game.pk: old.NOT_RECORDED})

    def test_recorded_games_of_other_sheets_are_not_suggested(self):
        """A different score is no match when that game already fits another sheet exactly (yamb-010)."""
        lost, fits = make_yamb_game([self.anna]), make_yamb_game([self.anna], [500])
        recorded_game_at({self.anna: 500}, 2)
        self.assertEqual(self.kinds(), {lost.pk: old.NOT_RECORDED, fits.pk: old.CERTAIN})

    def test_one_recorded_game_fitting_two_sheets_is_not_certain(self):
        first, second = make_yamb_game([self.anna]), make_yamb_game([self.anna])
        recorded_game_at({self.anna: FULL}, 2)
        self.assertEqual(self.kinds(), {first.pk: old.SEVERAL_EXACT, second.pk: old.SEVERAL_EXACT})

    def test_incomplete_and_linked_games(self):
        incomplete = make_yamb_game([self.anna], [None])
        linked = make_yamb_game([self.bram])
        linked.recorded_game = recorded_game_at({self.bram: FULL}, 2)
        linked.save()
        self.assertEqual(self.kinds(), {incomplete.pk: old.INCOMPLETE})


class CommandTests(TestCase):
    def setUp(self):
        self.anna = make_player('Anna')

    def test_dry_run_changes_nothing(self):
        make_yamb_game([self.anna])
        recorded_game_at({self.anna: FULL}, 2)

        out = run()

        self.assertIn('Certain matches (linked with --apply): 1', out)
        self.assertIn('Would link scoresheet game', out)
        self.assertIn('Dry run: nothing changed.', out)
        self.assertIsNone(YambGame.objects.get().recorded_game)

    def test_apply_links_certain_matches_only(self):
        certain = make_yamb_game([self.anna])
        game = recorded_game_at({self.anna: FULL}, 2)
        never = make_yamb_game([make_player('Bram')])

        run('--apply')

        certain.refresh_from_db(), never.refresh_from_db()
        self.assertEqual(certain.recorded_game, game)
        self.assertTrue(certain.auto_record)
        self.assertIsNone(never.recorded_game)
        self.assertEqual(Game.objects.count(), 1)

    def test_link_record_and_delete_by_hand(self):
        edited = make_yamb_game([self.anna])
        old_score = recorded_game_at({self.anna: FULL - 100}, 2)
        duplicate = recorded_game_at({self.anna: FULL - 100}, 3)
        bram = make_player('Bram')
        never = make_yamb_game([bram])

        run('--apply', '--link', f'{edited.pk}:{old_score.pk}', '--record', str(never.pk),
            '--delete-game', str(duplicate.pk))

        edited.refresh_from_db(), never.refresh_from_db()
        self.assertEqual(edited.recorded_game, old_score)
        self.assertEqual(old_score.scores.get().score, FULL)  # the sheet's score wins
        self.assertEqual(never.recorded_game.scores.get().player, bram)
        self.assertFalse(Game.objects.filter(pk=duplicate.pk).exists())

    def test_recorded_by_hand_keeps_the_date_it_was_played(self):
        never = make_yamb_game([self.anna])
        played = timezone.now() - timedelta(days=200)
        YambGame.objects.filter(pk=never.pk).update(created_at=played)

        run('--apply', '--record', str(never.pk))

        self.assertEqual(Game.objects.get().played_at, played)

    def test_link_to_a_bigger_game_keeps_every_score(self):
        bram = make_player('Bram')
        yamb_game = make_yamb_game([self.anna])
        game = recorded_game_at({self.anna: FULL, bram: 610}, 2)

        out = run('--apply')
        yamb_game.refresh_from_db()
        self.assertIn("covers only some of the players", out)
        self.assertIsNone(yamb_game.recorded_game)  # only linked when the owner says so
        with self.assertRaises(CommandError):
            run('--apply', '--record', str(yamb_game.pk))  # it would count twice

        run('--apply', '--link', f'{yamb_game.pk}:{game.pk}')
        yamb_game.refresh_from_db()
        self.assertEqual(yamb_game.recorded_game, game)
        self.assertEqual(old.scores_of(game), {self.anna.pk: FULL, bram.pk: 610})

    def test_link_to_a_bigger_game_with_another_score_is_refused(self):
        yamb_game = make_yamb_game([self.anna])
        game = recorded_game_at({self.anna: FULL - 100, make_player('Bram'): 610}, 2)
        with self.assertRaises(CommandError):
            run('--apply', '--link', f'{yamb_game.pk}:{game.pk}')

    def test_choices_are_shown_but_not_made_without_apply(self):
        never = make_yamb_game([self.anna])
        out = run('--record', str(never.pk))
        self.assertIn('Would record scoresheet game', out)
        self.assertEqual(Game.objects.count(), 0)

    def test_refuses_unsafe_choices_and_changes_nothing(self):
        yamb_game = make_yamb_game([self.anna])
        other_players = recorded_game_at({make_player('Bram'): FULL}, 2)
        linked = make_yamb_game([self.anna])
        linked.recorded_game = recorded_game_at({self.anna: FULL}, 60 * 24 * 30)
        linked.save()
        incomplete = make_yamb_game([self.anna], [None])

        cases = [
            ['--link', f'{yamb_game.pk}:{other_players.pk}'],  # different players
            ['--link', 'nonsense'],
            ['--record', str(linked.pk)],                         # already linked
            ['--record', str(incomplete.pk)],                     # not complete
            ['--delete-game', str(linked.recorded_game_id)],      # belongs to a scoresheet
            ['--delete-game', '99999'],
            ['--record', str(yamb_game.pk)],  # a recorded game matches it (added below)
        ]
        recorded_game_at({self.anna: FULL}, 1)
        for args in cases:
            with self.subTest(args=args), self.assertRaises(CommandError):
                run('--apply', *args)
        self.assertEqual(Game.objects.count(), 3)
        self.assertEqual(YambScoresheet.objects.count(), 3)
