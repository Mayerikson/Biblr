"""M4-03. Includes cases adapted from OI e833ecc, modeljutsu-lab/test_scenes.py."""

import unittest

from labs.mvp4.oi.scenes import plan


class SceneTests(unittest.TestCase):
    def test_contiguous(self):
        edges = [0, 4, 12, 18.5, 25]
        expected = [
            {"id": f"scene-{i:04d}", "start": a, "end": b, "action": "review"}
            for i, (a, b) in enumerate(zip(edges, edges[1:]), 1)
        ]
        self.assertEqual(plan(25, [4, 12]), expected)
        self.assertEqual(plan(25, [25, 12, 0, 4, 4]), expected)

    def test_invalid(self):
        for args in [(0, []), (1, [], 0), (2, [], 2, 1), (0.2, []),
                     (11, [], 6, 10), (2, [3]), (2, [-1]), (2, [True]),
                     (2, [float("nan")]), (float("inf"), []), (1, [1e-7]),
                     (100001, [], 1, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                plan(*args)

    def test_infeasible_tail_and_prefix(self):
        self.assertEqual(plan(18, [7, 11], 6, 10), plan(18, [], 6, 10))
        self.assertEqual([s["end"] for s in plan(18, [6, 12], 6, 10)], [6, 12, 18])

    def test_microseconds(self):
        scenes = plan(1.000001, [], 0.3, 0.5)
        self.assertEqual([s["end"] for s in scenes], [0.333333, 0.666667, 1.000001])

    def test_feasibility_against_reachable_tick_counts(self):
        for low in range(1, 11):
            for high in range(low, 11):
                reachable = {0}
                for total in range(1, 101):
                    args = (total / 1e6, [], low / 1e6, high / 1e6)
                    if not any(total - step in reachable for step in range(low, high + 1)):
                        with self.assertRaises(ValueError):
                            plan(*args)
                        continue
                    reachable.add(total)
                    cursor = 0
                    for scene in plan(*args):
                        self.assertEqual(scene["start"], cursor / 1e6)
                        end = round(scene["end"] * 1e6)
                        self.assertTrue(low <= end - cursor <= high)
                        cursor = end
                    self.assertEqual(cursor, total)
