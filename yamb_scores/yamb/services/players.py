"""Who counts as a Yamb player on the shared player list (shared-004b part 2)."""
from django.db.models import Exists, OuterRef, Q

from accounts.models import Player
from accounts.player_picker import recent_since
from yamb.models import Score, YambScoresheet


def played_yamb():
    """Filter: a Yamb score or a Yamb scoresheet."""
    return (Q(Exists(Score.objects.filter(player=OuterRef('pk'))))
            | Q(Exists(YambScoresheet.objects.filter(player=OuterRef('pk')))))


def yamb_players():
    """People who played Yamb."""
    return Player.objects.filter(played_yamb())


def recent_yamb_players():
    """People with a Yamb score or scoresheet in the last 6 months (the player dropdown, part 3)."""
    since = recent_since()
    return Player.objects.filter(
        Q(Exists(Score.objects.filter(player=OuterRef('pk'), game__played_at__gte=since)))
        | Q(Exists(YambScoresheet.objects.filter(player=OuterRef('pk'), game__created_at__gte=since)))
    )

