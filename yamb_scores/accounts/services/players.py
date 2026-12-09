"""Finding the shared player for a name (shared-004b)."""


def normalise(name):
    """Trim and collapse spaces: '  Milan  B. ' -> 'Milan B.'."""
    return ' '.join((name or '').split())


def name_key(name):
    """What makes two names 'the same person': spaces and capitals don't matter."""
    return normalise(name).casefold()


def get_or_create_person(name):
    from accounts.models import Player

    clean = normalise(name)
    person = Player.objects.filter(name__iexact=clean).first()
    return person or Player.objects.create(name=clean)


def find_or_add_player(name):
    """The player with this name (spaces and capitals don't matter), or a new one.

    New names are tidied and capitalised like on the Players page: '  guus  ' -> 'Guus'.
    Used by the "New player name" box in the game forms (shared-004b part 3).
    """
    from accounts.models import Player

    clean = normalise(name)
    if not clean:
        raise ValueError("Player name is required")
    return Player.objects.filter(name__iexact=clean).first() or Player.objects.create(name=clean.title())


def link_to_person(old_player):
    """Called when a per-game player is saved: attach it to the shared player once."""
    if old_player.person_id is None:
        old_player.person = get_or_create_person(old_player.name)
