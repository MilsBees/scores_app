"""Correcting a squash match in Django admin stores exactly what was entered (squash-003)."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from squash.tests.factories import make_match, make_player


class SquashMatchAdminSaveTests(TestCase):
    def setUp(self):
        admin_user = get_user_model().objects.create_superuser("admin", "admin@example.com", "test-password")
        self.client.force_login(admin_user)
        self.milan = make_player("Milan")
        self.guus = make_player("Guus")

    def admin_post(self, match, set_type, sets):
        """sets: list of (player_1_points, player_2_points, marked_incomplete) for the match's existing sets."""
        existing = list(match.sets.all())
        data = {
            "session": "",
            "player_1": self.milan.pk,
            "player_2": self.guus.pk,
            "date_played": "2026-08-09",
            "set_type": set_type,
            "sets-TOTAL_FORMS": str(len(existing)),
            "sets-INITIAL_FORMS": str(len(existing)),
            "sets-MIN_NUM_FORMS": "0",
            "sets-MAX_NUM_FORMS": "1000",
            "_save": "Save",
        }
        for i, (squash_set, (p1, p2, marked)) in enumerate(zip(existing, sets)):
            data.update({
                f"sets-{i}-id": squash_set.pk,
                f"sets-{i}-match": match.pk,
                f"sets-{i}-set_number": str(squash_set.set_number),
                f"sets-{i}-player_1_points": str(p1),
                f"sets-{i}-player_2_points": str(p2),
            })
            if marked:
                data[f"sets-{i}-marked_incomplete"] = "on"
        response = self.client.post(reverse("admin:squash_squashmatch_change", args=[match.pk]), data)
        # A 302 means admin accepted the form; a 200 would mean validation errors.
        self.assertEqual(response.status_code, 302)
        return list(match.sets.all())

    def test_admin_change_page_loads(self):
        match = make_match(self.milan, self.guus, [(21, 17), (22, 22)], set_type="21")
        response = self.client.get(reverse("admin:squash_squashmatch_change", args=[match.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Marked incomplete by hand")

    def test_admin_saves_corrected_points(self):
        match = make_match(self.milan, self.guus, [(21, 17), (22, 22)], set_type="21")
        first, second = self.admin_post(match, "21", [(21, 17, False), (24, 22, False)])
        self.assertEqual((second.player_1_points, second.player_2_points), (24, 22))
        self.assertFalse(second.is_incomplete)

    def test_the_22_22_set_is_incomplete_after_saving_in_admin(self):
        match = make_match(self.milan, self.guus, [(21, 17), (22, 22)], set_type="21")
        first, second = self.admin_post(match, "21", [(21, 17, False), (22, 22, False)])
        self.assertFalse(first.is_incomplete)
        self.assertTrue(second.is_incomplete)

    def test_admin_can_mark_a_finished_set_incomplete(self):
        match = make_match(self.milan, self.guus, [(21, 17), (22, 22)], set_type="21")
        first, second = self.admin_post(match, "21", [(21, 17, True), (22, 22, False)])
        self.assertTrue(first.marked_incomplete)
        self.assertTrue(first.is_incomplete)

    def test_unticking_the_manual_flag_makes_a_finished_set_complete_again(self):
        match = make_match(self.milan, self.guus, [(21, 17)], set_type="21")
        self.admin_post(match, "21", [(21, 17, True)])
        (only_set,) = self.admin_post(match, "21", [(21, 17, False)])
        self.assertFalse(only_set.is_incomplete)

    def test_changing_set_type_rechecks_unchanged_sets(self):
        match = make_match(self.milan, self.guus, [(11, 9)], set_type="11")
        (only_set,) = self.admin_post(match, "21", [(11, 9, False)])
        self.assertTrue(only_set.is_incomplete)  # 11 points is short of 21
