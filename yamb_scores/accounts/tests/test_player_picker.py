"""The player dropdown in every new-game form (shared-004b part 3, owner's choices of 2026-12-09).

- First the logged-in person (if their login is linked), then people who played *this* game in
  the last 6 months, A to Z. Everyone else sits in an "Other players" group at the end, which the
  page's JavaScript keeps out of sight until "Show more players" is chosen. Nothing is filled in
  automatically.
- The last option, "Add a new player", comes with a "New player name" box: the player is created
  when the form is posted, and an existing name (capitals don't matter) is reused.
- The server accepts any existing player, so nobody gets stuck if JavaScript doesn't load.
"""
import re
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import Player
from accounts.player_picker import NEW_PLAYER, player_choices
from accounts.tests.helpers import log_in
from sjoelen.services.players import recent_sjoelen_players
from sjoelen.tests.factories import make_game as make_sjoelen_game
from squash.services.players import recent_squash_players
from squash.tests.factories import make_match
from yamb.models import YambGame
from yamb.services.players import recent_yamb_players
from yamb.tests.factories import make_game as make_yamb_game, make_yamb_game as make_scoresheet_game

OLD = 200  # days ago: more than 6 months


def select_html(response, name):
    match = re.search(rf'<select name="{re.escape(name)}".*?</select>', response.content.decode(), re.S)
    assert match, f"no select named {name}"
    return match.group(0)


def option_names(html):
    return re.findall(r'<option value="\d+"[^>]*>([^<]+)</option>', html)


class RecentPlayersTests(TestCase):
    def setUp(self):
        self.anna, self.bram, self.cleo = (Player.objects.create(name=n) for n in ('Anna', 'Bram', 'Cleo'))

    def test_yamb_recent_means_a_score_or_scoresheet_in_the_last_6_months(self):
        make_yamb_game({self.anna: 300})
        make_yamb_game({self.bram: 300}, days_ago=OLD)
        sheet_game = make_scoresheet_game([self.cleo])
        YambGame.objects.filter(pk=sheet_game.pk).update(created_at=sheet_game.created_at - timedelta(days=OLD))
        self.assertEqual(set(recent_yamb_players()), {self.anna})

        make_scoresheet_game([self.cleo])
        self.assertEqual(set(recent_yamb_players()), {self.anna, self.cleo})

    def test_squash_recent_counts_both_sides_of_a_match(self):
        make_match(self.anna, self.bram, [(11, 5)], date_played=date.today())
        make_match(self.anna, self.cleo, [(11, 5)], date_played=date.today() - timedelta(days=OLD))
        self.assertEqual(set(recent_squash_players()), {self.anna, self.bram})

    def test_sjoelen_recent(self):
        make_sjoelen_game({self.anna: (10, 10, 10)})
        make_sjoelen_game({self.bram: (10, 10, 10)}, days_ago=OLD)
        self.assertEqual(set(recent_sjoelen_players()), {self.anna})


class PlayerChoicesTests(TestCase):
    def setUp(self):
        self.anna, self.bram, self.cleo, self.dirk = (
            Player.objects.create(name=n) for n in ('Anna', 'Bram', 'Cleo', 'Dirk'))

    def test_order_is_me_then_recent_then_everyone_else(self):
        user = get_user_model().objects.create(username='dirk')
        self.dirk.user = user
        self.dirk.save()
        recent = Player.objects.filter(pk__in=[self.cleo.pk, self.anna.pk, self.dirk.pk])

        choices = player_choices(user, recent)

        self.assertEqual(choices.me, self.dirk)
        self.assertEqual(choices.recent, [self.anna, self.cleo])
        self.assertEqual(choices.others, [self.bram])

    def test_without_a_linked_login_there_is_no_me(self):
        user = get_user_model().objects.create(username='someone')
        choices = player_choices(user, Player.objects.filter(pk=self.anna.pk))
        self.assertIsNone(choices.me)
        self.assertEqual(choices.recent, [self.anna])

    def test_nobody_recent_means_everyone_is_shown(self):
        choices = player_choices(None, Player.objects.none())
        self.assertEqual(choices.recent, [self.anna, self.bram, self.cleo, self.dirk])
        self.assertEqual(choices.others, [])


class DropdownOnThePageTests(TestCase):
    """What the Yamb new-game page sends to the browser."""

    def setUp(self):
        self.user = log_in(self.client, 'milan')
        self.milan = Player.objects.create(name='Milan', user=self.user)
        self.emma = Player.objects.create(name='Emma')
        self.zoe = Player.objects.create(name='Zoe')
        self.squashy = Player.objects.create(name='Bob')  # only plays Squash
        make_yamb_game({self.zoe: 300, self.emma: 250})
        make_match(self.squashy, self.zoe, [(11, 5)], date_played=date.today())

    def test_me_first_then_this_games_recent_players_then_other_players(self):
        html = select_html(self.client.get(reverse('scores:new_game')), 'scores-0-player')

        self.assertEqual(option_names(html), ['Milan', 'Emma', 'Zoe', 'Bob'])
        self.assertIn('<optgroup label="Other players">', html)
        self.assertLess(html.index('Zoe'), html.index('Other players'), 'recent players come before the group')
        self.assertLess(html.index('Other players'), html.index('Bob'))
        self.assertIn(f'<option value="{NEW_PLAYER}">Add a new player', html)
        self.assertLess(html.index('Bob'), html.index('Add a new player'), 'adding a player is the last option')
        self.assertNotIn('selected', html.replace('<option value="" selected>', ''), 'nothing is pre-filled')

    def test_new_player_name_box_and_dropdown_script_are_on_the_page(self):
        response = self.client.get(reverse('scores:new_game'))
        self.assertContains(response, 'name="scores-0-player_new"')
        self.assertContains(response, 'player_picker.js')
        self.assertContains(response, 'player_picker.css')

    def test_no_show_all_players_button_on_any_game_form(self):
        """Owner's request of 2026-12-11: everything happens inside the dropdown."""
        for url in [reverse('scores:new_game'), reverse('scores:new_yamb'), reverse('squash:new_match'),
                    reverse('squash:new_session'), reverse('sjoelen:new_game')]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, 'data-show-all-players')
                self.assertNotContains(response, 'Show all players')

    def test_every_new_game_form_uses_the_dropdown(self):
        pages = [
            (reverse('scores:new_game'), 'scores-0-player'),
            (reverse('scores:new_yamb'), 'yamb_scoresheets-0-player'),
            (reverse('squash:new_match'), 'player_1'),
            (reverse('squash:new_match'), 'player_2'),
            (reverse('squash:new_session'), 'sets-0-player_a'),
            (reverse('squash:new_session'), 'sets-0-player_b'),
            (reverse('sjoelen:new_game'), 'scores-0-player'),
        ]
        for url, name in pages:
            with self.subTest(url=url, name=name):
                response = self.client.get(url)
                html = select_html(response, name)
                self.assertIn('data-player-picker', html)
                self.assertTrue(option_names(html)[0] == 'Milan', 'the logged-in person is first')
                self.assertContains(response, f'name="{name}_new"')
