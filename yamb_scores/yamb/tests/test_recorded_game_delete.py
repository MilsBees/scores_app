"""yamb-005: deleting a scoresheet asks about the recorded score, and the scoresheet page says
whether the game is on the leaderboard."""
from django.test import TestCase
from django.urls import reverse

from accounts.services.player_games import games_of, remove_player
from yamb.models import Game, Score, YambGame, YambScoresheet

from .factories import COMPLETE_SHEET, COMPLETE_SHEET_FINAL_SCORE, make_game, make_yamb_game
from .test_recorded_game_link import EDITED_FINAL_SCORE, EDITED_SHEET, LinkedGameTestCase, recorded_scores


class DeletingAScoresheetTests(LinkedGameTestCase):
    """yamb-005: deleting asks about the recorded score; nothing goes without that choice."""

    def test_confirm_page_asks_about_the_leaderboard(self):
        yamb_game = self.linked_game([self.anna])
        sheet = yamb_game.yamb_scoresheets.get()
        response = self.client.get(reverse("scores:delete_yamb_scoresheet", args=[yamb_game.pk, sheet.pk]))
        self.assertContains(response, "Also remove Anna's score (656) from the leaderboard")
        self.assertContains(response, "Keep the score on the leaderboard")

    def test_delete_without_a_choice_deletes_nothing(self):
        yamb_game = self.linked_game([self.anna])
        response = self.delete(yamb_game.yamb_scoresheets.get())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Choose what happens to the score on the leaderboard.")
        self.assertEqual(YambScoresheet.objects.count(), 1)
        self.assertEqual(Score.objects.count(), 1)

    def test_remove_one_of_two_sheets_removes_only_that_score(self):
        yamb_game = self.linked_game([self.anna, self.bram])
        self.delete(yamb_game.yamb_scoresheets.get(player=self.anna), "remove")

        self.assertEqual(recorded_scores(Game.objects.get()), {("Bram", COMPLETE_SHEET_FINAL_SCORE)})
        self.assertEqual(YambGame.objects.get().recorded_game, Game.objects.get())

    def test_remove_the_last_sheet_removes_the_recorded_game(self):
        yamb_game = self.linked_game([self.anna])
        response = self.delete(yamb_game.yamb_scoresheets.get(), "remove")

        self.assertRedirects(response, reverse("scores:yamb_list"))
        self.assertEqual(YambGame.objects.count(), 0)
        self.assertEqual(Game.objects.count(), 0)

    def test_keep_leaves_the_recorded_score(self):
        yamb_game = self.linked_game([self.anna, self.bram])
        self.delete(yamb_game.yamb_scoresheets.get(player=self.anna), "keep")

        self.assertEqual(YambScoresheet.objects.count(), 1)
        self.assertEqual(
            recorded_scores(Game.objects.get()),
            {("Anna", COMPLETE_SHEET_FINAL_SCORE), ("Bram", COMPLETE_SHEET_FINAL_SCORE)},
        )

    def test_kept_score_survives_a_later_edit_of_another_sheet(self):
        yamb_game = self.linked_game([self.anna, self.bram])
        self.delete(yamb_game.yamb_scoresheets.get(player=self.anna), "keep")

        self.edit(yamb_game.yamb_scoresheets.get(player=self.bram), self.bram, EDITED_SHEET)

        self.assertEqual(
            recorded_scores(Game.objects.get()),
            {("Anna", COMPLETE_SHEET_FINAL_SCORE), ("Bram", EDITED_FINAL_SCORE)},
        )

    def test_keep_on_the_last_sheet_keeps_the_recorded_game(self):
        yamb_game = self.linked_game([self.anna])
        self.delete(yamb_game.yamb_scoresheets.get(), "keep")

        self.assertEqual(YambGame.objects.count(), 0)
        self.assertEqual(recorded_scores(Game.objects.get()), {("Anna", COMPLETE_SHEET_FINAL_SCORE)})

    def test_unrecorded_sheet_deletes_without_asking(self):
        yamb_game = make_yamb_game([self.anna, self.bram])
        response = self.delete(yamb_game.yamb_scoresheets.get(player=self.anna))

        self.assertRedirects(response, reverse("scores:yamb_detail", args=[yamb_game.pk]))
        self.assertEqual(YambScoresheet.objects.count(), 1)


class DeletePageShowsTheLeaderboardScoreTests(LinkedGameTestCase):
    def test_the_score_shown_is_the_one_on_the_leaderboard(self):
        yamb_game = self.linked_game([self.anna])
        Score.objects.update(score=500)  # e.g. a sheet edited to incomplete keeps the old score
        sheet = yamb_game.yamb_scoresheets.get()
        response = self.client.get(reverse("scores:delete_yamb_scoresheet", args=[yamb_game.pk, sheet.pk]))
        self.assertContains(response, "Also remove Anna's score (500) from the leaderboard")

    def test_no_question_when_the_player_has_no_leaderboard_score(self):
        yamb_game = self.linked_game([self.anna, self.bram])
        Score.objects.filter(player=self.anna).delete()
        sheet = yamb_game.yamb_scoresheets.get(player=self.anna)
        response = self.client.get(reverse("scores:delete_yamb_scoresheet", args=[yamb_game.pk, sheet.pk]))
        self.assertNotContains(response, "What should happen to the score there?")


class PlayerDeleteListsALinkedGameOnceTests(LinkedGameTestCase):
    def test_listed_once_and_both_removed(self):
        self.linked_game([self.anna])
        games = games_of(self.anna)
        self.assertEqual(len(games.solo), 1)

        remove_player(self.anna, remove_solo_games=True)

        self.assertEqual((Game.objects.count(), YambGame.objects.count()), (0, 0))


class DetailPageStatusTests(LinkedGameTestCase):
    """The scoresheet page says plainly whether the game is on the leaderboard."""

    def detail(self, yamb_game):
        return self.client.get(reverse("scores:yamb_detail", args=[yamb_game.pk]))

    def test_linked(self):
        self.assertContains(self.detail(self.linked_game([self.anna])), "This game is on the leaderboard.")

    def test_waiting_for_a_complete_sheet(self):
        yamb_game = make_yamb_game([self.anna], final_scores=[None])
        yamb_game.auto_record = True
        yamb_game.save()
        self.assertContains(self.detail(yamb_game), "goes on the leaderboard once every sheet is complete")

    def test_old_unlinked(self):
        self.assertContains(self.detail(make_yamb_game([self.anna])), "from before scoresheets were linked")


class DeletingTheUnfinishedSheetTests(LinkedGameTestCase):
    """The sheets that are left may all be complete: then the game belongs on the leaderboard."""

    def half_filled_game(self):
        half = {k: v for k, v in COMPLETE_SHEET.items() if not k.startswith("row_p_")}
        self.new_yamb((self.anna, COMPLETE_SHEET), (self.bram, half))
        return YambGame.objects.get()

    def test_game_is_recorded_once_only_complete_sheets_are_left(self):
        yamb_game = self.half_filled_game()
        self.delete(yamb_game.yamb_scoresheets.get(player=self.bram))
        yamb_game.refresh_from_db()
        self.assertIsNotNone(yamb_game.recorded_game)
        self.assertEqual(recorded_scores(yamb_game.recorded_game), {("Anna", COMPLETE_SHEET_FINAL_SCORE)})

    def test_old_unlinked_game_is_still_never_recorded_by_itself(self):
        yamb_game = self.half_filled_game()
        YambGame.objects.update(auto_record=False)
        self.delete(yamb_game.yamb_scoresheets.get(player=self.bram))
        self.assertEqual(Game.objects.count(), 0)
