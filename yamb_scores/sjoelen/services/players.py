"""Who counts as a Sjoelen player on the shared player list (shared-004b part 2)."""
from django.db.models import Exists, OuterRef, Q

from accounts.models import Player
from accounts.player_picker import recent_since
from sjoelen.models import SjoelenScore


def played_sjoelen():
    """Filter: at least one Sjoelen score."""
    return Q(Exists(SjoelenScore.objects.filter(player=OuterRef('pk'))))


def sjoelen_players():
    """People who played Sjoelen."""
    return Player.objects.filter(played_sjoelen())


def recent_sjoelen_players():
    """People with a Sjoelen score in the last 6 months (the player dropdown, part 3)."""
    recent = SjoelenScore.objects.filter(player=OuterRef('pk'), game__played_at__gte=recent_since())
    return Player.objects.filter(Exists(recent))

