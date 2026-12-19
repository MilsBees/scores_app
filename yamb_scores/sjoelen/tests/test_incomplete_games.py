"""sjoelen-002: a blank round counts as 0 on every page, and the score is labelled Incomplete."""
import json

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.tests.helpers import log_in
from sjoelen.models import SjoelenScore

from .factories import make_game, make_player
from .test_post_flows import game_data

LABEL = "<em>Incomplete</em>"


class IsIncompleteTests(TestCase):
    def test_any_blank_round_makes_a_score_incomplete(self):
        for rounds in [(None, 1, 1), (1, None, 1), (1, 1, None), (None, None, None)]:
            with self.subTest(rounds=rounds):
                r1, r2, r3 = rounds
                self.assertTrue(SjoelenScore(round_1=r1, round_2=r2, round_3=r3).is_incomplete)

    def test_a_round_of_zero_is_a_played_round(self):
        self.assertFalse(SjoelenScore(round_1=0, round_2=0, round_3=0).is_incomplete)


class IncompleteGamePagesTests(TestCase):
    """Anna has five games of 120 and one of 90 / blank / 90; Bram's games are all complete."""

    @classmethod
    def setUpTestData(cls):
        cls.anna, cls.bram = make_player("Anna"), make_player("Bram")
        for day in range(1, 6):
            make_game({cls.anna: (40, 40, 40)}, days_ago=day)
        make_game({cls.anna: (90, None, 90), cls.bram: (10, 0, 20)})

    def statistics(self, query=""):
        return self.client.get(reverse("sjoelen:statistics") + query)

    def test_every_page_agrees_on_best_and_average(self):
        leaderboard = self.client.get(reverse("sjoelen:leaderboard") + "?include_incomplete=1")
        on_board = next(p for p in leaderboard.context["players"] if p.name == "Anna")
        player_page = self.client.get(reverse("sjoelen:player_stats") + f"?player={self.anna.pk}").context["stats"]
        stats = next(p for p in self.statistics().context["player_stats"] if p["player"] == self.anna)

        self.assertEqual([on_board.best_score, player_page["best_score"], stats["max"]], [180] * 3)
        self.assertEqual([on_board.avg_score, player_page["avg_score"], stats["avg_score"]], [130] * 3)

    def test_game_list_labels_only_the_player_with_the_blank_round(self):
        response = self.client.get(reverse("sjoelen:game_list"))
        self.assertContains(response, LABEL, count=1)

    def test_game_list_shows_zero_as_zero_and_blank_as_dash(self):
        response = self.client.get(reverse("sjoelen:game_list"))
        self.assertContains(response, "<td>0</td>", count=1, html=True)
        self.assertContains(response, "<td>-</td>", count=1, html=True)

    def test_leaderboard_labels_top_and_low_scores(self):
        # Seven scores in total, so the incomplete one is in both lists of ten.
        response = self.client.get(reverse("sjoelen:leaderboard") + "?include_incomplete=1")
        self.assertContains(response, LABEL, count=2)

    def test_leaderboard_leaves_incomplete_games_out_by_default(self):
        response = self.client.get(reverse("sjoelen:leaderboard") + "?show_all=true")

        self.assertFalse(response.context["include_incomplete"])
        anna = next(p for p in response.context["players"] if p.name == "Anna")
        self.assertEqual((anna.games_played, anna.best_score, anna.avg_score, anna.median_score), (5, 120, 120, 120))
        self.assertNotContains(response, LABEL)
        self.assertEqual(len(response.context["top_scores"]), 6)

    def test_leaderboard_needs_five_complete_games(self):
        # Anna has 5 complete games and 1 incomplete; one complete game less and she drops off.
        SjoelenScore.objects.filter(player=self.anna, round_2=40).first().delete()
        names = lambda query: [p.name for p in self.client.get(reverse("sjoelen:leaderboard") + query).context["players"]]
        self.assertEqual(names(""), [])
        self.assertEqual(names("?include_incomplete=1"), ["Anna"])

    def test_leaderboard_links_keep_the_tick_box_choice(self):
        context = self.client.get(reverse("sjoelen:leaderboard") + "?include_incomplete=1&show_all=true").context
        for link in [*context["sort_links"].values(), context["toggle_link"]]:
            with self.subTest(link=link):
                self.assertIn("include_incomplete=1", link)
        self.assertIn("show_all=true", context["incomplete_toggle_link"])
        self.assertNotIn("include_incomplete=1", context["incomplete_toggle_link"])

    def test_player_page_labels_every_mention(self):
        # Last played, recent games and top 5; five games of 120 fill the bottom 5.
        response = self.client.get(reverse("sjoelen:player_stats") + f"?player={self.anna.pk}")
        self.assertContains(response, LABEL, count=3)

    def test_statistics_count_incomplete_games_by_default(self):
        context = self.statistics().context
        self.assertTrue(context["include_incomplete"])
        self.assertEqual((context["total_games"], context["incomplete_games"]), (7, 1))
        self.assertEqual(context["high_score"], 180)

    def test_statistics_can_leave_incomplete_games_out(self):
        context = self.statistics("?include_incomplete=0").context

        self.assertFalse(context["include_incomplete"])
        self.assertEqual((context["total_games"], context["incomplete_games"]), (6, 0))
        self.assertEqual((context["high_score"], context["low_score"]), (120, 30))
        anna = next(p for p in context["player_stats"] if p["player"] == self.anna)
        self.assertEqual((anna["avg_score"], anna["max"], anna["count"]), (120, 120, 5))
        self.assertEqual(json.loads(context["player_box_data"])["Anna"], [120] * 5)
        self.assertEqual(sum(json.loads(context["score_bins"]).values()), 6)
        self.assertEqual(context["extremes"]["any_round"]["highest"]["value"], 40)
        self.assertEqual(context["extremes"]["round_1"]["highest"]["value"], 40)

    def test_statistics_leave_out_a_player_with_only_incomplete_games(self):
        make_game({make_player("Cleo"): (5, None, None)})
        context = self.statistics("?include_incomplete=0").context
        self.assertNotIn("Cleo", [p["player"].name for p in context["player_stats"]])
        self.assertEqual(context["unique_players_count"], 2)


class RoundExtremesTests(TestCase):
    """A blank round counts as 0, so it is the lowest round while incomplete games are included."""

    @classmethod
    def setUpTestData(cls):
        make_game({make_player("Anna"): (40, None, 45), make_player("Bram"): (30, 35, 50)})

    def extremes(self, query=""):
        return self.client.get(reverse("sjoelen:statistics") + query).context["extremes"]

    def test_blank_round_is_the_lowest_and_labelled(self):
        extremes = self.extremes()
        for key in ("round_2", "any_round"):
            with self.subTest(key=key):
                lowest = extremes[key]["lowest"]
                self.assertEqual((lowest["value"], lowest["display"], lowest["incomplete"]), (0, "Anna (0)", True))
        self.assertEqual(extremes["round_2"]["highest"]["value"], 35)
        self.assertFalse(extremes["round_1"]["lowest"]["incomplete"])

    def test_page_shows_the_label_in_the_table(self):
        response = self.client.get(reverse("sjoelen:statistics"))
        self.assertContains(response, LABEL, count=2)

    def test_left_out_when_unticked(self):
        extremes = self.extremes("?include_incomplete=0")
        self.assertEqual(extremes["round_2"]["lowest"]["display"], "Bram (35)")
        self.assertEqual(extremes["any_round"]["lowest"]["value"], 30)


class OnlyIncompleteGamesTests(TestCase):
    def test_statistics_page_works_when_nothing_is_left(self):
        make_game({make_player("Anna"): (5, None, None)})
        response = self.client.get(reverse("sjoelen:statistics") + "?include_incomplete=0")
        self.assertContains(response, "— / —")


class EnterZeroOrBlankTests(TestCase):
    def setUp(self):
        log_in(self.client)
        self.anna = make_player("Anna")

    def test_blank_stays_blank_and_zero_stays_zero(self):
        self.client.post(reverse("sjoelen:new_game"), game_data([(self.anna.pk, "40", "0", "")]))
        score = SjoelenScore.objects.get()
        self.assertEqual((score.round_1, score.round_2, score.round_3), (40, 0, None))
        self.assertTrue(score.is_incomplete)

    def test_empty_boxes_do_not_look_like_zero(self):
        self.assertNotContains(self.client.get(reverse("sjoelen:new_game")), 'placeholder="0"')

    def test_zeros_without_a_player_are_refused(self):
        response = self.client.post(
            reverse("sjoelen:new_game"), game_data([(self.anna.pk, "1", "2", "3"), ("", "0", "0", "0")])
        )
        self.assertContains(response, "Player is required")
        self.assertEqual(SjoelenScore.objects.count(), 0)

    def test_player_without_any_round_is_refused(self):
        response = self.client.post(
            reverse("sjoelen:new_game"),
            game_data([(self.anna.pk, "1", "2", "3"), (make_player("Bram").pk, "", "", "")]),
        )
        self.assertContains(response, "Fill in at least one round for Bram", count=1)
        self.assertEqual(SjoelenScore.objects.count(), 0)

    def test_removed_row_without_rounds_does_not_block_saving(self):
        data = game_data([(self.anna.pk, "1", "2", "3"), (make_player("Bram").pk, "", "", "")])
        self.client.post(reverse("sjoelen:new_game"), {**data, "scores-1-DELETE": "on"})
        self.assertEqual(SjoelenScore.objects.get().player, self.anna)

    def test_unreadable_round_only_gets_its_own_message(self):
        response = self.client.post(reverse("sjoelen:new_game"), game_data([(self.anna.pk, "abc", "", "")]))
        self.assertContains(response, "Enter a whole number")
        self.assertNotContains(response, "Fill in at least one round")


class AdminFilterTests(TestCase):
    def test_filter_on_incomplete(self):
        self.client.force_login(get_user_model().objects.create_superuser("boss", password="test-only"))
        anna = make_player("Anna")
        make_game({anna: (1, 2, None)})
        make_game({anna: (1, 2, 0)})
        url = reverse("admin:sjoelen_sjoelenscore_changelist")

        for choice, expected in [("yes", {None}), ("no", {0})]:
            with self.subTest(choice=choice):
                found = self.client.get(url, {"incomplete": choice}).context["cl"].queryset
                self.assertEqual({s.round_3 for s in found}, expected)
