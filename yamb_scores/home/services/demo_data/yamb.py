"""Demo Yamb games: full scoresheets (plus their quick scores) and quick-only games.

The row maths follows the scoresheet page (yamb/static/yamb/js/scoresheet.js) and the rules page.
"""
from yamb.models import Game, Score, YambGame, YambScoresheet

from .players import SKILL, YAMB_PLAYERS, game_days, moment

COLUMNS = ['down', 'up', 'l', 's']
NUMBER_ROWS = {'1': 10, '2': 20, '3': 30, '4': 40, '5': 50, '6': 60}  # points per die over/under 12
FIXED_ROWS = {'fh': (40, 0.45), 'c': (60, 0.25), 's': (80, 0.1), 'p': (100, 0.03)}  # value, base chance
# Tuned with the owner: a typical average is 500-600; over 600 is really good, 500 not so good.
GAMES = 38  # every other one also has full scoresheets


def scoresheet_values(rng, skill):
    """All cells and row totals of one filled-in scoresheet, plus its final score."""
    values = {}
    for row, per_die in NUMBER_ROWS.items():
        cells = [rng.choices(range(6), weights=[0, 0.3, 5, 14, 3 + 3 * skill, 0.3 + 0.7 * skill])[0] for _ in COLUMNS]
        values.update({f'row_{row}_{col}': n for col, n in zip(COLUMNS, cells)})
        values[f'row_{row}_total'] = (sum(cells) - 12) * per_die

    highs = [rng.randint(20, 30) for _ in COLUMNS]
    lows = [min(high - 1, rng.randint(14, 24 + round(4 * skill))) for high in highs]
    bonus = sum(30 for high, low in zip(highs, lows) if high + low >= 50)
    values.update({f'row_h_{col}': n for col, n in zip(COLUMNS, highs)})
    values.update({f'row_l_{col}': n for col, n in zip(COLUMNS, lows)})
    values['row_h_total'] = sum(highs) + bonus
    values['row_l_total'] = sum(lows)

    for row, (points, chance) in FIXED_ROWS.items():
        cells = [points if rng.random() < chance + 0.25 * skill else 0 for _ in COLUMNS]
        values.update({f'row_{row}_{col}': n for col, n in zip(COLUMNS, cells)})
        values[f'row_{row}_total'] = sum(cells)

    values['final_score'] = sum(v for k, v in values.items() if k.endswith('_total'))
    return values


def _quick_game(when, scores):
    game = Game.objects.create(notes='Demo data')
    Game.objects.filter(pk=game.pk).update(played_at=when)
    Score.objects.bulk_create([Score(game=game, player=p, score=s) for p, s in scores])
    return game


def create_yamb_games(rng, people):
    days = game_days(rng, GAMES)
    sheet_days = set(days[::2])
    for day in days:
        when = moment(day, rng.randint(19, 21), rng.choice([0, 15, 30, 45]))
        names = rng.sample(YAMB_PLAYERS, rng.randint(2, 4))
        sheets = [(people[n], scoresheet_values(rng, SKILL[n])) for n in names]
        # Every game is on the leaderboard; half of them also have a scoresheet, linked to it the
        # way the app saves one since yamb-002.
        recorded = _quick_game(when, [(p, values['final_score']) for p, values in sheets])
        if day in sheet_days:
            game = YambGame.objects.create(recorded_game=recorded, auto_record=True)
            YambGame.objects.filter(pk=game.pk).update(created_at=when, updated_at=when)
            YambScoresheet.objects.bulk_create(
                [YambScoresheet(game=game, player=p, **values) for p, values in sheets]
            )
            YambScoresheet.objects.filter(game=game).update(created_at=when, updated_at=when)
    return {'yamb_games': len(days), 'yamb_scoresheets': len(sheet_days)}
