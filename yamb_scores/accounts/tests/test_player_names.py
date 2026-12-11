"""How player names are saved (owner's request, 2026-12-11).

Words typed in lowercase get a capital, but Dutch name particles ("tussenvoegsels") like
"van der" stay lowercase: "edwin van der sar" becomes "Edwin van der Sar", not "Edwin Van Der Sar".
Anything typed with a capital is kept as typed. The same rule applies on the Players page
(Add and Edit) and in the game forms' "Add a new player" field.
"""
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from accounts.models import Player
from accounts.player_picker import NEW_PLAYER
from accounts.services.players import tidy_name
from accounts.tests.helpers import log_in


def management_form(prefix, total):
    return {f'{prefix}-TOTAL_FORMS': str(total), f'{prefix}-INITIAL_FORMS': '0',
            f'{prefix}-MIN_NUM_FORMS': '0', f'{prefix}-MAX_NUM_FORMS': '1000'}


class TidyNameTests(SimpleTestCase):
    def test_examples(self):
        examples = {
            'edwin van der sar': 'Edwin van der Sar',
            'Edwin van der Sar': 'Edwin van der Sar',
            '  jan   de vries ': 'Jan de Vries',
            'guus': 'Guus',
            'anna ter horst': 'Anna ter Horst',
            "piet van 't hek": "Piet van 't Hek",
            'van gaal': 'Van Gaal',  # a particle that starts the name gets a capital
            'marie jansen-van dijk': 'Marie Jansen-van Dijk',
            'McDonald': 'McDonald',  # typed with capitals: left alone
            'Edwin Van Der Sar': 'Edwin Van Der Sar',  # typed that way on purpose: left alone
            'Guus B.': 'Guus B.',
            "o'brien": "O'Brien",
        }
        for typed, saved in examples.items():
            with self.subTest(typed=typed):
                self.assertEqual(tidy_name(typed), saved)


class PlayersPageNameTests(TestCase):
    def setUp(self):
        log_in(self.client)

    def test_add_keeps_particles_lowercase(self):
        self.client.post(reverse('squash:new_player'), {'name': 'edwin van der sar'})
        self.assertTrue(Player.objects.filter(name='Edwin van der Sar').exists())

    def test_edit_can_correct_a_wrongly_capitalised_name(self):
        edwin = Player.objects.create(name='Edwin Van Der Sar')
        response = self.client.post(reverse('scores:edit_player', args=[edwin.pk]), {'name': 'Edwin van der Sar'})
        self.assertEqual(response.status_code, 302)
        edwin.refresh_from_db()
        self.assertEqual(edwin.name, 'Edwin van der Sar')


class AddNewPlayerFieldNameTests(TestCase):
    def test_game_form_keeps_particles_lowercase(self):
        log_in(self.client)
        self.client.post(reverse('scores:new_game'), {
            **management_form('scores', 1),
            'scores-0-player': NEW_PLAYER, 'scores-0-player_new': 'edwin van der sar', 'scores-0-score': '300'})
        self.assertTrue(Player.objects.filter(name='Edwin van der Sar').exists())
