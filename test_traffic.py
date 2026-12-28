import itertools
import unittest
from statistics import mean

from traffic import check_draft_inputs, locality, routes


class Trace(unittest.TestCase):
    def test_shuffled_expectation_matches_every_permutation(self):
        steps = [{1, 2}, {1, 2}, {2, 3}, {4, 5}]
        observed, expected = locality(steps, 2)
        self.assertEqual(observed, 3)
        self.assertAlmostEqual(expected, mean(len(a | b) for a, b in itertools.permutations(steps, 2)))
        self.assertEqual(locality(steps, 4), (5, 5))
        with self.assertRaises(ValueError):
            locality(steps, 5)

    def test_missing_or_wrong_draft_call(self):
        check_draft_inputs(["5", "6"], ["5", "6", "7"])
        check_draft_inputs([], ["5"])
        for incomplete in (["5"], ["5", "8"], ["5", "6", "7"]):
            with self.assertRaises(ValueError):
                check_draft_inputs(incomplete, ["5", "6", "7"])

    def test_constant_and_disjoint(self):
        self.assertEqual(locality([{1}] * 10, 6), (1, 1))
        a, b = locality([{i} for i in range(20)], 6)
        self.assertEqual(a, 6)
        self.assertAlmostEqual(b, 6)

    def test_repeated_across_positions_allowed(self):
        row = dict(ids="0 1 2 3 4 5 6 127 " * 2)
        self.assertEqual(len(routes(row, 2)), 2)
        for ids in ("0 1 2", "0 1 2 3 4 5 6 128", "0 1 2 3 4 5 6 6"):
            with self.assertRaises(ValueError):
                routes(dict(ids=ids), 1)
