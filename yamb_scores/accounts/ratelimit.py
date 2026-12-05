"""Slow down password guessing on the login page.

Same approach as the wedding login (wedding/views.py), kept separate on purpose:
after 5 wrong attempts from one address, login is locked for 1 minute, growing to
at most 15 minutes. A correct login clears the count.
"""
import hashlib

from django.core.cache import cache

FAILURE_TTL = 15 * 60
FAILURE_LIMIT = 5
MAX_LOCK_SECONDS = 15 * 60


def _keys(request):
    ip = request.META.get('REMOTE_ADDR', 'unknown')
    prefix = 'accounts:login:' + hashlib.sha256(ip.encode('utf-8')).hexdigest()
    return f'{prefix}:failures', f'{prefix}:lock'


def is_locked(request):
    return bool(cache.get(_keys(request)[1]))


def register_failure(request):
    failure_key, lock_key = _keys(request)
    if cache.add(failure_key, 1, timeout=FAILURE_TTL):
        failures = 1
    else:
        failures = cache.get(failure_key, 0) + 1
        cache.set(failure_key, failures, timeout=FAILURE_TTL)
    if failures >= FAILURE_LIMIT:
        lock_seconds = min(60 * (2 ** ((failures - FAILURE_LIMIT) // FAILURE_LIMIT)), MAX_LOCK_SECONDS)
        cache.set(lock_key, lock_seconds, timeout=lock_seconds)


def clear_failures(request):
    cache.delete_many(_keys(request))
