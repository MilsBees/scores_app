"""Deleting a player (shared-004b part 2, owner's rules of 2026-12-08).

- Never refused because the player still has games.
- A login account is left alone (owner's choice, 2026-12-09): a player with one keeps their name.
  Only the person themselves (shared-005) or the owner in admin deletes an account.
- Solo games (they were the only player): removed or kept, as chosen.
- Games played with others always stay, with the name on them.
- The name only disappears completely once it has no games left.
"""
from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from django.test import TestCase

from accounts.models import Player
from accounts.services.player_games import games_of, remove_player
from sjoelen.models import SjoelenGame
from sjoelen.tests.factories import make_game as make_sjoelen_game
from squash.models import SquashMatch
from squash.tests.factories import make_match
from yamb.models import Game, Player as OldYambPlayer, YambGame
from yamb.tests.factories import make_game as make_yamb_game, make_yamb_game as make_scoresheet_game


class GamesOfTests(TestCase):
    def setUp(self):
        self.guus = Player.objects.create(name='Guus')
        self.milan = Player.objects.create(name='Milan')

    def test_sorts_games_into_solo_and_with_others_across_all_apps(self):
        make_yamb_game({self.guus: 300})                       # solo
        make_yamb_game({self.guus: 300, self.milan: 250})      # with others
        make_scoresheet_game([self.guus])                      # solo
        make_match(self.guus, self.milan, [(11, 5)])           # with others
        make_sjoelen_game({self.guus: (10, 10, 10)})           # solo

        games = games_of(self.guus)

        self.assertEqual(len(games.solo), 3)
        self.assertEqual(len(games.with_others), 2)
        self.assertEqual({g.game for g in games.solo}, {'Yamb', 'Sjoelen'})
        self.assertEqual({g.game for g in games.with_others}, {'Yamb', 'Squash'})

    def test_other_peoples_games_are_not_listed(self):
        make_yamb_game({self.milan: 250})
        games = games_of(self.guus)
        self.assertEqual(games.solo, [])
        self.assertEqual(games.with_others, [])


class RemovePlayerTests(TestCase):
    def setUp(self):
        self.guus = Player.objects.create(name='Guus')
        self.milan = Player.objects.create(name='Milan')

    def test_player_without_games_is_removed_completely(self):
        self.assertTrue(remove_player(self.guus, remove_solo_games=False))
        self.assertFalse(Player.objects.filter(name='Guus').exists())

    def test_never_refused_when_they_have_games_with_others(self):
        make_match(self.guus, self.milan, [(11, 5)])

        removed = remove_player(self.guus, remove_solo_games=True)

        self.assertFalse(removed)  # the name stays on the shared game
        self.assertEqual(SquashMatch.objects.get().player_1, self.guus)

    def link_login(self):
        user = get_user_model().objects.create_user('guus', password='x-123456789')
        self.guus.user = user
        self.guus.save()
        return user

    def test_login_account_is_left_alone(self):
        user = self.link_login()
        make_match(self.guus, self.milan, [(11, 5)])

        removed = remove_player(self.guus, remove_solo_games=False)

        self.assertFalse(removed)
        self.guus.refresh_from_db()
        self.assertEqual(self.guus.user, user)

    def test_player_with_login_keeps_the_name_but_solo_games_can_go(self):
        user = self.link_login()
        make_yamb_game({self.guus: 300})

        removed = remove_player(self.guus, remove_solo_games=True)

        self.assertFalse(removed)
        self.assertEqual(Game.objects.count(), 0)
        self.guus.refresh_from_db()
        self.assertEqual(self.guus.user, user)

    def test_solo_games_kept_when_chosen(self):
        make_yamb_game({self.guus: 300})
        make_sjoelen_game({self.guus: (10, 10, 10)})

        removed = remove_player(self.guus, remove_solo_games=False)

        self.assertFalse(removed)
        self.assertTrue(Player.objects.filter(pk=self.guus.pk).exists())
        self.assertEqual(Game.objects.count(), 1)
        self.assertEqual(SjoelenGame.objects.count(), 1)

    def test_solo_games_removed_when_chosen_and_then_the_name_goes(self):
        make_yamb_game({self.guus: 300})
        make_scoresheet_game([self.guus])
        make_sjoelen_game({self.guus: (10, 10, 10)})

        removed = remove_player(self.guus, remove_solo_games=True)

        self.assertTrue(removed)
        self.assertFalse(Player.objects.filter(pk=self.guus.pk).exists())
        self.assertEqual(Game.objects.count(), 0)
        self.assertEqual(YambGame.objects.count(), 0)
        self.assertEqual(SjoelenGame.objects.count(), 0)

    def test_removing_solo_games_never_touches_games_with_others(self):
        make_yamb_game({self.guus: 300})
        shared = make_yamb_game({self.guus: 300, self.milan: 250})

        removed = remove_player(self.guus, remove_solo_games=True)

        self.assertFalse(removed)
        self.assertEqual(list(Game.objects.all()), [shared])
        self.assertEqual(shared.scores.count(), 2)

    def test_old_per_game_record_does_not_block_removal(self):
        old = OldYambPlayer.objects.create(name='Guus')  # links itself to the shared Guus
        self.assertEqual(old.person, self.guus)

        self.assertTrue(remove_player(self.guus, remove_solo_games=False))
        self.assertFalse(Player.objects.filter(pk=self.guus.pk).exists())


class GamesAreProtectedTests(TestCase):
    def test_deleting_a_player_directly_cannot_wipe_their_games(self):
        guus = Player.objects.create(name='Guus')
        make_yamb_game({guus: 300})
        with self.assertRaises(ProtectedError):
            guus.delete()
