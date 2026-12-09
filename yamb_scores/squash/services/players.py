"""Who counts as a Squash player on the shared player list (shared-004b part 2)."""
from django.db.models import Exists, OuterRef, Q

from accounts.models import Player
from squash.models import SquashMatch


def played_squash():
    """Filter: at least one match, on either side."""
    return (Q(Exists(SquashMatch.objects.filter(player_1=OuterRef('pk'))))
            | Q(Exists(SquashMatch.objects.filter(player_2=OuterRef('pk')))))


def squash_players():
    """People who played Squash."""
    return Player.objects.filter(played_squash())

