"""Merge the per-game player lists into the shared accounts.Player list (shared-004b).

Run through `python manage.py merge_players` (dry run) and `--apply`.
Only player records are touched: games and scores are never changed.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from django.apps import apps
from django.db import transaction

from .players import name_key, normalise

# (label shown in the report, model) for every per-game player list.
OLD_PLAYER_MODELS = [
    ('Yamb', 'yamb.Player'),
    ('Squash', 'squash.SquashPlayer'),
    ('Sjoelen', 'sjoelen.SjoelenPlayer'),
]
NEAR_MATCH_RATIO = 0.8


@dataclass
class Group:
    key: str
    person: object = None          # existing shared player, if any
    members: list = field(default_factory=list)  # (app label, old player)

    @property
    def name(self):
        if self.person is not None:
            return self.person.name
        spellings = Counter(normalise(p.name) for _, p in self.members)
        return spellings.most_common(1)[0][0]

    @property
    def unlinked(self):
        return [(app, p) for app, p in self.members if p.person_id is None]

    def same_game_records(self):
        """Per game, the records that would become one person (only when there are 2+)."""
        by_app = defaultdict(list)
        for app, p in self.members:
            by_app[app].append(p.name)
        return {app: names for app, names in by_app.items() if len(names) > 1}


@dataclass
class MergePlan:
    groups: list
    near_matches: list   # pairs of names that stay separate but look alike
    mismatched: list     # (app, old player) linked to a person with a different name


def build_plan():
    Player = apps.get_model('accounts', 'Player')
    groups = {}
    for person in Player.objects.all():
        groups[name_key(person.name)] = Group(key=name_key(person.name), person=person)

    mismatched = []
    for app_label, model_path in OLD_PLAYER_MODELS:
        for old in apps.get_model(model_path).objects.select_related('person').order_by('name'):
            if old.person_id is not None:
                key = name_key(old.person.name)
                if key != name_key(old.name):
                    mismatched.append((app_label, old))
            else:
                key = name_key(old.name)
            groups.setdefault(key, Group(key=key)).members.append((app_label, old))

    ordered = sorted(groups.values(), key=lambda g: g.key)
    return MergePlan(groups=ordered, near_matches=_near_matches(ordered), mismatched=mismatched)


def _near_matches(groups):
    """Pairs of names that look alike, while there's still something to merge for one of them."""
    pairs = []
    keys = [g.key for g in groups]
    names = {g.key: g.name for g in groups}
    pending = {g.key for g in groups if g.unlinked}
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if a not in pending and b not in pending:
                continue
            same_first_word = a.split(' ')[0] == b.split(' ')[0]
            if same_first_word or SequenceMatcher(None, a, b).ratio() >= NEAR_MATCH_RATIO:
                pairs.append((names[a], names[b]))
    return pairs


@transaction.atomic
def apply_plan(plan):
    """Create the missing shared players and link every unlinked per-game player. Safe to re-run."""
    Player = apps.get_model('accounts', 'Player')
    created = linked = 0
    for group in plan.groups:
        if not group.unlinked:
            continue
        person = group.person
        if person is None:
            person = Player.objects.create(name=group.name)
            created += 1
        for _, old in group.unlinked:
            type(old).objects.filter(pk=old.pk).update(person=person)
            linked += 1
    return created, linked


def format_report(plan):
    lines = []
    per_app = defaultdict(int)
    to_create = to_link = 0
    for group in plan.groups:
        for app, _ in group.members:
            per_app[app] += 1
        if not group.unlinked:
            continue
        to_link += len(group.unlinked)
        status = 'existing' if group.person else 'NEW'
        if group.person is None:
            to_create += 1
        found = ', '.join(f'{app}: "{p.name}"' for app, p in group.unlinked)
        lines.append(f'  {group.name}  ({status})  <-  {found}')

    header = ['Per-game player records: ' + ', '.join(f'{app} {per_app[app]}' for app, _ in OLD_PLAYER_MODELS)]
    if not lines:
        header.append('Nothing to do: every per-game player is already linked to a shared player.')
    else:
        header.append(f'Will create {to_create} shared player(s) and link {to_link} per-game record(s):')
    out = header + lines
    doubles = [(g, g.same_game_records()) for g in plan.groups if g.unlinked and g.same_game_records()]
    if doubles:
        out.append('')
        out.append('WARNING: these names exist more than once in the SAME game and would become ONE person.')
        out.append('If they are different people, rename one of them in admin before running --apply:')
        for group, per_app in doubles:
            for app, names in per_app.items():
                out.append(f'  {group.name}  <-  {app}: ' + ', '.join(f'"{n}"' for n in names))
    if plan.near_matches:
        out.append('')
        out.append('Check these look-alike names. They will stay SEPARATE people unless you rename one in admin first:')
        out += [f'  "{a}"  /  "{b}"' for a, b in plan.near_matches]
    if plan.mismatched:
        out.append('')
        out.append('Renamed after linking. These records are still linked to the shared player shown. If that is the wrong')
        out.append('person, open the record in that game\'s player list in admin and choose the right one under "Person"')
        out.append('(see docs/ACCOUNTS.md):')
        out += [f'  {app}: "{p.name}"  ->  shared player "{p.person.name}"' for app, p in plan.mismatched]
    return '\n'.join(out)
