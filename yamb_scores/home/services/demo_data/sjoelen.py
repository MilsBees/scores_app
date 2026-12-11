"""Demo Sjoelen games: 2 to 5 players, three rounds each, and a few blank rounds."""
from sjoelen.models import SjoelenGame, SjoelenScore

from .players import GUEST, OCCASIONAL, SJOELEN_PLAYERS, SKILL, game_days, moment

GAMES = 30
MAX_ROUND = 148  # the highest score one round of sjoelen can give


def round_score(rng, skill):
    return max(0, min(MAX_ROUND, round(rng.gauss(55 + 55 * skill, 14))))


def create_sjoelen_games(rng, people):
    days = game_days(rng, GAMES)
    guest_game = GAMES // 2
    for number, day in enumerate(days):
        names = rng.sample(SJOELEN_PLAYERS, rng.randint(2, 4))
        if number == guest_game:
            names.append(GUEST)
        if number % 7 == 2:
            names.append(OCCASIONAL)
        game = SjoelenGame.objects.create()
        SjoelenGame.objects.filter(pk=game.pk).update(played_at=moment(day, rng.randint(14, 21)))
        scores = []
        for i, name in enumerate(names):
            rounds = [round_score(rng, SKILL[name]) for _ in range(3)]
            if number % 8 == 1 and i == 0:  # a round that was never filled in
                rounds[2] = None
            scores.append(SjoelenScore(game=game, player=people[name], round_1=rounds[0],
                                       round_2=rounds[1], round_3=rounds[2]))
        SjoelenScore.objects.bulk_create(scores)
    return {'sjoelen_games': len(days)}
