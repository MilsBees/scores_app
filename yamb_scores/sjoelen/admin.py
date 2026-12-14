from django.contrib import admin
from .models import SjoelenGame, SjoelenScore
from .services.scores import INCOMPLETE

# The old per-game player list is hidden since shared-004b part 2: players live in Accounts → Players.


@admin.register(SjoelenGame)
class SjoelenGameAdmin(admin.ModelAdmin):
    list_display = ('id', 'played_at')
    list_filter = ('played_at',)
    ordering = ('-played_at',)


class IncompleteFilter(admin.SimpleListFilter):
    """Find scores with a blank round, to fill in the missing one."""
    title = 'incomplete'
    parameter_name = 'incomplete'

    def lookups(self, request, model_admin):
        return [('yes', 'Yes'), ('no', 'No')]

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            return queryset.filter(INCOMPLETE)
        if self.value() == 'no':
            return queryset.exclude(INCOMPLETE)
        return queryset


@admin.register(SjoelenScore)
class SjoelenScoreAdmin(admin.ModelAdmin):
    list_display = ('id', 'game', 'player', 'round_1', 'round_2', 'round_3', 'final_score', 'incomplete')
    list_filter = (IncompleteFilter, 'game__played_at', 'player')
    search_fields = ('player__name',)
    ordering = ('-game_id',)

    @admin.display(boolean=True)
    def incomplete(self, score):
        return score.is_incomplete
