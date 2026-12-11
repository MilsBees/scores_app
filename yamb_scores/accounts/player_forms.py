"""The form behind every game's Add and Edit player pages (shared-004b part 2)."""
from django import forms

from accounts.models import Player
from accounts.services.players import normalise, tidy_name


class PlayerNameForm(forms.ModelForm):
    class Meta:
        model = Player
        fields = ['name']
        widgets = {'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Player name'})}

    def clean_name(self):
        name = normalise(self.cleaned_data.get('name'))
        if not name:
            raise forms.ValidationError("Player name is required.")
        existing = Player.objects.filter(name__iexact=name)
        if self.instance.pk:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise forms.ValidationError(f"A player with the name '{name}' already exists.")
        return tidy_name(name)
