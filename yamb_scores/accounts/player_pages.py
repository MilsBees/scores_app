"""Every game's Players pages work the same way on the shared list (shared-004b part 2).

Each game app keeps its own URLs, templates and look, and calls these from thin views.
Login is checked by the calling views (@login_required).
"""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import Player
from accounts.player_forms import PlayerNameForm
from accounts.services.player_games import games_of, remove_player


def list_page(request, template, players):
    return render(request, template, {'players': players.order_by('name')})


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
        had_login = player.user_id is not None
        if remove_player(player, remove_solo_games=request.POST.get('solo_games') == 'remove'):
            messages.success(request, f"{player.name} has been deleted.")
        else:
            text = f"{player.name} still has games, so the name stays on them."
            if had_login:
                text += " The name is no longer linked to a login."
            messages.success(request, text)
        return redirect(list_url)
    return render(request, template, {'player': player, 'games': games_of(player)})
