"""Every game's Players pages work the same way on the shared list (shared-004b part 2).

Each game app keeps its own URLs, templates and look, and calls these from thin views.
Login is checked by the calling views (@login_required).
"""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import Player
from accounts.player_forms import PlayerNameForm
from accounts.services.player_games import games_of, remove_player


def list_page(request, template):
    """Everyone, on every game's Players page (owner's choice, 2026-12-09), like the dropdowns."""
    return render(request, template, {'players': Player.objects.order_by('name')})


def new_page(request, template, list_url):
    form = PlayerNameForm(request.POST if request.method == 'POST' else None)
    if form.is_bound and form.is_valid():
        form.save()
        return redirect(list_url)
    return render(request, template, {'form': form})


def edit_page(request, pk, template, list_url):
    player = get_object_or_404(Player, pk=pk)
    old_name = player.name
    form = PlayerNameForm(request.POST if request.method == 'POST' else None, instance=player)
    if form.is_bound and form.is_valid():
        form.save()
        if player.name != old_name:
            messages.success(request, f"{old_name} is now called {player.name} in every game.")
        return redirect(list_url)
    return render(request, template, {'form': form, 'player': Player.objects.get(pk=pk)})


def delete_page(request, pk, template, list_url):
    player = get_object_or_404(Player, pk=pk)
    if request.method == 'POST':
        has_login = player.user_id is not None
        remove_solo = request.POST.get('solo_games') == 'remove'
        solo_removed = remove_solo and bool(games_of(player).solo)
        if remove_player(player, remove_solo_games=remove_solo):
            messages.success(request, f"{player.name} has been deleted.")
        else:
            messages.success(request, _name_stays_message(player.name, has_login, solo_removed))
        return redirect(list_url)
    return render(request, template, {'player': player, 'games': games_of(player)})


def _name_stays_message(name, has_login, solo_removed):
    """What happened when the name could not be removed (a login account, or games left)."""
    reason = f"{name} has a login account" if has_login else "the name is still on games"
    if solo_removed:
        return (f"The games where {name} was the only player were removed. "
                f"{name} stays in the player list, because {reason}.")
    return f"{name} can't be removed, because {reason}. Nothing has changed."
