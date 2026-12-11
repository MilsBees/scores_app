"""Demo Squash: weekly sessions with 11- and 21-point matches, a few unfinished and close sets."""
from datetime import timedelta
from itertools import combinations

from django.utils import timezone

from squash.models import SquashMatch, SquashSession, SquashSet

from .players import DAYS_BACK, OCCASIONAL, SKILL, SQUASH_REGULARS

SESSION_EVERY_DAYS = 7


def set_score(rng, target, p1_wins, unfinished=False):
    """Points for one set. Unfinished: play stopped before anyone reached the target with a 2-point lead."""
    if unfinished:
        a, b = rng.randint(target // 2, target - 1), rng.randint(target // 2, target - 1)
        return a, b
    if rng.random() < 0.2:  # close set, won by two after deuce
        loser = target - 1 + rng.randint(0, 3)
        winner = loser + 2
    else:
        winner, loser = target, rng.randint(0, target - 2)
    return (winner, loser) if p1_wins else (loser, winner)


def _play_match(rng, session, p1_name, p2_name, set_type, people, last_of_session):
    match = SquashMatch.objects.create(
        session=session, player_1=people[p1_name], player_2=people[p2_name],
        date_played=session.date_played, set_type=set_type,
    )
    chance_p1 = 0.5 + (SKILL[p1_name] - SKILL[p2_name]) * 0.6
    set_count = rng.randint(2, 4)
    for number in range(1, set_count + 1):
        unfinished = last_of_session and number == set_count  # ran out of court time
        p1_points, p2_points = set_score(rng, int(set_type), rng.random() < chance_p1, unfinished)
        SquashSet.objects.create(
            match=match, set_number=number, player_1_points=p1_points, player_2_points=p2_points,
        )


def create_squash_games(rng, people):
    today = timezone.localdate()
    sessions = matches = 0
    for number, days_ago in enumerate(range(DAYS_BACK, 0, -SESSION_EVERY_DAYS)):
        day = today - timedelta(days=max(1, days_ago - rng.randint(0, 2)))  # never today or later
        session = SquashSession.objects.create(date_played=day)
        names = rng.sample(SQUASH_REGULARS, rng.randint(2, 4))
        if number % 6 == 3:
            names.append(OCCASIONAL)
        set_type = SquashMatch.SetType.TWENTY_ONE if number % 4 == 1 else SquashMatch.SetType.ELEVEN
        pairs = list(combinations(names, 2))
        while len(pairs) < 3:  # two players play a few matches against each other
            pairs.append(pairs[0][::-1])
        rng.shuffle(pairs)
        pairs = pairs[:5]
        for i, (p1, p2) in enumerate(pairs):
            _play_match(rng, session, p1, p2, set_type, people, last_of_session=(i == len(pairs) - 1 and number % 3 == 0))
        sessions += 1
        matches += len(pairs)
    return {'squash_sessions': sessions, 'squash_matches': matches}
