"""Keep a scoresheet game and its recorded game (the leaderboard result) in step (yamb-002).

The recorded game (`Game` + `Score`) stays the one truth for the leaderboard and statistics.
A scoresheet game (`YambGame`) points at it through `recorded_game`.
"""
from django.db import transaction

from yamb.models import Game, Score

# What sync_recorded_game did, for the message the user sees.
RECORDED = 'recorded'          # a new recorded game was made
UPDATED = 'updated'            # the recorded scores changed
UNCHANGED = 'unchanged'        # already in step
INCOMPLETE = 'incomplete'      # a sheet isn't finished, so nothing was recorded or changed
NOT_LINKED = 'not_linked'      # an old scoresheet game: never recorded by the app itself


def is_complete(sheets):
    return bool(sheets) and all(sheet.final_score is not None for sheet in sheets)


@transaction.atomic
def sync_recorded_game(yamb_game, replaced_player_id=None, force=False):
    """Make the recorded game match the sheets; return one of the statuses above.

    `replaced_player_id`: the player a sheet belonged to before an edit changed it, so their
    score moves to the new player. Scores of players without a sheet are otherwise left alone:
    someone may have chosen to keep them when deleting a sheet.
    `force`: record an old, unlinked scoresheet game too (the owner's command does this).
    """
    sheets = list(yamb_game.yamb_scoresheets.all())
    if not yamb_game.recorded_game_id and not (yamb_game.auto_record or force):
        return NOT_LINKED
    sheet_players = {sheet.player_id for sheet in sheets}
    moved = False
    if yamb_game.recorded_game_id and replaced_player_id and replaced_player_id not in sheet_players:
        # Even with an unfinished sheet: later syncs no longer know who was replaced.
        moved = yamb_game.recorded_game.scores.filter(player_id=replaced_player_id).delete()[0] > 0
    if not is_complete(sheets):
        return UPDATED if moved else INCOMPLETE

    if not yamb_game.recorded_game_id:
        game = Game.objects.create()
        Score.objects.bulk_create(
            [Score(game=game, player_id=sheet.player_id, score=sheet.final_score) for sheet in sheets]
        )
        yamb_game.recorded_game = game
        yamb_game.save(update_fields=['recorded_game'])
        return RECORDED

    game = yamb_game.recorded_game
    changed = moved
    existing = {score.player_id: score for score in game.scores.all()}
    for sheet in sheets:
        score = existing.get(sheet.player_id)
        if score is None:
            Score.objects.create(game=game, player_id=sheet.player_id, score=sheet.final_score)
            changed = True
        elif score.score != sheet.final_score:
            score.score = sheet.final_score
            score.save(update_fields=['score'])
            changed = True
    return UPDATED if changed else UNCHANGED


@transaction.atomic
def delete_scoresheet(sheet, remove_recorded_score):
    """Delete one sheet; return True when its scoresheet game went too (it was the last sheet).

    With `remove_recorded_score`, the player's score leaves the recorded game as well, and a
    recorded game left without scores is deleted. A game that wasn't recorded yet is recorded now
    if every sheet that's left is complete.
    """
    yamb_game = sheet.game
    game = yamb_game.recorded_game
    if remove_recorded_score and game is not None:
        game.scores.filter(player_id=sheet.player_id).delete()
        if not game.scores.exists():
            game.delete()  # clears the link (SET_NULL)
            yamb_game.refresh_from_db()
    sheet.delete()
    if not yamb_game.yamb_scoresheets.exists():
        yamb_game.delete()
        return True
    if game is None:
        # The deleted sheet may have been the only unfinished one: then the game can be recorded now.
        sync_recorded_game(yamb_game)
    return False
