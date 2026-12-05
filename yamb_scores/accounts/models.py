from django.conf import settings
from django.db import models


class AccountStatus(models.Model):
    """Per-user flags for the scores app. No row means nothing is required."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='account_status'
    )
    must_change_password = models.BooleanField(
        'Must choose a new password at next login',
        default=False,
        help_text='Set automatically when you create the account or reset its password in admin.',
    )

    class Meta:
        verbose_name = 'login status'
        verbose_name_plural = 'login status'

    def __str__(self):
        return f'Login status of {self.user}'
