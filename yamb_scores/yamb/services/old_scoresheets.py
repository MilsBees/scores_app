"""Match scoresheet games from before yamb-002 to the games recorded from them.

Before the link existed, a scoresheet was recorded by saving a pre-filled "New game" page
right after it (sometimes twice, after an edit; sometimes never). This module only looks and
sorts; changing anything is up to the owner, through the link_yamb_scoresheets command.
"""
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta

from django.utils.timezone import localtime

from yamb.models import Game, YambGame

# A recorded game counts as "from this sheet" when it has exactly the same players and was
# saved between just before the sheet was made and a day after its last edit.
BEFORE = timedelta(minutes=5)
AFTER = timedelta(days=1)

CERTAIN = 'certain'              # exactly one recorded game with the same players and scores
SEVERAL_EXACT = 'several_exact'  # the same scores recorded more than once
DIFFERENT_SCORE = 'different'    # recorded, but with other scores (probably before an edit)
NOT_RECORDED = 'not_recorded'    # no recorded game found
INCOMPLETE = 'incomplete'        # a sheet isn't finished; nothing to record yet


@dataclass
class Finding:
    yamb_game: YambGame
    kind: str
    exact: list = field(default_factory=list)   # recorded games with the sheet's scores
    others: list = field(default_factory=list)  # same players and time, other scores


def scores_of(game):
    return {score.player_id: score.score for score in game.scores.all()}


def describe_scores(pairs):
    """'Anna 656, Bram 610' from (name, score) pairs."""
    return ', '.join(f'{name} {score}' for name, score in sorted(pairs))


def describe_yamb_game(yamb_game):
    pairs = [(s.player.name, s.final_score if s.final_score is not None else '…')
             for s in yamb_game.yamb_scoresheets.all()]
    return f'scoresheet game #{yamb_game.pk} ({localtime(yamb_game.created_at):%Y-%m-%d %H:%M}, {describe_scores(pairs)})'


def describe_game(game):
    pairs = [(s.player.name, s.score) for s in game.scores.all()]
    return f'recorded game #{game.pk} ({localtime(game.played_at):%Y-%m-%d %H:%M}, {describe_scores(pairs)})'


def find_unlinked():
    """One Finding per scoresheet game that isn't linked yet, oldest first."""
    free_games = defaultdict(list)
    for game in Game.objects.filter(scoresheet_game__isnull=True).prefetch_related('scores__player'):
        free_games[frozenset(scores_of(game))].append(game)

    findings = []
    yamb_games = (YambGame.objects.filter(recorded_game__isnull=True)
                  .prefetch_related('yamb_scoresheets__player').order_by('created_at'))
    for yamb_game in yamb_games:
        sheets = list(yamb_game.yamb_scoresheets.all())
        if not sheets or any(s.final_score is None for s in sheets):
            findings.append(Finding(yamb_game, INCOMPLETE))
            continue
        wanted = {s.player_id: s.final_score for s in sheets}
        start = yamb_game.created_at - BEFORE
        end = max([yamb_game.updated_at] + [s.updated_at for s in sheets]) + AFTER
        candidates = [g for g in free_games[frozenset(wanted)] if start <= g.played_at <= end]
        exact = [g for g in candidates if scores_of(g) == wanted]
        others = [g for g in candidates if g not in exact]
        if len(exact) == 1:
            kind = CERTAIN
        elif exact:
            kind = SEVERAL_EXACT
        elif others:
            kind = DIFFERENT_SCORE
        else:
            kind = NOT_RECORDED
        findings.append(Finding(yamb_game, kind, exact, others))

    # A recorded game that fits two scoresheet games isn't certain for either.
    claims = defaultdict(int)
    for finding in findings:
        for game in finding.exact:
            claims[game.pk] += 1
    for finding in findings:
        if finding.kind == CERTAIN and claims[finding.exact[0].pk] > 1:
            finding.kind = SEVERAL_EXACT
    return findings
