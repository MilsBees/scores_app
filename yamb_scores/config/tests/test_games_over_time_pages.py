"""shared-021: each statistics page counts games (not players) in its "over time" chart."""
import json
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from sjoelen.tests import factories as sjoelen
from squash.tests import factories as squash
from yamb.tests import factories as yamb


class GamesOverTimeOnTheStatisticsPagesTests(TestCase):
    def chart(self, url):
        response = self.client.get(url)
        self.assertContains(response, 'id="games-over-time-data"')
        self.assertContains(response, 'id="games-over-time-chart"')
        return json.loads(response.context["games_over_time"])

    def test_yamb_counts_games(self):
        anna, bram = yamb.make_player("Anna"), yamb.make_player("Bram")
        yamb.make_game({anna: 500, bram: 600})
        yamb.make_game({anna: 550}, days_ago=400)  # longer ago than the past year
        chart = self.chart(reverse("scores:yamb_statistics"))
        self.assertEqual((chart["period"], chart["total"]), ("1y", 1))

    def test_sjoelen_counts_games_and_follows_the_tick_box(self):
        anna, bram = sjoelen.make_player("Anna"), sjoelen.make_player("Bram")
        sjoelen.make_game({anna: (40, 40, 40), bram: (30, 30, 30)})
        sjoelen.make_game({anna: (40, None, 40)}, days_ago=2)  # only incomplete scores
        self.assertEqual(self.chart(reverse("sjoelen:statistics"))["total"], 2)
        self.assertEqual(self.chart(reverse("sjoelen:statistics") + "?include_incomplete=0")["total"], 1)

    def test_squash_counts_matches_of_the_chosen_set_type(self):
        milan, guus = squash.make_player("Milan"), squash.make_player("Guus")
        today = timezone.localdate()
        squash.make_match(milan, guus, [(11, 5)], date_played=today)
        squash.make_match(milan, guus, [(21, 5)], set_type="21", date_played=today - timedelta(days=1))
        self.assertEqual(self.chart(reverse("squash:statistics"))["total"], 2)
        self.assertEqual(self.chart(reverse("squash:statistics") + "?set_type=21")["total"], 1)

    def test_no_year_written_in_the_pages(self):
        for name in ["scores:yamb_statistics", "sjoelen:statistics", "squash:statistics"]:
            with self.subTest(page=name):
                self.assertNotContains(self.client.get(reverse(name)), "Date (2026)")
