from django import forms
from django.forms import inlineformset_factory
from accounts.player_picker import PlayerPickerField, PlayerPickerMixin

from .models import SjoelenGame, SjoelenScore


class SjoelenGameForm(forms.ModelForm):
    """Form for creating a Sjoelen game"""
    class Meta:
        model = SjoelenGame
        fields = []


class SjoelenScoreForm(PlayerPickerMixin, forms.ModelForm):
    """Form for entering scores for a player in a game"""
    player = PlayerPickerField(required=False, label="Player")

    class Meta:
        model = SjoelenScore
        fields = ['round_1', 'round_2', 'round_3']
        widgets = {
            'round_1': forms.TextInput(attrs={'class': 'score-input', 'inputmode': 'numeric', 'style': 'width: 100%; padding: 0.25rem; border: 1px solid #ddd; border-radius: 4px; font-size: 0.9rem;'}),
            'round_2': forms.TextInput(attrs={'class': 'score-input', 'inputmode': 'numeric', 'style': 'width: 100%; padding: 0.25rem; border: 1px solid #ddd; border-radius: 4px; font-size: 0.9rem;'}),
            'round_3': forms.TextInput(attrs={'class': 'score-input', 'inputmode': 'numeric', 'style': 'width: 100%; padding: 0.25rem; border: 1px solid #ddd; border-radius: 4px; font-size: 0.9rem;'}),
        }

    def clean(self):
        """Validate only if form has data and is not marked for deletion"""
        cleaned_data = super().clean()
        
        # Skip validation if marked for deletion
        if cleaned_data.get('DELETE'):
            return cleaned_data
        
        # Check if form has any data
        player = cleaned_data.get('player')
        rounds = ('round_1', 'round_2', 'round_3')
        has_any_score = any(cleaned_data.get(name) is not None for name in rounds)  # 0 is a score too
        
        # Only validate if the form has data
        if has_any_score or player:
            if not player:
                self.add_error('player', 'Player is required')
            elif not has_any_score and not any(name in self.errors for name in rounds):
                # One or two blank rounds is an incomplete game; no rounds at all is a mistake
                self.add_error(None, f'Fill in at least one round for {player}.')
        
        return cleaned_data

    def save(self, commit=True):
        score = super().save(commit=False)
        score.player = self.cleaned_data.get('player')
        if commit:
            score.save()
        return score


SjoelenScoreFormSet = inlineformset_factory(
    SjoelenGame,
    SjoelenScore,
    form=SjoelenScoreForm,
    fields=('round_1', 'round_2', 'round_3'),
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True,
)
