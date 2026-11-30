"""The squash-003 data migration re-checks existing sets, and can be reversed."""
from importlib import import_module

from django.apps import apps
from django.test import TestCase

from squash.models import SquashSet
from squash.tests.factories import make_match, make_player

migration = import_module("squash.migrations.0005_squashset_marked_incomplete_win_by_two")


class RecheckExistingSetsTests(TestCase):
    def setUp(self):
        milan, guus = make_player("Milan"), make_player("Guus")
        make_match(milan, guus, [(21, 17), (22, 22)], set_type="21")
        make_match(milan, guus, [(11, 10), (8, 5), (12, 10)], set_type="11")
        # Simulate the database before this migration: flags set with the old rule.
        for s in SquashSet.objects.select_related("match"):
            SquashSet.objects.filter(pk=s.pk).update(
                is_incomplete=max(s.player_1_points, s.player_2_points) < int(s.match.set_type)
            )

    def flags(self):
        return {
            f"{s.player_1_points}-{s.player_2_points}": s.is_incomplete
            for s in SquashSet.objects.all()
        }

    def test_forward_applies_win_by_two(self):
        migration.recheck_with_win_by_two(apps, None)
        self.assertEqual(
            self.flags(),
            {"21-17": False, "22-22": True, "11-10": True, "8-5": True, "12-10": False},
        )

    def test_reverse_restores_old_flags(self):
        before = self.flags()
        migration.recheck_with_win_by_two(apps, None)
        migration.recheck_with_old_rule(apps, None)
        self.assertEqual(self.flags(), before)
