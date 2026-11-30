"""An incomplete set has no winner, on every page (squash-003).

Scenario: Milan vs Guus, 11-point match: 11-9 (Milan), 11-10 (incomplete: no 2-point lead),
9-11 (Guus). Counting by points alone would make it Milan 2-1. Without the
incomplete set it's 1-1, a drawn match. Points still count: Milan 31, Guus 30.
"""
import json

from django.test import TestCase
from django.urls import reverse

from squash.services import get_leaderboard_stats
from squash.tests.factories import make_match, make_player


class IncompleteSetsHaveNoWinnerTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.milan = make_player("Milan")
        cls.guus = make_player("Guus")
        cls.match = make_match(cls.milan, cls.guus, [(11, 9), (11, 10), (9, 11)], set_type="11")

    def test_set_winner_is_none_for_incomplete_set(self):
        first, second, third = self.match.sets.all()
        self.assertEqual(first.winner, self.milan)
        self.assertTrue(second.is_incomplete)
        self.assertIsNone(second.winner)
        self.assertIsNone(second.winner_side)
        self.assertEqual(third.winner, self.guus)

    def test_match_list_shows_incomplete_instead_of_winner(self):
        response = self.client.get(reverse("squash:match_list"))
        self.assertContains(response, "<em>Incomplete</em>", count=1, html=False)

    def test_leaderboard_ignores_incomplete_set_for_set_and_match_results(self):
        relative, _ = get_leaderboard_stats()
        milan = next(s for s in relative if s["player"] == self.milan)
        self.assertEqual((milan["total_sets_won"], milan["total_sets_lost"]), (1, 1))
        self.assertEqual((milan["matches_won"], milan["matches_drawn"]), (0, 1))
        self.assertEqual(milan["set_win_pct"], 50.0)
        self.assertEqual((milan["points_for"], milan["points_against"]), (31, 30))

    def test_h2h_ignores_incomplete_set(self):
        response = self.client.get(reverse("squash:h2h") + f"?player={self.milan.pk}")
        row = response.context["h2h_data"][0]
        self.assertEqual((row["sets_won"], row["sets_lost"]), (1, 1))
        self.assertEqual((row["matches_won"], row["matches_lost"], row["matches_drawn"]), (0, 0, 1))
        self.assertEqual((row["points_for"], row["points_against"]), (31, 30))

    def test_statistics_performance_ignores_incomplete_set(self):
        response = self.client.get(reverse("squash:statistics"))
        milan = json.loads(response.context["player_performance_data"])["Milan"]
        self.assertEqual(milan["match_win_pct"], 0)
        self.assertEqual(milan["set_win_pct"], 50.0)
