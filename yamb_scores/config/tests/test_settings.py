"""Production settings (shared-007).

Settings are read once at start-up, so each case starts a fresh Python process with
its own environment variables. Variables set here override yamb_scores/.env.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase

PROJECT_DIR = Path(__file__).resolve().parents[2]  # yamb_scores/

PRINT_SETTINGS = """
import json, django
django.setup()
from django.conf import settings as s
print(json.dumps({
    "SESSION_COOKIE_SECURE": s.SESSION_COOKIE_SECURE,
    "CSRF_COOKIE_SECURE": s.CSRF_COOKIE_SECURE,
    "SECURE_HSTS_SECONDS": s.SECURE_HSTS_SECONDS,
    "SECURE_PROXY_SSL_HEADER": s.SECURE_PROXY_SSL_HEADER,
    "SECURE_SSL_REDIRECT": s.SECURE_SSL_REDIRECT,
}))
"""

REAL_LOOKING_KEY = "test-only-" + "x" * 50


def run_with_env(code, **env):
    # Optional settings are removed from the environment, so a developer's own environment
    # can't change what these tests see. (These tests assume yamb_scores/.env doesn't set them.)
    inherited = {k: v for k, v in os.environ.items() if k not in ("HTTPS_ONLY", "SECURE_HSTS_SECONDS")}
    full_env = {**inherited, "DJANGO_SETTINGS_MODULE": "config.settings", **env}
    return subprocess.run(
        [sys.executable, "-c", code], cwd=PROJECT_DIR, env=full_env, capture_output=True, text=True, timeout=60
    )


class SecretKeyTests(SimpleTestCase):
    def test_production_refuses_to_start_without_secret_key(self):
        result = run_with_env(PRINT_SETTINGS, DEBUG="False", SECRET_KEY="")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SECRET_KEY must be set", result.stderr)

    def test_production_refuses_the_insecure_development_key(self):
        result = run_with_env(PRINT_SETTINGS, DEBUG="False", SECRET_KEY="django-insecure-dev-key-change-in-production")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SECRET_KEY must be set", result.stderr)

    def test_local_development_works_without_secret_key(self):
        result = run_with_env(PRINT_SETTINGS, DEBUG="True", SECRET_KEY="")
        self.assertEqual(result.returncode, 0, result.stderr)


class HttpsSettingsTests(SimpleTestCase):
    def settings_for(self, **env):
        result = run_with_env(PRINT_SETTINGS, **env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout.strip().splitlines()[-1])

    def test_production_is_https_only(self):
        values = self.settings_for(DEBUG="False", SECRET_KEY=REAL_LOOKING_KEY)
        self.assertTrue(values["SESSION_COOKIE_SECURE"])
        self.assertTrue(values["CSRF_COOKIE_SECURE"])
        self.assertEqual(values["SECURE_HSTS_SECONDS"], 3600)
        self.assertEqual(values["SECURE_PROXY_SSL_HEADER"], ["HTTP_X_FORWARDED_PROTO", "https"])
        # Redirects are done by PythonAnywhere's "Force HTTPS" switch, never by Django.
        self.assertFalse(values["SECURE_SSL_REDIRECT"])

    def test_hsts_duration_can_be_raised_later(self):
        values = self.settings_for(DEBUG="False", SECRET_KEY=REAL_LOOKING_KEY, SECURE_HSTS_SECONDS="31536000")
        self.assertEqual(values["SECURE_HSTS_SECONDS"], 31536000)

    def test_local_development_works_over_plain_http(self):
        values = self.settings_for(DEBUG="True", SECRET_KEY="")
        self.assertFalse(values["SESSION_COOKIE_SECURE"])
        self.assertFalse(values["CSRF_COOKIE_SECURE"])
        self.assertEqual(values["SECURE_HSTS_SECONDS"], 0)
        self.assertIsNone(values["SECURE_PROXY_SSL_HEADER"])


class DeployCheckTests(SimpleTestCase):
    def test_deploy_check_has_no_warnings_with_production_settings(self):
        code = (
            "import sys; from django.core.management import execute_from_command_line; "
            "execute_from_command_line(['manage.py', 'check', '--deploy', '--fail-level', 'WARNING'])"
        )
        result = run_with_env(code, DEBUG="False", SECRET_KEY=REAL_LOOKING_KEY, ALLOWED_HOSTS="example.pythonanywhere.com")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
