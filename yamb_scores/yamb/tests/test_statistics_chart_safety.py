"""shared-010: a player name can't break out of the Yamb statistics chart script."""
from django.test import TestCase
from django.urls import reverse

from config.tests.chart_safety import EVIL_NAME, assert_chart_data_is_safe

from .factories import make_game, make_player, make_yamb_dataset


class YambStatisticsChartSafetyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        anna, _, _ = make_yamb_dataset()
        evil = make_player(EVIL_NAME)
        make_game({anna: 640, evil: 580})
        make_game({evil: 600}, days_ago=3)

    def test_evil_name_is_data_not_script(self):
        # Statistics are public: open the page as a visitor who isn't logged in.
        response = self.client.get(reverse("scores:yamb_statistics"))
        assert_chart_data_is_safe(
            self, response,
            expected_ids=["score-bins-data", "games-over-time-data", "player-box-data"],
            name_ids=["player-box-data"], known_name="Anna",
            shown_in_table=False,  # the Yamb page has no per-player table
        )
