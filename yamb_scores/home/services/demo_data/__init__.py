"""Made-up players and games for a local database (shared-009).

Only for a developer's own laptop: `load()` first checks `refusal_reason()`, then writes
everything in one transaction, so a refusal or a failure halfway leaves nothing behind.
"""
import random

from django.conf import settings
from django.db import transaction

from accounts.models import Player
from sjoelen.models import SjoelenGame
from squash.models import SquashMatch, SquashSession
from yamb.models import Game, YambGame

from . import players, sjoelen, squash, yamb

SEED = 2009  # fixed, so every run makes exactly the same data

# Any of these means the database holds real data, so demo data must not be mixed in.
EXISTING_DATA = [
    ('players', Player),
    ('Yamb games', Game),
    ('Yamb scoresheets', YambGame),
    ('Squash sessions', SquashSession),
    ('Squash matches', SquashMatch),
    ('Sjoelen games', SjoelenGame),
]


def refusal_reason():
    """Why the demo data must not be loaded here, or None when it is safe."""
    if not settings.DEBUG:
        return (
            'DEBUG is off, so this looks like a live server. Demo data is only for a local '
            'database: set DEBUG=True in yamb_scores/.env on your own computer.'
        )
    found = [label for label, model in EXISTING_DATA if model.objects.exists()]
    if found:
        return (
            f'This database already has {", ".join(found)}. Demo data only goes into an '
            'empty database, so it never mixes with real players or games. See docs/LOCAL_DEMO_DATA.md '
            'for how to start a fresh one.'
        )
    return None


class Refused(Exception):
    """Raised by load() when the database is not a safe place for demo data."""


@transaction.atomic
def load():
    """Check it's safe, then create the demo players and games. Returns counts for the summary line.

    The check runs inside the same transaction as the writes, so the two stay together.
    """
    reason = refusal_reason()
    if reason:
        raise Refused(reason)
    rng = random.Random(SEED)
    people = players.create_players()
    return {
        'players': len(people),
        **yamb.create_yamb_games(rng, people),
        **squash.create_squash_games(rng, people),
        **sjoelen.create_sjoelen_games(rng, people),
    }
