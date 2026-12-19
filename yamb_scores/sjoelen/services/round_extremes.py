"""The Round Extremes table on the statistics page: the highest and lowest single round.

A blank round counts as 0 (sjoelen-002), so while incomplete games are shown it can be the
lowest. Such a result is marked `incomplete` when every player listed for it left the round blank.
"""
ROUNDS = ('round_1', 'round_2', 'round_3')
NOTHING = {'value': None, 'display': None, 'tooltip': None, 'incomplete': False}


def round_extremes(scores):
    """{'round_1': {'highest': ..., 'lowest': ...}, ..., 'any_round': {...}} for these scores."""
    entries = {name: [] for name in ROUNDS}
    for score in scores:
        for name in ROUNDS:
            value = getattr(score, name)
            entries[name].append((value or 0, score.player.name, value is None))
    every_round = [entry for name in ROUNDS for entry in entries[name]]
    return {
        key: {'highest': _extreme(found, max), 'lowest': _extreme(found, min)}
        for key, found in [*entries.items(), ('any_round', every_round)]
    }


def _extreme(entries, pick):
    if not entries:
        return NOTHING
    value = pick(entry[0] for entry in entries)
    matching = [entry for entry in entries if entry[0] == value]
    names = list(dict.fromkeys(name for _, name, _ in matching))
    tooltip = None
    if len(names) == 1:
        display = f"{names[0]} ({value})"
    elif len(names) == 2:
        display = f"{names[0]} & {names[1]} ({value})"
    else:
        display = f"Multiple players ({value})"
        tooltip = ", ".join(names)
    incomplete = all(blank for _, _, blank in matching)
    return {'value': value, 'display': display, 'tooltip': tooltip, 'incomplete': incomplete}
