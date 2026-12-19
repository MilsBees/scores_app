"""shared-014: Delete on an entry page takes the row out of the form, and the other rows are saved.

The browser then sends a gap in the row numbers (0 and 2, but no 1) while the total still counts
every row that was ever on the page.
"""
from django.test import TestCase
from django.urls import reverse

from accounts.models import Player
from accounts.tests.helpers import log_in
from sjoelen.models import SjoelenScore
from squash.models import SquashSet
from yamb.models import Score


def rows_0_and_2(prefix, first, last, **other_fields):
    data = {
        f"{prefix}-TOTAL_FORMS": "3", f"{prefix}-INITIAL_FORMS": "0",
        f"{prefix}-MIN_NUM_FORMS": "0", f"{prefix}-MAX_NUM_FORMS": "1000", **other_fields,
    }
    for number, row in ((0, first), (2, last)):
        data.update({f"{prefix}-{number}-{field}": value for field, value in row.items()})
    return data


class RemovedRowTests(TestCase):
    def setUp(self):
        log_in(self.client)
        self.anna, self.bram = Player.objects.create(name="Anna"), Player.objects.create(name="Bram")

    def test_yamb_new_game(self):
        response = self.client.post(reverse("scores:new_game"), rows_0_and_2(
            "scores", {"player": self.anna.pk, "score": "500"}, {"player": self.bram.pk, "score": "600"}))
        self.assertRedirects(response, reverse("scores:game_list"))
        self.assertEqual(set(Score.objects.values_list("player__name", "score")), {("Anna", 500), ("Bram", 600)})

    def test_sjoelen_new_game(self):
        response = self.client.post(reverse("sjoelen:new_game"), rows_0_and_2(
            "scores", {"player": self.anna.pk, "round_1": "50"}, {"player": self.bram.pk, "round_1": "60"}))
        self.assertRedirects(response, reverse("sjoelen:game_list"))
        self.assertEqual(
            set(SjoelenScore.objects.values_list("player__name", "round_1")), {("Anna", 50), ("Bram", 60)})

    def test_squash_new_session(self):
        players = {"player_a": self.anna.pk, "player_b": self.bram.pk}
        response = self.client.post(reverse("squash:new_session"), rows_0_and_2(
            "sets", {**players, "player_a_points": "11", "player_b_points": "5"},
            {**players, "player_a_points": "7", "player_b_points": "11"},
            date_played="2026-01-02", set_type="11"))
        self.assertRedirects(response, reverse("squash:match_list"))
        self.assert_two_sets_numbered_1_and_2()

    def test_squash_new_match(self):
        response = self.client.post(reverse("squash:new_match"), rows_0_and_2(
            "sets", {"player_1_points": "11", "player_2_points": "5"},
            {"player_1_points": "7", "player_2_points": "11"},
            player_1=self.anna.pk, player_2=self.bram.pk, date_played="2026-01-02", set_type="11"))
        self.assertRedirects(response, reverse("squash:match_list"))
        self.assert_two_sets_numbered_1_and_2()

    def assert_two_sets_numbered_1_and_2(self):
        self.assertEqual(
            list(SquashSet.objects.values_list("set_number", "player_1_points", "player_2_points")),
            [(1, 11, 5), (2, 7, 11)])

    def test_pages_remove_the_row_instead_of_hiding_it(self):
        # A hidden row's required boxes silently stop the browser from saving.
        for page in ["scores:new_game", "sjoelen:new_game", "squash:new_session", "squash:new_match"]:
            with self.subTest(page=page):
                response = self.client.get(reverse(page))
                self.assertContains(response, "e.target.closest('tr').remove();")
                self.assertNotContains(response, "row.style.display = 'none'")
