"""Squash scoring rules. Plain functions with no Django imports, so models and tests can use them.

This lives outside services/ on purpose: models.py imports it, and importing from
services/ would be circular (services/stats.py imports the models).
"""

MIN_WINNING_MARGIN = 2


def is_set_finished(player_1_points: int, player_2_points: int, target: int) -> bool:
    """A set is finished when someone reached the target (11 or 21) with a lead of at least 2 points.

    11-9, 12-10 and 21-15 are finished. 11-10, 11-11, 22-22 and 8-5 are not.
    """
    high = max(player_1_points, player_2_points)
    low = min(player_1_points, player_2_points)
    return high >= target and high - low >= MIN_WINNING_MARGIN
