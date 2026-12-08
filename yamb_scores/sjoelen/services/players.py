"""Who counts as a Sjoelen player on the shared player list (shared-004b part 2)."""
from django.db.models import Exists, OuterRef, Q

from accounts.models import Player
from accounts.services.player_games import played_any_game
from sjoelen.models import SjoelenScore


def played_sjoelen():
    """Filter: at least one Sjoelen score."""
    return Q(Exists(SjoelenScore.objects.filter(player=OuterRef('pk'))))


def sjoelen_players():
    """People who played Sjoelen."""
    return Player.objects.filter(played_sjoelen())


def listed_players():
    """The Sjoelen Players page: people who played Sjoelen, plus brand-new players with no games yet."""
    return Player.objects.filter(played_sjoelen() | ~played_any_game())
