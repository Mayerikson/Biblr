import unittest
from vbp.character_motion import planar_gait_sample


class TestPlanarGait(unittest.TestCase):
    def test_support_and_continuity(self):
        for start, end, duration, interval, lane, lift in (
            (340, 600, 128, 8, 34, 8),
            (100, 20, 48, 6, 18, 4),
            (20, 20, 24, 4, 12, 0),
        ):
            previous = {}
            for frame in range(duration+8):
                samples = [planar_gait_sample(start, end, frame, right,
                           duration=duration, interval=interval, lane=lane, lift=lift)
                           for right in (False, True)]
                self.assertTrue(any(s[3] for s in samples))
                for right, sample in enumerate(samples):
                    root, foot, height, support = sample
                    self.assertGreaterEqual(height, 0)
                    self.assertLessEqual(height, lift)
                    if support:
                        self.assertEqual(height, 0)
                        if right in previous and previous[right][3]:
                            self.assertAlmostEqual(foot, previous[right][1])
                    previous[right] = sample
                if frame >= duration:
                    self.assertEqual(samples[0][0], end)

    def test_invalid_timing(self):
        for kwargs in (dict(duration=31), dict(interval=0), dict(lane=0), dict(lift=-1)):
            with self.assertRaises(ValueError):
                planar_gait_sample(0, 100, 0, False, **kwargs)
