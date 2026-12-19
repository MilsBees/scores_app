"""Game totals and incomplete games in database queries.

The same rules as SjoelenScore.final_score and SjoelenScore.is_incomplete: a blank round
counts as 0, and a score with a blank round is incomplete.
"""
from django.db.models import F, IntegerField, Q, Value
from django.db.models.functions import Coalesce

ROUNDS = ('round_1', 'round_2', 'round_3')



def incomplete(prefix=''):
    """Scores with a blank round; `prefix` is the path to the score, e.g. 'sjoelen_scores__'."""
    return Q(**{f'{prefix}round_1__isnull': True}) | Q(**{f'{prefix}round_2__isnull': True}) | Q(
        **{f'{prefix}round_3__isnull': True})


INCOMPLETE = incomplete()


def final_score_expression(prefix=''):
    """A game's total; `prefix` is the path to the score, e.g. 'sjoelen_scores__' from a player.

    A player without any score also gets 0, so leave players who never played out of the query.
    """
    first, *others = (Coalesce(F(f'{prefix}{name}'), Value(0), output_field=IntegerField()) for name in ROUNDS)
    return sum(others, first)
