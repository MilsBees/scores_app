"""Owner review of yamb-002: one way into a new game, and a clear reason when a save is refused."""
from django.test import TestCase
from django.urls import reverse

from accounts.models import Player
from accounts.tests.helpers import log_in
from yamb.models import Game, YambGame

from .factories import COMPLETE_SHEET, make_player, make_yamb_game
from .test_post_flows import management_form


class StartingANewGameTests(TestCase):
    def setUp(self):
        log_in(self.client)

    def test_new_game_offers_final_scores_or_a_scoresheet(self):
        response = self.client.get(reverse("scores:choose_new_game"))
        self.assertContains(response, f'href="{reverse("scores:new_game")}"')
        self.assertContains(response, f'href="{reverse("scores:new_yamb")}"')

    def test_menus_have_one_new_game_button_that_goes_to_the_choice(self):
        for page in ["index", "game_list", "yamb_list"]:
            with self.subTest(page=page):
                response = self.client.get(reverse(f"scores:{page}"))
                self.assertContains(response, f'href="{reverse("scores:choose_new_game")}"')
                self.assertNotContains(response, f'href="{reverse("scores:new_game")}"')
                self.assertNotContains(response, f'href="{reverse("scores:new_yamb")}"')


class WrongCellTests(TestCase):
    def setUp(self):
        log_in(self.client)
        self.anna = make_player("Anna")

    def edit(self, **changes):
        sheet = make_yamb_game([self.anna]).yamb_scoresheets.get()
        url = reverse("scores:edit_yamb_scoresheet", args=[sheet.game_id, sheet.pk])
        return sheet, self.client.post(url, {"player": self.anna.pk, **COMPLETE_SHEET, **changes})

    def test_edit_page_says_which_cell_is_wrong_and_why(self):
        sheet, response = self.edit(row_s_up=90)
        self.assertContains(response, "Not saved")
        self.assertContains(response, "Row S, ↑ column")
        self.assertContains(response, "Row S values must be either 0 or 80 (you entered 90)")
        sheet.refresh_from_db()
        self.assertEqual(sheet.row_s_up, 80)

    def test_edit_page_explains_text_in_a_cell(self):
        _, response = self.edit(row_1_down="abc")
        self.assertContains(response, "Row 1, ↓ column")
        self.assertContains(response, "Please enter a valid whole number")

    def test_new_scoresheet_names_the_player_and_the_cell(self):
        data = management_form("yamb_scoresheets", 1)
        data["yamb_scoresheets-0-player"] = self.anna.pk
        data.update({f"yamb_scoresheets-0-{k}": v for k, v in {**COMPLETE_SHEET, "row_s_up": 90}.items()})
        response = self.client.post(reverse("scores:new_yamb"), data)
        self.assertContains(response, "Not saved: Anna")
        self.assertContains(response, "Row S, ↑ column")


class SamePlayerTwiceTests(TestCase):
    def setUp(self):
        log_in(self.client)
        self.anna = make_player("Anna")

    def sheets(self, *players):
        data = management_form("yamb_scoresheets", len(players))
        for index, player in enumerate(players):
            data.update({f"yamb_scoresheets-{index}-{k}": v for k, v in {**player, **COMPLETE_SHEET}.items()})
        return self.client.post(reverse("scores:new_yamb"), data)

    def test_two_sheets_for_one_player_are_refused_by_name(self):
        response = self.sheets({"player": self.anna.pk}, {"player": self.anna.pk})
        self.assertContains(response, "Anna is in this game twice")
        self.assertNotContains(response, "duplicate")
        self.assertFalse(YambGame.objects.exists())

    def test_typing_the_name_of_a_player_already_in_the_game_is_refused_too(self):
        response = self.sheets({"player": self.anna.pk}, {"player": "new", "player_new": "anna"})
        self.assertContains(response, "Anna is in this game twice")
        self.assertEqual(Player.objects.count(), 1)

    def test_a_removed_sheet_does_not_count(self):
        self.sheets({"player": self.anna.pk}, {"player": self.anna.pk, "DELETE": "on"})
        self.assertEqual(YambGame.objects.get().yamb_scoresheets.count(), 1)

    def test_final_scores_refuse_the_same_player_twice(self):
        response = self.client.post(reverse("scores:new_game"), {
            **management_form("scores", 2),
            "scores-0-player": self.anna.pk, "scores-0-score": "612",
            "scores-1-player": self.anna.pk, "scores-1-score": "500",
        })
        self.assertContains(response, "Anna is in this game twice")
        self.assertFalse(Game.objects.exists())
