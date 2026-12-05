from urllib.parse import quote

from django.shortcuts import redirect
from django.urls import reverse

from .passwords import must_change_password

# Pages someone who still has to choose a new password may open anyway.
# The wedding board has its own passphrase and doesn't use these accounts.
EXEMPT_NAMESPACES = {'wedding', 'admin'}
EXEMPT_VIEWS = {'accounts:password_change', 'accounts:logout'}


class PasswordChangeRequiredMiddleware:
    """Send people with a password the owner chose to the 'choose your own password' page."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        match = request.resolver_match
        if match.namespace in EXEMPT_NAMESPACES or match.view_name in EXEMPT_VIEWS:
            return None
        if not must_change_password(request.user):
            return None
        url = reverse('accounts:password_change')
        return redirect(f'{url}?next={quote(request.get_full_path())}')
