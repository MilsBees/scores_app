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
PART_OF_GAME = 'part_of_game'    # recorded with the same scores, plus players without a sheet
DIFFERENT_SCORE = 'different'    # recorded, but with other scores (probably before an edit)
NOT_RECORDED = 'not_recorded'    # no recorded game found
INCOMPLETE = 'incomplete'        # a sheet isn't finished; nothing to record yet


@dataclass
class Finding:
    yamb_game: YambGame
    kind: str
    exact: list = field(default_factory=list)   # recorded games with the sheet's scores
    others: list = field(default_factory=list)  # same players and time, other scores
    partial: list = field(default_factory=list)  # the sheet's scores, plus other players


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
    free_games = [(game, scores_of(game)) for game in
                  Game.objects.filter(scoresheet_game__isnull=True).prefetch_related('scores__player')]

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
        candidates = [(g, scores) for g, scores in free_games if start <= g.played_at <= end]
        findings.append(Finding(
            yamb_game, NOT_RECORDED,
            exact=[g for g, scores in candidates if scores == wanted],
            others=[g for g, scores in candidates if scores.keys() == wanted.keys() and scores != wanted],
            partial=[g for g, scores in candidates if scores != wanted and wanted.items() <= scores.items()],
        ))

    # How many scoresheet games each recorded game fits exactly. One that fits two isn't certain
    # for either, and one that fits another sheet is no suggestion for this one.
    claims = defaultdict(int)
    for finding in findings:
        for game in finding.exact:
            claims[game.pk] += 1
    for finding in findings:
        if finding.kind == INCOMPLETE:
            continue
        finding.others = [g for g in finding.others if not claims[g.pk]]
        finding.partial = [g for g in finding.partial if not claims[g.pk]]
        if len(finding.exact) == 1 and claims[finding.exact[0].pk] == 1:
            finding.kind = CERTAIN
        elif finding.exact:
            finding.kind = SEVERAL_EXACT
        elif finding.partial:
            finding.kind = PART_OF_GAME
        elif finding.others:
            finding.kind = DIFFERENT_SCORE
    return findings
