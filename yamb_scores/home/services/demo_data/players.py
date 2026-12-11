"""The made-up players, including a few tricky names worth seeing on the pages."""
from datetime import datetime, time, timedelta

from django.utils import timezone

from accounts.models import Player

DAYS_BACK = 120  # about four months of games

# name -> skill from 0 (beginner) to 1 (strong). Skill only nudges the random scores.
SKILL = {
    'Jan de Vries': 0.8,
    'Jan de Vries Jr.': 0.6,   # look-alike
    'Jaap de Vries': 0.4,      # look-alike
    'Anna Bakker': 0.7,
    'Femke Jansen': 0.3,       # plays only now and then (fewer than 5 games per game type)
    'Sanne Visser': 0.55,
    'Pieter Smit': 0.45,
    'Lotte Mulder': 0.65,
    'Guest Sam': 0.5,          # a guest who played exactly one game (Sjoelen)
}

YAMB_PLAYERS = ['Jan de Vries', 'Jaap de Vries', 'Anna Bakker', 'Sanne Visser', 'Pieter Smit', 'Lotte Mulder']
SQUASH_REGULARS = ['Jan de Vries', 'Jan de Vries Jr.', 'Pieter Smit', 'Sanne Visser']
SJOELEN_PLAYERS = ['Jan de Vries', 'Jaap de Vries', 'Anna Bakker', 'Lotte Mulder', 'Sanne Visser']
OCCASIONAL = 'Femke Jansen'  # turns up now and then in Squash and Sjoelen
GUEST = 'Guest Sam'


def create_players():
    """name -> new accounts.Player, none of them linked to a login account."""
    return {name: Player.objects.create(name=name) for name in SKILL}


def moment(days_ago, hour, minute=0):
    """An aware datetime `days_ago` days before today, at the given local time."""
    day = timezone.localdate() - timedelta(days=days_ago)
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


def game_days(rng, count):
    """`count` different past days over the last DAYS_BACK days, oldest first, never today or later."""
    return [DAYS_BACK] + sorted(rng.sample(range(1, DAYS_BACK), count - 1), reverse=True)
