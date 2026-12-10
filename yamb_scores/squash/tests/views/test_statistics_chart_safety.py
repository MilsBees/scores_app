"""shared-010: a player name can't break out of the Squash statistics chart script."""
from datetime import date

from django.test import TestCase
from django.urls import reverse

from config.tests.chart_safety import EVIL_NAME, assert_chart_data_is_safe
from squash.tests.factories import make_match, make_player, make_squash_dataset


class SquashStatisticsChartSafetyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        milan, guus, _ = make_squash_dataset()
        evil = make_player(EVIL_NAME)
        make_match(evil, milan, [(11, 8), (7, 11)], set_type="11", date_played=date(2026, 3, 1))
        make_match(guus, evil, [(21, 19)], set_type="21", date_played=date(2026, 3, 2))

    def statistics(self, query=""):
        # Statistics are public: open the page as a visitor who isn't logged in.
        return self.client.get(reverse("squash:statistics") + query)

    def test_overall_view(self):
        assert_chart_data_is_safe(
            self, self.statistics(),
            expected_ids=["player-performance-data", "matches-by-date-data",
                          "player-box-data-11", "player-box-data-21"],
            name_ids=["player-performance-data", "player-box-data-11", "player-box-data-21"],
            known_name="Milan",
        )

    def test_overall_view_with_incomplete_sets(self):
        assert_chart_data_is_safe(
            self, self.statistics("?include_incomplete=1"),
            expected_ids=["player-performance-data", "matches-by-date-data",
                          "player-box-data-11", "player-box-data-21"],
            name_ids=["player-performance-data", "player-box-data-11", "player-box-data-21"],
            known_name="Milan",
        )

    def test_filtered_by_set_type(self):
        for set_type in ["11", "21"]:
            with self.subTest(set_type=set_type):
                assert_chart_data_is_safe(
                    self, self.statistics(f"?set_type={set_type}"),
                    expected_ids=["player-performance-data", "matches-by-date-data", "player-box-data"],
                    name_ids=["player-performance-data", "player-box-data"], known_name="Milan",
                    # The 21-point view has no table row that names this player.
                    shown_in_table=set_type == "11",
                )
