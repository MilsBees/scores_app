"""Finding the shared player for a name (shared-004b)."""


def normalise(name):
    """Trim and collapse spaces: '  Milan  B. ' -> 'Milan B.'."""
    return ' '.join((name or '').split())


# Dutch (and a few German/French) name particles that stay lowercase inside a name:
# "Edwin van der Sar", "Anna de Jong", "Jan ter Horst" (owner's request, 2026-12-11).
TUSSENVOEGSELS = frozenset({
    'van', 'de', 'der', 'den', 'het', "'t", 'te', 'ter', 'ten', 'op', 'in', "'s",
    'aan', 'bij', 'uit', 'onder', 'over', 'voor', 'von', 'zu', 'du', 'la', 'le', 'da', 'di', 'del',
})


def _capitalise_word(word, first):
    """'sar' -> 'Sar', 'van' -> 'van' (unless it starts the name), 'jansen-van' -> 'Jansen-van'."""
    parts = word.split('-')
    for i, part in enumerate(parts):
        if part != part.lower():
            continue  # typed with a capital somewhere ('McDonald', 'Van'): leave it as typed
        if part in TUSSENVOEGSELS and not (first and i == 0):
            continue
        part = part[:1].upper() + part[1:]
        apostrophe = part.find("'", 1)  # "o'brien" -> "O'Brien" ("'t" and "'s" start with one)
        if 0 < apostrophe < len(part) - 1:
            part = part[:apostrophe + 1] + part[apostrophe + 1].upper() + part[apostrophe + 2:]
        parts[i] = part
    return '-'.join(parts)


def tidy_name(name):
    """How a new or edited player name is saved: spaces tidied, first letters capitalised.

    Only words typed all in lowercase are changed, and name particles like 'van der' stay
    lowercase unless they start the name: 'edwin van der sar' -> 'Edwin van der Sar'.
    Anything typed with a capital is kept exactly as typed.
    """
    words = normalise(name).split(' ')
    return ' '.join(_capitalise_word(w, i == 0) for i, w in enumerate(words) if w)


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

    New names are tidied like on the Players page (`tidy_name`): '  guus  ' -> 'Guus',
    'edwin van der sar' -> 'Edwin van der Sar'.
    Used by the "New player name" box in the game forms (shared-004b part 3).
    """
    from accounts.models import Player

    clean = normalise(name)
    if not clean:
        raise ValueError("Player name is required")
    return Player.objects.filter(name__iexact=clean).first() or Player.objects.create(name=tidy_name(clean))


def link_to_person(old_player):
    """Called when a per-game player is saved: attach it to the shared player once."""
    if old_player.person_id is None:
        old_player.person = get_or_create_person(old_player.name)
