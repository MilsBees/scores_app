from django.conf import settings
from django.db import models
from django.db.models.functions import Lower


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


class Player(models.Model):
    """One person who plays games (shared-004b). Games belong to players, not to accounts.

    A player can be a guest without a login account. Deleting an account keeps the
    player and all their games; the link is simply cleared.
    """

    name = models.CharField(max_length=100)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='player',
        verbose_name='Login account',
        help_text='Optional. The login account this person uses. Guests have none.',
    )

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name='accounts_player_name_ci_unique'),
        ]

    def __str__(self):
        return self.name
