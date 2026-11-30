"""The squash-003 data migration re-checks existing sets, and can be reversed.

The migration prints each set it changes; that output is captured here so a
test run doesn't print lines that look like real match data.
"""
from contextlib import redirect_stdout
from importlib import import_module
from io import StringIO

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

    def run_step(self, step):
        output = StringIO()
        with redirect_stdout(output):
            step(apps, None)
        return output.getvalue()

    def test_forward_applies_win_by_two(self):
        output = self.run_step(migration.recheck_with_win_by_two)
        self.assertIn("2 set(s) changed", output)  # 11-10 and 22-22; 8-5 was already incomplete
        self.assertEqual(
            self.flags(),
            {"21-17": False, "22-22": True, "11-10": True, "8-5": True, "12-10": False},
        )

    def test_reverse_restores_old_flags(self):
        before = self.flags()
        self.run_step(migration.recheck_with_win_by_two)
        self.run_step(migration.recheck_with_old_rule)
        self.assertEqual(self.flags(), before)
