"""Log in and log out of the scores app (shared-004a).

Accounts are created by the owner in Django admin (see docs/ACCOUNTS.md).
"""
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST

# The wedding board shares the browser session but has its own passphrase login.
from wedding.decorators import SESSION_FLAG as WEDDING_SESSION_FLAG
from wedding.views import SESSION_MAX_AGE as WEDDING_MAX_AGE

from . import ratelimit
from .forms import LoginForm
from .passwords import clear_password_change, must_change_password

REMEMBER_ME_SECONDS = 365 * 24 * 60 * 60  # 1 year
LOCKED_MESSAGE = 'Too many wrong attempts. Please wait a few minutes and try again.'


def _safe_next(request):
    next_url = request.POST.get('next') or request.GET.get('next') or ''
    if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return next_url
    return ''


@sensitive_post_parameters('password')
@never_cache
@require_http_methods(['GET', 'POST'])
def login_view(request):
    next_url = _safe_next(request)
    if request.method == 'GET' and request.user.is_authenticated:
        return redirect(next_url or 'home:home')

    form = LoginForm(request, data=request.POST if request.method == 'POST' else None)
    error, status = None, 200
    if request.method == 'POST':
        if ratelimit.is_locked(request):
            # Don't even check the password while locked.
            form = LoginForm(request, initial={'username': request.POST.get('username', '')})
            error, status = LOCKED_MESSAGE, 429
        elif form.is_valid():
            ratelimit.clear_failures(request)
            login(request, form.get_user())
            # 0 = until the browser is closed.
            request.session.set_expiry(REMEMBER_ME_SECONDS if form.cleaned_data['remember_me'] else 0)
            return redirect(next_url or 'home:home')
        else:
            ratelimit.register_failure(request)

    return render(request, 'accounts/login.html', {'form': form, 'next': next_url, 'error': error}, status=status)


@require_POST
def logout_view(request):
    # Logging out of the scores app doesn't log you out of the wedding board.
    keep_wedding = request.session.get(WEDDING_SESSION_FLAG) is True
    expire_at_close = request.session.get_expire_at_browser_close()
    expiry_age = request.session.get_expiry_age()
    logout(request)
    if keep_wedding:
        request.session[WEDDING_SESSION_FLAG] = True
        # Never longer than the wedding login itself allows.
        request.session.set_expiry(0 if expire_at_close else min(expiry_age, WEDDING_MAX_AGE))
    return redirect('home:home')


@sensitive_post_parameters()
@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def password_change_view(request):
    """Choose your own password. Required after the owner created the account or reset the password."""
    next_url = _safe_next(request)
    required = must_change_password(request.user)
    form = PasswordChangeForm(request.user, request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        update_session_auth_hash(request, form.user)  # stay logged in
        clear_password_change(request.user)
        return redirect(next_url or 'home:home')
    return render(request, 'accounts/password_change.html', {'form': form, 'next': next_url, 'required': required})
