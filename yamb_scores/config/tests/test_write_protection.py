"""Only logged-in users can change data (shared-004a).

Built on the URL registry (config/url_registry.py), so a new write page is
covered automatically as soon as it's registered.
"""
from django.apps import apps
from django.test import TestCase
from django.urls import reverse

from accounts.tests.helpers import log_in
from config.url_registry import READ_URLS, WRITE_URLS
from sjoelen.tests.factories import make_player as make_sjoelen_player
from squash.tests.factories import make_match, make_player as make_squash_player
from yamb.tests.factories import make_game, make_player as make_yamb_player, make_yamb_game

GAME_APPS = ["yamb", "squash", "sjoelen"]


class WriteProtectionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        anna = make_yamb_player("Anna")
        make_game({anna: 300})
        cls.yamb_game = make_yamb_game([anna])
        sheet = cls.yamb_game.yamb_scoresheets.get()
        # Row totals are normally calculated by the form; the statistics page links to the best row.
        type(sheet).objects.filter(pk=sheet.pk).update(row_1_total=20)
        milan, guus = make_squash_player("Milan"), make_squash_player("Guus")
        make_match(milan, guus, [(11, 9)])
        sjoelen_player = make_sjoelen_player("Sanne")
        # Arguments for URLs that need them. Any URL not listed here takes none.
        cls.url_args = {
            "scores:edit_player": [anna.pk],
            "scores:delete_player": [anna.pk],
            "scores:edit_yamb_scoresheet": [cls.yamb_game.pk, sheet.pk],
            "scores:delete_yamb_scoresheet": [cls.yamb_game.pk, sheet.pk],
            "scores:yamb_detail": [cls.yamb_game.pk],
            "squash:edit_player": [milan.pk],
            "squash:delete_player": [milan.pk],
            "sjoelen:edit_player": [sjoelen_player.pk],
            "sjoelen:delete_player": [sjoelen_player.pk],
        }

    def url(self, name):
        return reverse(name, args=self.url_args.get(name, []))

    def database_snapshot(self):
        snapshot = {}
        for app in GAME_APPS:
            for model in apps.get_app_config(app).get_models():
                snapshot[model.__name__] = sorted(model.objects.values_list(), key=repr)
        return snapshot

    def test_anonymous_visitors_are_sent_to_login_for_every_write_url(self):
        before = self.database_snapshot()
        for name in sorted(WRITE_URLS):
            url = self.url(name)
            expected = f"{reverse('accounts:login')}?next={url}"
            for method in ["get", "post"]:
                with self.subTest(url=name, method=method):
                    response = getattr(self.client, method)(url, {"name": "Intruder"} if method == "post" else None)
                    self.assertRedirects(response, expected, fetch_redirect_response=False)
        self.assertEqual(self.database_snapshot(), before, "An anonymous request changed the database.")

    def test_logged_in_users_can_open_every_write_page(self):
        log_in(self.client)
        for name in sorted(WRITE_URLS):
            with self.subTest(url=name):
                self.assertEqual(self.client.get(self.url(name)).status_code, 200)

    def test_anonymous_visitors_can_view_every_read_page(self):
        for name in sorted(READ_URLS):
            with self.subTest(url=name):
                self.assertEqual(self.client.get(self.url(name)).status_code, 200)

    def test_read_pages_show_no_write_links_to_anonymous_visitors(self):
        write_links = {f'href="{self.url(name)}"' for name in WRITE_URLS}
        for name in sorted(READ_URLS):
            with self.subTest(url=name):
                html = self.client.get(self.url(name)).content.decode()
                self.assertEqual({link for link in write_links if link in html}, set())

    def test_read_pages_show_write_links_to_logged_in_users(self):
        log_in(self.client)
        for name, write_url in [
            ("scores:player_list", "scores:edit_player"),
            ("scores:yamb_detail", "scores:delete_yamb_scoresheet"),
            ("scores:yamb_statistics", "scores:edit_yamb_scoresheet"),
            ("squash:index", "squash:new_session"),
            ("squash:player_list", "squash:delete_player"),
            ("sjoelen:game_list", "sjoelen:new_game"),
            ("sjoelen:player_list", "sjoelen:edit_player"),
        ]:
            with self.subTest(page=name, link=write_url):
                self.assertContains(self.client.get(self.url(name)), f'href="{self.url(write_url)}"')
