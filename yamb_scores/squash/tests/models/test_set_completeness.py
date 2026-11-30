"""When is a squash set complete? (squash-003)

Rule: someone reached the target (11 or 21) with a lead of at least 2 points.
A set can also be marked incomplete by hand (play stopped); that can only add
incompleteness, never make an unfinished set complete.
"""
from django.test import SimpleTestCase, TestCase

from squash.rules import is_set_finished
from squash.tests.factories import make_match, make_player


class IsSetFinishedRuleTests(SimpleTestCase):
    def test_finished_sets(self):
        for p1, p2, target in [(11, 9, 11), (9, 11, 11), (12, 10, 11), (15, 13, 11), (11, 0, 11),
                               (21, 15, 21), (23, 21, 21), (21, 19, 21)]:
            with self.subTest(score=f"{p1}-{p2}", target=target):
                self.assertTrue(is_set_finished(p1, p2, target))

    def test_unfinished_sets(self):
        for p1, p2, target in [(8, 5, 11), (0, 0, 11), (11, 10, 11), (10, 11, 11), (11, 11, 11), (13, 12, 11),
                               (20, 18, 21), (21, 20, 21), (22, 22, 21), (11, 5, 21)]:
            with self.subTest(score=f"{p1}-{p2}", target=target):
                self.assertFalse(is_set_finished(p1, p2, target))


class SquashSetCompletenessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.milan = make_player("Milan")
        cls.guus = make_player("Guus")

    def is_incomplete(self, p1, p2, set_type):
        match = make_match(self.milan, self.guus, [(p1, p2)], set_type=set_type)
        return match.sets.get().is_incomplete

    def test_clear_wins_are_complete(self):
        for p1, p2, set_type in [(11, 9, "11"), (5, 11, "11"), (12, 10, "11"), (21, 15, "21"), (23, 21, "21")]:
            with self.subTest(score=f"{p1}-{p2}", set_type=set_type):
                self.assertFalse(self.is_incomplete(p1, p2, set_type))

    def test_nobody_reached_target_is_incomplete(self):
        for p1, p2, set_type in [(8, 5, "11"), (0, 0, "11"), (20, 18, "21"), (15, 12, "21")]:
            with self.subTest(score=f"{p1}-{p2}", set_type=set_type):
                self.assertTrue(self.is_incomplete(p1, p2, set_type))

    def test_winner_is_player_with_more_points(self):
        match = make_match(self.milan, self.guus, [(11, 9), (7, 11)])
        first, second = match.sets.all()
        self.assertEqual(first.winner, self.milan)
        self.assertEqual(second.winner, self.guus)

    def test_22_22_in_a_21_point_match_is_incomplete(self):
        # The 9 August Milan vs Guus set.
        self.assertTrue(self.is_incomplete(22, 22, "21"))

    def test_tie_at_or_above_target_is_incomplete(self):
        self.assertTrue(self.is_incomplete(11, 11, "11"))

    def test_no_two_point_lead_is_incomplete(self):
        self.assertTrue(self.is_incomplete(11, 10, "11"))
        self.assertTrue(self.is_incomplete(21, 20, "21"))

    def test_manual_incomplete_flag_survives_save(self):
        match = make_match(self.milan, self.guus, [(21, 15)], set_type="21")
        squash_set = match.sets.get()
        squash_set.marked_incomplete = True
        squash_set.save()
        squash_set.refresh_from_db()
        self.assertTrue(squash_set.is_incomplete)

    def test_unfinished_set_stays_incomplete_even_if_not_marked(self):
        match = make_match(self.milan, self.guus, [(22, 22)], set_type="21")
        squash_set = match.sets.get()
        squash_set.is_incomplete = False  # trying to force it has no effect
        squash_set.save()
        squash_set.refresh_from_db()
        self.assertTrue(squash_set.is_incomplete)

    def test_correcting_points_recalculates(self):
        match = make_match(self.milan, self.guus, [(22, 22)], set_type="21")
        squash_set = match.sets.get()
        squash_set.player_1_points = 24
        squash_set.save()
        squash_set.refresh_from_db()
        self.assertFalse(squash_set.is_incomplete)
