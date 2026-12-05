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


def link_to_person(old_player):
    """Called when a per-game player is saved: attach it to the shared player once."""
    if old_player.person_id is None:
        old_player.person = get_or_create_person(old_player.name)
