from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.passwords import must_change_password, require_password_change

User = get_user_model()
NEW_PASSWORD = 'a-brand-new-secret-42'


class FirstLoginPasswordChangeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('mum', password='set-by-the-owner-1')
        require_password_change(self.user)
        self.client.force_login(self.user)

    def change(self, old='set-by-the-owner-1', new=NEW_PASSWORD, again=None, next_url=''):
        return self.client.post(reverse('accounts:password_change'), {
            'old_password': old, 'new_password1': new, 'new_password2': again or new, 'next': next_url,
        })

    def test_every_scores_page_sends_them_to_choose_a_password(self):
        for url in [reverse('home:home'), reverse('yamb:leaderboard'), reverse('yamb:new_game')]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertRedirects(
                    response, f"{reverse('accounts:password_change')}?next={url}", fetch_redirect_response=False
                )

    def test_page_explains_why(self):
        response = self.client.get(reverse('accounts:password_change'))
        self.assertContains(response, 'Please choose your own password')

    def test_logout_and_wedding_board_are_not_blocked(self):
        self.assertEqual(self.client.get(reverse('wedding:login')).status_code, 200)
        response = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(response, reverse('home:home'), fetch_redirect_response=False)

    def test_choosing_a_password_clears_the_flag_and_keeps_them_logged_in(self):
        response = self.change(next_url=reverse('yamb:new_game'))
        self.assertRedirects(response, reverse('yamb:new_game'), fetch_redirect_response=False)
        self.assertFalse(must_change_password(self.user))
        self.assertEqual(self.client.get(reverse('yamb:new_game')).status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))

    def test_wrong_old_password_or_weak_new_password_is_refused(self):
        for kwargs in [{'old': 'wrong'}, {'new': '12345678'}, {'new': NEW_PASSWORD, 'again': 'different-1'}]:
            with self.subTest(**kwargs):
                response = self.change(**kwargs)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(must_change_password(self.user))

    def test_external_next_is_ignored(self):
        response = self.change(next_url='https://evil.example.com/')
        self.assertRedirects(response, reverse('home:home'), fetch_redirect_response=False)


class VoluntaryPasswordChangeTests(TestCase):
    def test_logged_in_user_sees_the_link_and_can_open_the_page(self):
        user = User.objects.create_user('dad', password='old-password-1')
        self.client.force_login(user)
        self.assertContains(self.client.get(reverse('yamb:index')), reverse('accounts:password_change'))
        response = self.client.get(reverse('accounts:password_change'))
        self.assertContains(response, 'Choose a new password')

    def test_anonymous_visitor_is_sent_to_login(self):
        response = self.client.get(reverse('accounts:password_change'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response['Location'])


class AdminSetsTheFlagTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser('owner', password='owner-password-1')
        self.client.force_login(self.owner)

    def test_creating_a_user_in_admin_requires_a_new_password(self):
        self.client.post(reverse('admin:auth_user_add'), {
            'username': 'mum', 'password1': 'temp-password-77', 'password2': 'temp-password-77',
            'usable_password': 'true',
        })
        self.assertTrue(must_change_password(User.objects.get(username='mum')))

    def test_resetting_someone_elses_password_requires_a_new_password(self):
        user = User.objects.create_user('dad', password='old-password-1')
        self.client.post(reverse('admin:auth_user_password_change', args=[user.pk]), {
            'password1': 'temp-password-77', 'password2': 'temp-password-77', 'usable_password': 'true',
        })
        self.assertTrue(must_change_password(user))

    def test_owner_changing_own_password_or_superusers_are_not_flagged(self):
        self.client.post(reverse('admin:auth_user_password_change', args=[self.owner.pk]), {
            'password1': 'owner-password-2', 'password2': 'owner-password-2', 'usable_password': 'true',
        })
        self.assertFalse(must_change_password(self.owner))
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse('home:home')).status_code, 200)


class HomePageAccountBarTests(TestCase):
    def test_account_bar_is_white_on_the_purple_home_page(self):
        response = self.client.get(reverse('home:home'))
        self.assertContains(response, 'color: white; margin-bottom')
