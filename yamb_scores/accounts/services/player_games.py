"""A player's games across Yamb, Squash and Sjoelen, and deleting a player (shared-004b part 2).

Owner's rules (2026-12-08): deleting is never refused because of games. Solo games are removed
or kept, as chosen; games played with others always stay, with the name on them. The name only
disappears completely once it has no games left.

A login account is left alone (owner's choice, 2026-12-09): anyone logged in can delete a player,
so a player with an account keeps their name. Only the person themselves (shared-005) or the
owner in admin deletes an account; the player then stays, without an account.

The person is shared, so this is the one place that knows about every game's tables.
"""
from dataclasses import dataclass, field

from django.apps import apps
from django.db import transaction
from django.db.models import ProtectedError
from django.db.models import Exists, OuterRef, Q


@dataclass
class GameRef:
    game: str          # 'Yamb', 'Squash' or 'Sjoelen'
    description: str


@dataclass
class PlayerGames:
    solo: list = field(default_factory=list)          # GameRef: they were the only player
    with_others: list = field(default_factory=list)   # GameRef: these always stay
    solo_games: list = field(default_factory=list, repr=False)


def _model(label):
    return apps.get_model(label)


def _split(games, rows_model, person):
    """Split games (each with rows in `rows_model`) into solo and with others."""
    others = rows_model.objects.filter(game=OuterRef('pk')).exclude(player=person)
    games = games.annotate(has_others=Exists(others))
    return [g for g in games if not g.has_others], [g for g in games if g.has_others]


def games_of(person):
    result = PlayerGames()

    def add(game_name, solo, with_others, describe):
        result.solo += [GameRef(game_name, describe(g)) for g in solo]
        result.with_others += [GameRef(game_name, describe(g)) for g in with_others]
        result.solo_games += solo

    Game, Score = _model('yamb.Game'), _model('yamb.Score')
    solo, shared = _split(Game.objects.filter(scores__player=person).distinct(), Score, person)
    add('Yamb', solo, shared, lambda g: f"score, {g.played_at:%d %b %Y}")

    YambGame, Sheet = _model('yamb.YambGame'), _model('yamb.YambScoresheet')
    solo, shared = _split(YambGame.objects.filter(yamb_scoresheets__player=person).distinct(), Sheet, person)
    # A scoresheet linked to a recorded game listed above is the same real game (yamb-002):
    # list it once, but still delete both.
    listed = {g.pk for g in result.solo_games} | set(
        Game.objects.filter(scores__player=person).values_list('pk', flat=True))
    add('Yamb', [g for g in solo if g.recorded_game_id not in listed],
        [g for g in shared if g.recorded_game_id not in listed],
        lambda g: f"scoresheet, {g.created_at:%d %b %Y}")
    result.solo_games += [g for g in solo if g.recorded_game_id in listed]

    SjoelenGame, SjoelenScore = _model('sjoelen.SjoelenGame'), _model('sjoelen.SjoelenScore')
    solo, shared = _split(SjoelenGame.objects.filter(scores__player=person).distinct(), SjoelenScore, person)
    add('Sjoelen', solo, shared, lambda g: f"game, {g.played_at:%d %b %Y}")

    matches = list(
        _model('squash.SquashMatch').objects.filter(Q(player_1=person) | Q(player_2=person))
        .select_related('player_1', 'player_2')
    )
    solo = [m for m in matches if m.player_1_id == m.player_2_id]  # only after a merge of two names
    shared = [m for m in matches if m.player_1_id != m.player_2_id]
    add('Squash', solo, shared, lambda m: f"match {m.player_1} vs {m.player_2}, {m.date_played:%d %b %Y}")
    return result


def has_games(person):
    games = games_of(person)
    return bool(games.solo or games.with_others)


@transaction.atomic
def remove_player(person, remove_solo_games):
    """Delete a player by the owner's rules. Returns True if the name is gone completely."""
    games = games_of(person)
    if remove_solo_games:
        for game in games.solo_games:
            game.delete()
    elif games.solo:
        return False
    if games.with_others or person.user_id is not None:
        return False
    # No games left: also remove the frozen per-game records (part 1), which point at this person.
    try:
        with transaction.atomic():
            for label in ('yamb.Player', 'squash.SquashPlayer', 'sjoelen.SjoelenPlayer'):
                _model(label).objects.filter(person=person).delete()
            person.delete()
    except ProtectedError:  # a game was saved for them meanwhile: the name stays on it
        return False
    return True

