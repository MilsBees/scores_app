"""The player dropdown in every new-game form (shared-004b part 3, owner's choices of 2026-12-09
and 2026-12-11).

The list starts with the logged-in person (if their login is linked), then the people who played
*this* game in the last 6 months, A to Z. Everyone else goes into an "Other players" group at the
end. The last option, "Add a new player", comes with a "New player name" box: that player is
created when the form is posted.

`accounts/js/player_picker.js` hides this <select> and draws its own list from it: "Other players"
stays out of sight until "Show more players" is chosen, and "Add a new player" swaps the dropdown
for a text field. The <select> stays the real form field, so the posted data is the same either way.

The server always accepts any existing player, so without JavaScript nobody gets stuck.
Each game app decides who is "recent" (its own services/players.py) and its views pass the result
in through `players=`; this module only knows about the shared player.
"""
from dataclasses import dataclass, field
from datetime import timedelta
from functools import wraps

from django import forms
from django.db import transaction
from django.utils import timezone
from django.utils.html import format_html

from accounts.models import Player
from accounts.services.players import find_or_add_player, normalise

NEW_PLAYER = 'new'
MAX_NAME_LENGTH = Player._meta.get_field('name').max_length
RECENT = timedelta(days=183)  # "the last 6 months"
OTHER_PLAYERS = 'Other players'
NEW_PLAYER_LABEL = 'Add a new player…'


def recent_since():
    """The moment from which a game counts as recent."""
    return timezone.now() - RECENT


@dataclass
class PlayerChoices:
    me: Player = None
    recent: list = field(default_factory=list)
    others: list = field(default_factory=list)

    def as_choices(self):
        choices = [('', '-- Select a player --')]
        choices += [(p.pk, p.name) for p in ([self.me] if self.me else []) + self.recent]
        if self.others:
            choices.append((OTHER_PLAYERS, [(p.pk, p.name) for p in self.others]))
        choices.append((NEW_PLAYER, NEW_PLAYER_LABEL))
        return choices


def player_choices(user, recent):
    """Sort everyone for the dropdown. `recent` is a Player queryset from the game app.

    If nobody played the game recently, everyone is shown (nothing to fold away).
    """
    everyone = list(Player.objects.order_by('name'))
    user_pk = user.pk if user is not None and user.is_authenticated else None
    me = next((p for p in everyone if user_pk and p.user_id == user_pk), None)
    rest = [p for p in everyone if p != me]
    recent_ids = set(recent.values_list('pk', flat=True))
    if not recent_ids:
        return PlayerChoices(me=me, recent=rest)
    return PlayerChoices(
        me=me,
        recent=[p for p in rest if p.pk in recent_ids],
        others=[p for p in rest if p.pk not in recent_ids],
    )


class PlayerPickerSelect(forms.Select):
    """A normal <select> plus a "New player name" box named `<name>_new`."""

    def __init__(self, attrs=None):
        super().__init__({'data-player-picker': '', **(attrs or {})})

    def value_from_datadict(self, data, files, name):
        choice = data.get(name)
        new_name = data.get(f'{name}_new', '')
        if _row_is_removed(data, files, name):
            return '' if choice == NEW_PLAYER else choice  # a removed row adds nobody
        if choice == NEW_PLAYER or (not choice and normalise(new_name)):
            return (NEW_PLAYER, new_name)
        return choice

    def format_value(self, value):
        if isinstance(value, tuple):
            return [NEW_PLAYER]
        return super().format_value(value)

    def render(self, name, value, attrs=None, renderer=None):
        select = super().render(name, value, attrs, renderer)
        box_id = f"{(attrs or {}).get('id') or self.attrs.get('id') or 'id_' + name}_new"
        typed = value[1] if isinstance(value, tuple) else ''
        return select + format_html(
            '<span class="new-player-name" data-for="{}"> <label for="{}">New player name:</label> '
            '<input type="text" name="{}_new" id="{}" value="{}" maxlength="{}" autocomplete="off"></span>',
            name, box_id, name, box_id, typed, MAX_NAME_LENGTH,
        )


def _row_is_removed(data, files, name):
    """In a formset, the row's Remove/Delete box (`<prefix>-DELETE`) is ticked."""
    prefix, _, _ = name.rpartition('-')
    return bool(prefix) and forms.CheckboxInput().value_from_datadict(data, files, f'{prefix}-DELETE')


class PlayerPickerField(forms.ModelChoiceField):
    """Pick a shared player, or type a new name (created when the form is cleaned)."""

    widget = PlayerPickerSelect

    def __init__(self, **kwargs):
        kwargs.setdefault('queryset', Player.objects.order_by('name'))
        super().__init__(**kwargs)

    def to_python(self, value):
        if isinstance(value, tuple):
            if not normalise(value[1]):
                raise forms.ValidationError("Type the new player's name, or pick someone from the list.")
            if len(normalise(value[1])) > MAX_NAME_LENGTH:
                raise forms.ValidationError(f"A name can be at most {MAX_NAME_LENGTH} characters.")
            return find_or_add_player(value[1])
        return super().to_python(value)


def keep_new_players_only_if_saved(view):
    """For views with player dropdowns: a new name becomes a player while the form is checked.

    If the view then does not save (it shows the form again instead of redirecting), that new
    player is undone, so a refused game never leaves a stray name in the Players lists.
    """
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        with transaction.atomic():
            response = view(request, *args, **kwargs)
            if not 300 <= response.status_code < 400:
                transaction.set_rollback(True)
        return response
    return wrapper


class PlayerPickerMixin:
    """For game forms with PlayerPickerFields: pass `players=player_choices(...)` from the view."""

    def __init__(self, *args, players=None, **kwargs):
        super().__init__(*args, **kwargs)
        choices = (players or player_choices(None, Player.objects.none())).as_choices()
        for form_field in self.fields.values():
            if isinstance(form_field, PlayerPickerField):
                form_field.widget.choices = choices
