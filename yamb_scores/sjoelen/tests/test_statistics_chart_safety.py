"""shared-010: a player name can't break out of the Sjoelen statistics chart script."""
from django.test import TestCase
from django.urls import reverse

from config.tests.chart_safety import EVIL_NAME, assert_chart_data_is_safe

from .factories import make_game, make_player, make_sjoelen_dataset


class SjoelenStatisticsChartSafetyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        anna, _, _ = make_sjoelen_dataset()
        evil = make_player(EVIL_NAME)
        make_game({anna: (40, 41, 42), evil: (35, 36, 37)})
        make_game({evil: (30, 31, 32)}, days_ago=3)

    def test_evil_name_is_data_not_script(self):
        # Statistics are public: open the page as a visitor who isn't logged in.
        response = self.client.get(reverse("sjoelen:statistics"))
        assert_chart_data_is_safe(
            self, response,
            expected_ids=["score-bins-data", "games-over-time-data", "player-box-data"],
            name_ids=["player-box-data"], known_name="Anna",
        )
