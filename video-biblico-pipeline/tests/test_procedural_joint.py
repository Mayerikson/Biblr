import unittest
from math import hypot
from vbp.character_rigging import solve_two_segment_joint


class TestProceduralJoint(unittest.TestCase):
    def test_lengths_and_bend(self):
        for bend in (-1, 1):
            knee = solve_two_segment_joint((0, 0), (0, 8), 5, bend)
            self.assertAlmostEqual(hypot(*knee), 5)
            self.assertAlmostEqual(hypot(knee[0], knee[1]-8), 5)
            self.assertEqual(knee[0], 3*bend)

    def test_full_extension(self):
        self.assertEqual(solve_two_segment_joint((2, 3), (2, 13), 5), (2, 8))

    def test_invalid(self):
        for target in ((0, 0), (0, 11), (float("nan"), 0)):
            with self.assertRaises(ValueError):
                solve_two_segment_joint((0, 0), target, 5)
        with self.assertRaises(ValueError):
            solve_two_segment_joint((0, 0), (0, 8), 5, 0)
