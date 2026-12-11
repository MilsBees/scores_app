"""Who counts as a Squash player on the shared player list (shared-004b part 2)."""
from django.db.models import Exists, OuterRef, Q

from accounts.models import Player
from accounts.player_picker import recent_since
from squash.models import SquashMatch


def played_squash():
    """Filter: at least one match, on either side."""
    return (Q(Exists(SquashMatch.objects.filter(player_1=OuterRef('pk'))))
            | Q(Exists(SquashMatch.objects.filter(player_2=OuterRef('pk')))))


def squash_players():
    """People who played Squash."""
    return Player.objects.filter(played_squash())


def recent_squash_players():
    """People with a match in the last 6 months, on either side (the player dropdown, part 3)."""
    recent = SquashMatch.objects.filter(date_played__gte=recent_since().date())
    return Player.objects.filter(
        Q(Exists(recent.filter(player_1=OuterRef('pk')))) | Q(Exists(recent.filter(player_2=OuterRef('pk'))))
    )

