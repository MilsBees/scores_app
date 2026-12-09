"""The player dropdown in every new-game form (shared-004b part 3, owner's choices of 2026-12-09).

- First the logged-in person (if their login is linked), then people who played *this* game in
  the last 6 months, A to Z. Everyone else sits in an "Other players" group that the page's
  JavaScript folds away until "show more" is used. Nothing is filled in automatically.
- The last option, "Can't find someone? ...", comes with a "New player name" box: the player is
  created when the form is posted, and an existing name (capitals don't matter) is reused.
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
from sjoelen.models import SjoelenGame
from sjoelen.services.players import recent_sjoelen_players
from sjoelen.tests.factories import make_game as make_sjoelen_game
from squash.models import SquashMatch
from squash.services.players import recent_squash_players
from squash.tests.factories import make_match
from yamb.models import Game, YambGame
from yamb.services.players import recent_yamb_players
from yamb.tests.factories import COMPLETE_SHEET, make_game as make_yamb_game, make_yamb_game as make_scoresheet_game

OLD = 200  # days ago: more than 6 months


def management_form(prefix, total):
    return {f"{prefix}-TOTAL_FORMS": str(total), f"{prefix}-INITIAL_FORMS": "0",
            f"{prefix}-MIN_NUM_FORMS": "0", f"{prefix}-MAX_NUM_FORMS": "1000"}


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
        self.assertIn(f'<option value="{NEW_PLAYER}">Can&#x27;t find someone?', html)
        self.assertNotIn('selected', html.replace('<option value="" selected>', ''), 'nothing is pre-filled')

    def test_new_player_name_box_and_show_all_button_are_on_the_page(self):
        response = self.client.get(reverse('scores:new_game'))
        self.assertContains(response, 'name="scores-0-player_new"')
        self.assertContains(response, 'data-show-all-players')
        self.assertContains(response, 'player_picker.js')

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


class AddPlayerFromTheDropdownTests(TestCase):
    def setUp(self):
        log_in(self.client)
        self.milan = Player.objects.create(name='Milan')

    def yamb_game(self, choice, new_name=''):
        return self.client.post(reverse('scores:new_game'), {
            **management_form('scores', 1),
            'scores-0-player': choice, 'scores-0-player_new': new_name, 'scores-0-score': '300'})

    def test_new_name_creates_the_player_and_saves_the_game(self):
        response = self.yamb_game(NEW_PLAYER, '  guus  ')
        self.assertRedirects(response, reverse('scores:game_list'))
        guus = Player.objects.get(name='Guus')  # tidied and capitalised like the Players page
        self.assertEqual(Game.objects.get().scores.get().player, guus)

    def test_existing_name_in_other_capitals_is_reused(self):
        self.yamb_game(NEW_PLAYER, 'MILAN')
        self.assertEqual(Player.objects.count(), 1)
        self.assertEqual(Game.objects.get().scores.get().player, self.milan)

    def test_new_without_a_name_is_refused(self):
        response = self.yamb_game(NEW_PLAYER, '   ')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Type the new player&#x27;s name')
        self.assertEqual(Game.objects.count(), 0)
        self.assertEqual(Player.objects.count(), 1)

    def test_a_typed_name_is_ignored_when_someone_is_picked(self):
        self.yamb_game(self.milan.pk, 'Guus')
        self.assertEqual(Game.objects.get().scores.get().player, self.milan)
        self.assertFalse(Player.objects.filter(name='Guus').exists())

    def test_a_typed_name_without_picking_counts_as_new(self):
        # Without JavaScript the box is always visible: typing a name is enough.
        self.yamb_game('', 'Guus')
        self.assertEqual(Game.objects.get().scores.get().player.name, 'Guus')

    def test_someone_who_is_not_a_recent_player_can_still_be_picked(self):
        self.yamb_game(self.milan.pk)  # Milan never played Yamb
        self.assertEqual(Game.objects.get().scores.get().player, self.milan)

    def test_unknown_player_number_is_refused(self):
        response = self.yamb_game('999999')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Game.objects.count(), 0)

    def test_new_player_in_a_yamb_scoresheet(self):
        data = {**management_form('yamb_scoresheets', 1),
                'yamb_scoresheets-0-player': NEW_PLAYER, 'yamb_scoresheets-0-player_new': 'Guus',
                **{f'yamb_scoresheets-0-{k}': v for k, v in COMPLETE_SHEET.items()}}
        self.client.post(reverse('scores:new_yamb'), data)
        self.assertEqual(YambGame.objects.get().yamb_scoresheets.get().player.name, 'Guus')

    def test_new_players_in_a_squash_match(self):
        self.client.post(reverse('squash:new_match'), {
            'player_1': NEW_PLAYER, 'player_1_new': 'Guus', 'player_2': NEW_PLAYER, 'player_2_new': 'Emma',
            'date_played': '2026-12-01', 'set_type': '11', **management_form('sets', 1),
            'sets-0-player_1_points': '11', 'sets-0-player_2_points': '9'})
        match = SquashMatch.objects.get()
        self.assertEqual((match.player_1.name, match.player_2.name), ('Guus', 'Emma'))

    def test_same_new_name_twice_in_a_squash_match_is_refused(self):
        response = self.client.post(reverse('squash:new_match'), {
            'player_1': NEW_PLAYER, 'player_1_new': 'Guus', 'player_2': NEW_PLAYER, 'player_2_new': 'guus',
            'date_played': '2026-12-01', 'set_type': '11', **management_form('sets', 1),
            'sets-0-player_1_points': '11', 'sets-0-player_2_points': '9'})
        self.assertContains(response, 'Players must be different')
        self.assertEqual(SquashMatch.objects.count(), 0)

    def test_new_player_in_a_squash_session(self):
        self.client.post(reverse('squash:new_session'), {
            'date_played': '2026-12-02', 'set_type': '11', **management_form('sets', 1),
            'sets-0-player_a': self.milan.pk, 'sets-0-player_b': NEW_PLAYER, 'sets-0-player_b_new': 'Guus',
            'sets-0-player_a_points': '11', 'sets-0-player_b_points': '7'})
        match = SquashMatch.objects.get()
        self.assertEqual({match.player_1.name, match.player_2.name}, {'Milan', 'Guus'})

    def test_session_row_mistakes_are_shown(self):
        response = self.client.post(reverse('squash:new_session'), {
            'date_played': '2026-12-02', 'set_type': '11', **management_form('sets', 1),
            'sets-0-player_a': self.milan.pk, 'sets-0-player_b': NEW_PLAYER, 'sets-0-player_b_new': '',
            'sets-0-player_a_points': '11', 'sets-0-player_b_points': '7'})
        self.assertContains(response, 'Please fix the following errors')
        self.assertContains(response, 'Type the new player&#x27;s name')
        self.assertEqual(SquashMatch.objects.count(), 0)

    def test_session_same_player_twice_says_why(self):
        response = self.client.post(reverse('squash:new_session'), {
            'date_played': '2026-12-02', 'set_type': '11', **management_form('sets', 1),
            'sets-0-player_a': self.milan.pk, 'sets-0-player_b': self.milan.pk,
            'sets-0-player_a_points': '11', 'sets-0-player_b_points': '7'})
        self.assertContains(response, 'Players must be different')

    def test_new_player_in_a_sjoelen_game(self):
        self.client.post(reverse('sjoelen:new_game'), {
            **management_form('scores', 1), 'scores-0-player': NEW_PLAYER, 'scores-0-player_new': 'Guus',
            'scores-0-round_1': '40', 'scores-0-round_2': '38', 'scores-0-round_3': '45'})
        self.assertEqual(SjoelenGame.objects.get().scores.get().player.name, 'Guus')

    def test_creating_a_player_needs_a_login(self):
        self.client.logout()
        self.yamb_game(NEW_PLAYER, 'Guus')
        self.assertFalse(Player.objects.filter(name='Guus').exists())
