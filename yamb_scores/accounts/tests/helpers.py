"""Test helper: log the test client in as an ordinary (non-staff) user."""
from django.contrib.auth import get_user_model


def log_in(client, username="tester"):
    user, _ = get_user_model().objects.get_or_create(username=username)
    client.force_login(user)
    return user
