"""Adding a new player straight from a game form's dropdown (shared-004b part 3).

See test_player_picker.py for what the dropdown lists. Here: posting the forms.
"""
from django.test import TestCase
from django.urls import reverse

from accounts.models import Player
from accounts.player_picker import NEW_PLAYER
from accounts.tests.helpers import log_in
from sjoelen.models import SjoelenGame
from squash.models import SquashMatch
from yamb.models import Game, YambGame
from yamb.tests.factories import COMPLETE_SHEET


def management_form(prefix, total):
    return {f"{prefix}-TOTAL_FORMS": str(total), f"{prefix}-INITIAL_FORMS": "0",
            f"{prefix}-MIN_NUM_FORMS": "0", f"{prefix}-MAX_NUM_FORMS": "1000"}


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

    def test_refused_game_does_not_leave_a_new_player_behind(self):
        # Review finding: the name is only kept when the game itself is saved.
        response = self.client.post(reverse('sjoelen:new_game'), {
            **management_form('scores', 3),
            'scores-0-player': NEW_PLAYER, 'scores-0-player_new': 'Guss',
            'scores-0-round_1': '40', 'scores-0-round_2': '38', 'scores-0-round_3': '45',
            'scores-1-player': self.milan.pk, 'scores-1-round_1': '1', 'scores-1-round_2': '1', 'scores-1-round_3': '1',
            'scores-2-player': self.milan.pk, 'scores-2-round_1': '2', 'scores-2-round_2': '2', 'scores-2-round_3': '2'})
        self.assertContains(response, 'Each player can only appear once')
        self.assertFalse(Player.objects.filter(name='Guss').exists())

    def test_refused_squash_match_does_not_leave_new_players_behind(self):
        self.client.post(reverse('squash:new_match'), {
            'player_1': NEW_PLAYER, 'player_1_new': 'Guus', 'player_2': self.milan.pk,
            'date_played': '', 'set_type': '11', **management_form('sets', 1),
            'sets-0-player_1_points': '11', 'sets-0-player_2_points': '9'})
        self.assertFalse(Player.objects.filter(name='Guus').exists())

    def test_removed_row_does_not_create_its_new_player(self):
        self.client.post(reverse('scores:new_game'), {
            **management_form('scores', 2),
            'scores-0-player': self.milan.pk, 'scores-0-score': '300',
            'scores-1-player': NEW_PLAYER, 'scores-1-player_new': 'Guus', 'scores-1-score': '',
            'scores-1-DELETE': 'on'})
        self.assertEqual(Game.objects.get().scores.get().player, self.milan)
        self.assertFalse(Player.objects.filter(name='Guus').exists())
