"""yamb-002/004/005: a scoresheet game and its recorded game stay in step.

Saving a sheet records the game (no second Save), editing updates it (no duplicate),
and deleting asks whether the recorded score goes too.
"""
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from accounts.tests.helpers import log_in
from yamb.models import Game, Score, YambGame, YambScoresheet

from .factories import COMPLETE_SHEET, COMPLETE_SHEET_FINAL_SCORE, make_game, make_player, make_yamb_game
from .test_post_flows import management_form

# COMPLETE_SHEET with P down scratched: 100 points less.
EDITED_SHEET = {**COMPLETE_SHEET, "row_p_down": 0}
EDITED_FINAL_SCORE = COMPLETE_SHEET_FINAL_SCORE - 100


def message_texts(response):
    return [str(m) for m in get_messages(response.wsgi_request)]


def recorded_scores(game):
    return {(s.player.name, s.score) for s in game.scores.select_related("player")}


class LinkedGameTestCase(TestCase):
    def setUp(self):
        log_in(self.client)
        self.anna = make_player("Anna")
        self.bram = make_player("Bram")

    def new_yamb(self, *sheets):
        data = management_form("yamb_scoresheets", len(sheets))
        for index, (player, values) in enumerate(sheets):
            data[f"yamb_scoresheets-{index}-player"] = player.pk
            data.update({f"yamb_scoresheets-{index}-{k}": v for k, v in values.items()})
        return self.client.post(reverse("scores:new_yamb"), data)

    def edit(self, sheet, player, values):
        url = reverse("scores:edit_yamb_scoresheet", args=[sheet.game_id, sheet.pk])
        return self.client.post(url, {"player": player.pk, **values})

    def delete(self, sheet, choice=None):
        url = reverse("scores:delete_yamb_scoresheet", args=[sheet.game_id, sheet.pk])
        return self.client.post(url, {"recorded_score": choice} if choice else {})

    def linked_game(self, players, final_scores=None):
        """A scoresheet game made the new way: recorded and linked."""
        yamb_game = make_yamb_game(players, final_scores)
        scores = {p: s.final_score for p, s in zip(players, yamb_game.yamb_scoresheets.order_by("pk"))}
        yamb_game.recorded_game = make_game(scores)
        yamb_game.auto_record = True
        yamb_game.save()
        return yamb_game


class SavingANewScoresheetTests(LinkedGameTestCase):
    """yamb-002: one Save is enough."""

    def test_complete_sheets_are_recorded_straight_away(self):
        response = self.new_yamb((self.anna, COMPLETE_SHEET), (self.bram, EDITED_SHEET))

        yamb_game = YambGame.objects.get()
        self.assertRedirects(response, reverse("scores:yamb_detail", args=[yamb_game.pk]))
        self.assertEqual(Game.objects.count(), 1)
        self.assertEqual(yamb_game.recorded_game, Game.objects.get())
        self.assertEqual(
            recorded_scores(yamb_game.recorded_game),
            {("Anna", COMPLETE_SHEET_FINAL_SCORE), ("Bram", EDITED_FINAL_SCORE)},
        )
        self.assertIn("Saved. The game is on the leaderboard.", message_texts(response))

    def test_half_filled_game_is_not_recorded_yet(self):
        half = {k: v for k, v in COMPLETE_SHEET.items() if not k.startswith("row_p_")}
        response = self.new_yamb((self.anna, COMPLETE_SHEET), (self.bram, half))

        yamb_game = YambGame.objects.get()
        self.assertIsNone(yamb_game.recorded_game)
        self.assertEqual(Game.objects.count(), 0)
        self.assertIn(
            "Saved. The game goes on the leaderboard once every sheet is complete.", message_texts(response)
        )

    def test_finishing_the_last_sheet_records_the_game(self):
        half = {k: v for k, v in COMPLETE_SHEET.items() if not k.startswith("row_p_")}
        self.new_yamb((self.anna, half))
        sheet = YambScoresheet.objects.get()

        response = self.edit(sheet, self.anna, COMPLETE_SHEET)

        yamb_game = YambGame.objects.get()
        self.assertEqual(recorded_scores(yamb_game.recorded_game), {("Anna", COMPLETE_SHEET_FINAL_SCORE)})
        self.assertIn("Saved. The game is now on the leaderboard.", message_texts(response))

    def test_new_game_page_no_longer_prefills_from_a_scoresheet(self):
        yamb_game = make_yamb_game([self.anna])
        response = self.client.get(reverse("scores:new_game") + f"?yamb_game_id={yamb_game.pk}")
        self.assertNotContains(response, str(COMPLETE_SHEET_FINAL_SCORE))

    def test_paper_games_are_still_entered_on_new_game(self):
        data = {**management_form("scores", 1), "scores-0-player": self.anna.pk, "scores-0-score": "612"}
        self.client.post(reverse("scores:new_game"), data)
        self.assertEqual(recorded_scores(Game.objects.get()), {("Anna", 612)})


class EditingAScoresheetTests(LinkedGameTestCase):
    """yamb-004: editing never records the game a second time."""

    def test_edit_updates_the_recorded_score_instead_of_adding_a_game(self):
        yamb_game = self.linked_game([self.anna, self.bram])
        sheet = yamb_game.yamb_scoresheets.get(player=self.anna)

        response = self.edit(sheet, self.anna, EDITED_SHEET)

        self.assertRedirects(response, reverse("scores:yamb_detail", args=[yamb_game.pk]))
        self.assertEqual(Game.objects.count(), 1)
        self.assertEqual(
            recorded_scores(Game.objects.get()),
            {("Anna", EDITED_FINAL_SCORE), ("Bram", COMPLETE_SHEET_FINAL_SCORE)},
        )
        self.assertIn("Saved. The leaderboard has been updated.", message_texts(response))

    def test_edit_without_score_change_says_just_saved(self):
        yamb_game = self.linked_game([self.anna])
        response = self.edit(yamb_game.yamb_scoresheets.get(), self.anna, COMPLETE_SHEET)
        self.assertEqual(message_texts(response), ["Saved."])
        self.assertEqual(Game.objects.count(), 1)

    def test_changing_the_player_on_a_sheet_moves_the_recorded_score(self):
        cleo = make_player("Cleo")
        yamb_game = self.linked_game([self.anna, self.bram])

        self.edit(yamb_game.yamb_scoresheets.get(player=self.bram), cleo, COMPLETE_SHEET)

        self.assertEqual(
            recorded_scores(Game.objects.get()),
            {("Anna", COMPLETE_SHEET_FINAL_SCORE), ("Cleo", COMPLETE_SHEET_FINAL_SCORE)},
        )

    def test_old_unlinked_sheet_is_never_recorded_again_on_edit(self):
        """Sheets from before the link may already be on the leaderboard: don't guess."""
        yamb_game = make_yamb_game([self.anna])
        make_game({self.anna: COMPLETE_SHEET_FINAL_SCORE})  # recorded the old way, not linked

        response = self.edit(yamb_game.yamb_scoresheets.get(), self.anna, EDITED_SHEET)

        self.assertEqual(Game.objects.count(), 1)
        self.assertIn("Saved. This scoresheet is from before scoresheets were linked to the leaderboard, "
                      "so the leaderboard wasn't changed. Ask Milan to check it.", message_texts(response))

    def test_player_change_while_a_sheet_is_unfinished_still_moves_the_score(self):
        cleo = make_player("Cleo")
        yamb_game = self.linked_game([self.anna, self.bram])
        sheet = yamb_game.yamb_scoresheets.get(player=self.bram)
        half = {k: v for k, v in COMPLETE_SHEET.items() if not k.startswith("row_p_")}

        self.edit(sheet, cleo, half)
        self.edit(YambScoresheet.objects.get(pk=sheet.pk), cleo, COMPLETE_SHEET)

        self.assertEqual(
            recorded_scores(Game.objects.get()),
            {("Anna", COMPLETE_SHEET_FINAL_SCORE), ("Cleo", COMPLETE_SHEET_FINAL_SCORE)},
        )

    def test_picking_a_player_who_already_has_a_sheet_is_refused(self):
        """yamb-008: a clear message instead of an error page; nothing changes."""
        yamb_game = self.linked_game([self.anna, self.bram])
        sheet = yamb_game.yamb_scoresheets.get(player=self.bram)

        response = self.edit(sheet, self.anna, EDITED_SHEET)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Anna already has a sheet in this game.")
        sheet.refresh_from_db()
        self.assertEqual((sheet.player, sheet.final_score), (self.bram, COMPLETE_SHEET_FINAL_SCORE))
        self.assertEqual(
            recorded_scores(Game.objects.get()),
            {("Anna", COMPLETE_SHEET_FINAL_SCORE), ("Bram", COMPLETE_SHEET_FINAL_SCORE)},
        )

    def test_making_a_recorded_sheet_incomplete_leaves_the_leaderboard_alone(self):
        yamb_game = self.linked_game([self.anna])
        half = {k: v for k, v in COMPLETE_SHEET.items() if not k.startswith("row_p_")}

        response = self.edit(yamb_game.yamb_scoresheets.get(), self.anna, half)

        self.assertEqual(recorded_scores(Game.objects.get()), {("Anna", COMPLETE_SHEET_FINAL_SCORE)})
        self.assertIn("Saved. The leaderboard wasn't changed, because a sheet in this game isn't complete.",
                      message_texts(response))
