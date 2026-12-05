"""Forcing people to choose their own password after the owner set one for them."""
from .models import AccountStatus


def must_change_password(user):
    if not user.is_authenticated:
        return False
    return AccountStatus.objects.filter(user=user, must_change_password=True).exists()


def require_password_change(user):
    AccountStatus.objects.update_or_create(user=user, defaults={'must_change_password': True})


def clear_password_change(user):
    AccountStatus.objects.filter(user=user).update(must_change_password=False)
