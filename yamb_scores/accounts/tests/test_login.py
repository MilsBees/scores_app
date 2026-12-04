"""The login page, logging out and the header (shared-004a)."""
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from accounts.views import REMEMBER_ME_SECONDS
from wedding.decorators import SESSION_FLAG as WEDDING_SESSION_FLAG

PASSWORD = "correct horse battery"


class LoginTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("mama", password=PASSWORD)

    def setUp(self):
        cache.clear()  # the rate limit lives in the cache

    def log_in(self, username="mama", password=PASSWORD, remember=True, next_url=None):
        data = {"username": username, "password": password}
        if remember:
            data["remember_me"] = "on"
        if next_url is not None:
            data["next"] = next_url
        return self.client.post(reverse("accounts:login"), data)

    def logged_in_user_id(self):
        return self.client.session.get("_auth_user_id")

    def test_login_page_renders_with_remember_me_ticked(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertContains(response, 'name="remember_me" checked')

    def test_correct_login_goes_to_home_page(self):
        response = self.log_in()
        self.assertRedirects(response, reverse("home:home"))
        self.assertEqual(self.logged_in_user_id(), str(self.user.pk))

    def test_remember_me_keeps_you_logged_in_for_a_year(self):
        self.log_in(remember=True)
        self.assertEqual(self.client.session.get_expiry_age(), REMEMBER_ME_SECONDS)
        self.assertFalse(self.client.session.get_expire_at_browser_close())

    def test_without_remember_me_login_ends_when_browser_closes(self):
        self.log_in(remember=False)
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_username_ignores_capitals(self):
        self.log_in(username="Mama")
        self.assertEqual(self.logged_in_user_id(), str(self.user.pk))

    def test_wrong_password_shows_friendly_error(self):
        response = self.log_in(password="wrong")
        self.assertContains(response, "That username and password don&#x27;t match")
        self.assertIsNone(self.logged_in_user_id())

    def test_inactive_user_cannot_log_in(self):
        get_user_model().objects.filter(pk=self.user.pk).update(is_active=False)
        self.log_in()
        self.assertIsNone(self.logged_in_user_id())

    def test_returns_to_the_page_you_came_from(self):
        target = reverse("squash:new_match")
        self.assertRedirects(self.log_in(next_url=target), target)

    def test_ignores_links_to_other_sites(self):
        for next_url in ["https://evil.example.com/", "//evil.example.com/"]:
            with self.subTest(next=next_url):
                self.client.logout()
                self.assertRedirects(self.log_in(next_url=next_url), reverse("home:home"))

    def test_logged_in_user_visiting_login_page_is_sent_on(self):
        self.client.force_login(self.user)
        self.assertRedirects(self.client.get(reverse("accounts:login")), reverse("home:home"))

    def test_too_many_wrong_passwords_locks_login_for_a_while(self):
        for _ in range(5):
            self.log_in(password="wrong")
        response = self.log_in()  # even the right password is refused now
        self.assertEqual(response.status_code, 429)
        self.assertContains(response, "Too many wrong attempts", status_code=429)
        self.assertIsNone(self.logged_in_user_id())

    def test_correct_login_resets_the_count(self):
        for _ in range(4):
            self.log_in(password="wrong")
        self.log_in()
        self.client.logout()
        for _ in range(4):
            self.log_in(password="wrong")
        self.log_in()
        self.assertEqual(self.logged_in_user_id(), str(self.user.pk))


class LogoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("mama", password=PASSWORD)

    def test_logout_needs_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)

    def test_logout_logs_out_and_goes_home(self):
        self.client.force_login(self.user)
        self.assertRedirects(self.client.post(reverse("accounts:logout")), reverse("home:home"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_keeps_the_wedding_board_open(self):
        self.client.force_login(self.user)
        session = self.client.session
        session[WEDDING_SESSION_FLAG] = True
        session.set_expiry(90 * 24 * 60 * 60)
        session.save()
        self.client.post(reverse("accounts:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertIs(self.client.session.get(WEDDING_SESSION_FLAG), True)
        self.assertEqual(self.client.session.get_expiry_age(), 90 * 24 * 60 * 60)

    def test_logout_does_not_stretch_the_wedding_session(self):
        self.client.force_login(self.user)
        session = self.client.session
        session[WEDDING_SESSION_FLAG] = True
        session.set_expiry(REMEMBER_ME_SECONDS)  # scores "keep me logged in" came last
        session.save()
        self.client.post(reverse("accounts:logout"))
        self.assertEqual(self.client.session.get_expiry_age(), 90 * 24 * 60 * 60)

    def test_logging_in_keeps_the_wedding_board_open(self):
        session = self.client.session
        session[WEDDING_SESSION_FLAG] = True
        session.save()
        self.client.post(reverse("accounts:login"), {"username": "mama", "password": PASSWORD, "remember_me": "on"})
        self.assertIs(self.client.session.get(WEDDING_SESSION_FLAG), True)


class HeaderTests(TestCase):
    def test_anonymous_visitors_see_log_in_link(self):
        for name in ["home:home", "squash:index", "scores:leaderboard"]:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertContains(response, f'href="{reverse("accounts:login")}?next=')
                self.assertNotContains(response, "Log out")

    def test_logged_in_users_see_their_name_and_log_out(self):
        self.client.force_login(get_user_model().objects.create_user("papa"))
        for name in ["home:home", "sjoelen:index", "squash:leaderboard"]:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertContains(response, "Logged in as <strong>papa</strong>", html=False)
                self.assertContains(response, f'action="{reverse("accounts:logout")}"')
