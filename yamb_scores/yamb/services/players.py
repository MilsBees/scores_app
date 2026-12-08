"""Who counts as a Yamb player on the shared player list (shared-004b part 2)."""
from django.db.models import Exists, OuterRef, Q

from accounts.models import Player
from accounts.services.player_games import played_any_game
from yamb.models import Score, YambScoresheet


def played_yamb():
    """Filter: a Yamb score or a Yamb scoresheet."""
    return (Q(Exists(Score.objects.filter(player=OuterRef('pk'))))
            | Q(Exists(YambScoresheet.objects.filter(player=OuterRef('pk')))))


def yamb_players():
    """People who played Yamb."""
    return Player.objects.filter(played_yamb())


def listed_players():
    """The Yamb Players page: people who played Yamb, plus brand-new players with no games yet."""
    return Player.objects.filter(played_yamb() | ~played_any_game())
