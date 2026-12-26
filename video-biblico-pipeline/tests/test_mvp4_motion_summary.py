import unittest

from labs.mvp4.quality.motion_summary import summarize


def reports(values):
    n = len(values) + 1
    base = dict(frames=n, sha256="a" * 64)
    rows = [dict(global_xy=None, light=i, sharp=i * 2) for i in range(n)]
    return dict(base, fps=24, mad=values), dict(base, valid_pairs=0, data=rows)


class MotionTests(unittest.TestCase):
    def test_static_and_jump(self):
        result = summarize(*reports([0, 0.49, 0.5, 12, 13]))
        self.assertEqual(result["saltos"], [5])
        self.assertEqual(result["repeticoes"], 1)
        self.assertEqual(result["maior_sequencia_quase_estatica"], 2)
        self.assertEqual(result["median_sharp"], 5)
        self.assertEqual(result["max_light_step"], 1)
        self.assertAlmostEqual(result["mad_media"], 25.99 / 5)

    def test_adaptive_threshold(self):
        self.assertEqual(summarize(*reports([4, 4, 4, 20, 21]))["saltos"], [5])

    def test_global_not_subject(self):
        a, b = reports([0, 2, 0])
        b["data"][1]["global_xy"] = [3, -4]
        b["data"][3]["global_xy"] = [0, 0]
        b["valid_pairs"] = 2
        result = summarize(a, b)
        self.assertEqual(result["median_global_shift_px"], 2.5)
        self.assertEqual(result["missing_pairs"], [2])
        self.assertEqual(result["subject_motion"], "NOT_ASSESSED")
        self.assertTrue(result["human_review_required"])
        self.assertFalse(result["publication_eligible"])

    def test_no_vectors(self):
        self.assertIsNone(summarize(*reports([0]))["median_global_shift_px"])

    def test_inconsistent(self):
        a, b = reports([1])
        for change in ({"sha256": "b" * 64}, {"valid_pairs": 1}, {"frames": 3}, {"data": []}):
            with self.assertRaises(ValueError):
                summarize(a, {**b, **change})
        for change in ({"fps": 0}, {"mad": []}, {"mad": [float("nan")]}, {"mad": [True]}):
            with self.assertRaises(ValueError):
                summarize({**a, **change}, b)

    def test_malformed_vectors(self):
        a, b = reports([1])
        b["valid_pairs"] = 1
        for xy in ([0], [1, float("inf")], [True, 0], "xy"):
            b["data"][1]["global_xy"] = xy
            with self.assertRaises(ValueError):
                summarize(a, b)
