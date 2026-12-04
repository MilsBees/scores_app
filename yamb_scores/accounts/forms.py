from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm


class LoginForm(AuthenticationForm):
    """Username + password, with "remember me" ticked by default.

    Usernames are matched without regard to capitals ("Mama" finds "mama"),
    because phones like to capitalise the first letter.
    """

    remember_me = forms.BooleanField(required=False, initial=True, label='Keep me logged in on this device')

    error_messages = {
        **AuthenticationForm.error_messages,
        'invalid_login': "That username and password don't match. Please try again.",
    }

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        user_model = get_user_model()
        field = user_model.USERNAME_FIELD
        matches = list(
            user_model.objects.filter(**{f'{field}__iexact': username}).values_list(field, flat=True)[:2]
        )
        # Only use the stored spelling when it's unambiguous.
        return matches[0] if len(matches) == 1 else username
