"""Each game's Players pages work on the one shared player list (shared-004b part 2)."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import Player
from accounts.tests.helpers import log_in
from sjoelen.tests.factories import make_game as make_sjoelen_game
from squash.models import SquashMatch
from squash.tests.factories import make_match
from yamb.models import Game
from yamb.tests.factories import make_game as make_yamb_game, make_yamb_game as make_scoresheet_game

APPS = ['scores', 'squash', 'sjoelen']  # URL namespaces; "scores" is Yamb


class PlayerListTests(TestCase):
    def setUp(self):
        self.anna = Player.objects.create(name='Anna')   # plays Yamb
        self.bram = Player.objects.create(name='Bram')   # plays Squash with Cleo
        self.cleo = Player.objects.create(name='Cleo')
        self.dirk = Player.objects.create(name='Dirk')   # brand new, no games yet
        self.eva = Player.objects.create(name='Eva')     # plays Sjoelen
        make_yamb_game({self.anna: 300})
        make_match(self.bram, self.cleo, [(11, 5)])
        make_sjoelen_game({self.eva: (10, 10, 10)})

    def names_on(self, namespace):
        response = self.client.get(reverse(f'{namespace}:player_list'))
        return [p.name for p in response.context['players']]

    def test_every_game_lists_everyone(self):
        # Owner's choice (2026-12-09): one list of people, the same on every Players page,
        # just like the player dropdowns. Stats still only show who played that game.
        everyone = ['Anna', 'Bram', 'Cleo', 'Dirk', 'Eva']
        for namespace in APPS:
            self.assertEqual(self.names_on(namespace), everyone)


class AddPlayerTests(TestCase):
    def setUp(self):
        log_in(self.client)

    def test_adding_in_any_game_creates_one_shared_player(self):
        for namespace in APPS:
            name = f'New {namespace}'
            response = self.client.post(reverse(f'{namespace}:new_player'), {'name': name})
            self.assertRedirects(response, reverse(f'{namespace}:player_list'))
        self.assertEqual(Player.objects.count(), 3)

    def test_name_that_already_exists_in_another_game_is_refused(self):
        guus = Player.objects.create(name='Guus')
        make_match(guus, Player.objects.create(name='Milan'), [(11, 5)])

        for namespace in APPS:
            response = self.client.post(reverse(f'{namespace}:new_player'), {'name': ' guus '})
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'already exists')
        self.assertEqual(Player.objects.filter(name__iexact='guus').count(), 1)


class EmptyPostTests(TestCase):
    def test_empty_post_says_the_name_is_required(self):
        log_in(self.client)
        response = self.client.post(reverse('scores:new_player'), {})
        self.assertContains(response, 'required')
        self.assertEqual(Player.objects.count(), 0)


class LongGameListTests(TestCase):
    def test_warning_shows_ten_games_and_a_count_of_the_rest(self):
        log_in(self.client)
        guus = Player.objects.create(name='Guus')
        for _ in range(12):
            make_yamb_game({guus: 300})
        response = self.client.get(reverse('scores:delete_player', args=[guus.pk]))
        self.assertContains(response, 'only player in 12 game(s)')
        self.assertContains(response, 'and 2 more')


class EditPlayerTests(TestCase):
    def setUp(self):
        log_in(self.client)
        self.guus = Player.objects.create(name='Guus')

    def test_page_says_the_name_changes_in_every_game(self):
        for namespace in APPS:
            response = self.client.get(reverse(f'{namespace}:edit_player', args=[self.guus.pk]))
            self.assertContains(response, 'changes the name in every game')

    def test_rename_shows_everywhere(self):
        make_yamb_game({self.guus: 300})
        make_match(self.guus, Player.objects.create(name='Milan'), [(11, 5)])

        self.client.post(reverse('squash:edit_player', args=[self.guus.pk]), {'name': 'Guus B'})

        self.assertEqual(Game.objects.get().scores.get().player.name, 'Guus B')
        self.assertEqual(SquashMatch.objects.get().player_1.name, 'Guus B')

    def test_rename_to_someone_elses_name_is_refused(self):
        Player.objects.create(name='Milan')
        response = self.client.post(reverse('scores:edit_player', args=[self.guus.pk]), {'name': 'MILAN'})
        self.assertContains(response, 'already exists')
        self.guus.refresh_from_db()
        self.assertEqual(self.guus.name, 'Guus')


class DeletePlayerTests(TestCase):
    def setUp(self):
        log_in(self.client)
        self.guus = Player.objects.create(name='Guus')
        self.milan = Player.objects.create(name='Milan')

    def test_warning_page_lists_games_and_asks_if_sure(self):
        make_yamb_game({self.guus: 300})
        make_match(self.guus, self.milan, [(11, 5)])

        for namespace in APPS:
            response = self.client.get(reverse(f'{namespace}:delete_player', args=[self.guus.pk]))
            self.assertContains(response, 'Are you sure')
            self.assertContains(response, 'Squash')        # game with others
            self.assertContains(response, 'Yamb')          # solo game
            self.assertContains(response, 'name="solo_games"')
        self.assertTrue(Player.objects.filter(pk=self.guus.pk).exists())  # GET changes nothing

    def test_never_refused_and_keeps_games_with_others(self):
        make_match(self.guus, self.milan, [(11, 5)])

        response = self.client.post(reverse('sjoelen:delete_player', args=[self.guus.pk]),
                                    {'solo_games': 'remove'}, follow=True)

        self.assertRedirects(response, reverse('sjoelen:player_list'))
        self.assertEqual(SquashMatch.objects.get().player_1.name, 'Guus')

    def link_login(self):
        self.guus.user = get_user_model().objects.create(username='guus')
        self.guus.save()
        return self.guus.user

    def test_warning_explains_the_account_is_left_alone(self):
        self.link_login()
        make_yamb_game({self.guus: 300})
        response = self.client.get(reverse('scores:delete_player', args=[self.guus.pk]))
        self.assertContains(response, 'Guus has a login account, so the name stays')
        self.assertContains(response, 'name="solo_games"')  # solo games can still be removed

    def test_with_login_and_nothing_to_remove_there_is_no_delete_button(self):
        self.link_login()
        make_match(self.guus, self.milan, [(11, 5)])
        response = self.client.get(reverse('squash:delete_player', args=[self.guus.pk]))
        self.assertContains(response, 'Guus has a login account, so the name stays')
        self.assertNotContains(response, 'Yes, delete')

    def test_with_login_the_account_and_name_stay(self):
        user = self.link_login()
        make_match(self.guus, self.milan, [(11, 5)])

        response = self.client.post(reverse('squash:delete_player', args=[self.guus.pk]), follow=True)

        self.assertContains(response, "Guus can&#x27;t be removed, because Guus has a login account")
        self.assertContains(response, 'Nothing has changed')
        self.guus.refresh_from_db()
        self.assertEqual(self.guus.user, user)

    def test_with_login_removed_solo_games_are_mentioned(self):
        self.link_login()
        make_yamb_game({self.guus: 300})

        response = self.client.post(reverse('scores:delete_player', args=[self.guus.pk]),
                                    {'solo_games': 'remove'}, follow=True)

        self.assertContains(response, 'The games where Guus was the only player were removed')
        self.assertContains(response, 'because Guus has a login account')
        self.assertEqual(Game.objects.count(), 0)
        self.assertTrue(Player.objects.filter(pk=self.guus.pk).exists())

    def test_without_login_and_with_games_nothing_changes_and_it_says_so(self):
        make_match(self.guus, self.milan, [(11, 5)])

        response = self.client.post(reverse('squash:delete_player', args=[self.guus.pk]), follow=True)

        self.assertContains(response, "Guus can&#x27;t be removed")
        self.assertContains(response, 'Nothing has changed')
        self.assertTrue(Player.objects.filter(pk=self.guus.pk).exists())

    def test_removed_solo_games_are_mentioned_when_the_name_stays(self):
        make_yamb_game({self.guus: 300})
        make_match(self.guus, self.milan, [(11, 5)])

        response = self.client.post(reverse('scores:delete_player', args=[self.guus.pk]),
                                    {'solo_games': 'remove'}, follow=True)

        self.assertContains(response, 'The games where Guus was the only player were removed')
        self.assertNotContains(response, 'Nothing has changed')
        self.assertEqual(Game.objects.count(), 0)

    def test_keep_solo_games_is_the_default(self):
        make_yamb_game({self.guus: 300})
        self.client.post(reverse('scores:delete_player', args=[self.guus.pk]))
        self.assertEqual(Game.objects.count(), 1)
        self.assertTrue(Player.objects.filter(pk=self.guus.pk).exists())

    def test_remove_solo_games_then_name_is_gone(self):
        make_yamb_game({self.guus: 300})

        response = self.client.post(reverse('scores:delete_player', args=[self.guus.pk]),
                                    {'solo_games': 'remove'}, follow=True)

        self.assertContains(response, 'has been deleted')
        self.assertEqual(Game.objects.count(), 0)
        self.assertFalse(Player.objects.filter(pk=self.guus.pk).exists())
