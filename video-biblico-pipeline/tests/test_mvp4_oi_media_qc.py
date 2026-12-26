"""Synthetic probe reports only. No media, network or provider required."""

import unittest

from labs.mvp4.oi.media_qc import evaluate


def report(seconds=1, **changes):
    return {"valid": True, "duration_seconds": seconds, "size_bytes": 1024,
            "video": {"codec": "h264", "width": 640, "height": 360},
            "audio": {"codec": "aac"}, **changes}


class MediaTests(unittest.TestCase):
    def test_boundary_both_directions(self):
        for a, b in [(1, 1.15), (1.15, 1), (2, 2.15)]:
            result = evaluate(report(a), report(b))
            self.assertTrue(result["technical_pass"])
            self.assertEqual(result["duration_delta_seconds"], 0.15)
            self.assertEqual(result["sync_status"], "NOT_ASSESSED")
            self.assertTrue(result["human_review_required"])
            self.assertFalse(result["commercial_release_approved"])

    def test_drift(self):
        for tolerance, seconds in [(0.15, 1.151), (0, 1.001)]:
            result = evaluate(report(), report(seconds), tolerance)
            self.assertFalse(result["technical_pass"])
            self.assertFalse(result["checks"]["duration_within_tolerance"])
        self.assertTrue(evaluate(report(), report(), 0)["technical_pass"])

    def test_stream_defects_on_either_side(self):
        for key, stream in [("audio", None), ("audio", {"codec": "unknown"}),
                            ("video", {}), ("video", {"codec": "h264", "width": 0, "height": 2})]:
            bad = report(**{key: stream})
            for pair in [(bad, report()), (report(), bad)]:
                result = evaluate(*pair)
                self.assertFalse(result["checks"][key + "_present"])
                self.assertFalse(result["technical_pass"])

    def test_invalid_inputs(self):
        for bad in [True, -1, None, float("nan"), float("inf"), 0.0001, "1"]:
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    evaluate(report(bad), report())
                with self.assertRaises(ValueError):
                    evaluate(report(), report(), bad)
        for bad in [report(0), report(valid=1), {}, None]:
            with self.assertRaises(ValueError):
                evaluate(report(), bad)

    def test_existing_probe_contract(self):
        from vbp.media import probe_video
        from pathlib import Path
        from unittest.mock import patch
        import json

        payload = {"format": {"duration": "1.125"}, "streams": [
            {"codec_type": "video", "codec_name": "h264", "width": 640, "height": 360},
            {"codec_type": "audio", "codec_name": "aac"},
        ]}
        with patch("vbp.media.require_ffmpeg"), patch("vbp.media.subprocess.run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = json.dumps(payload)
            sample = probe_video(Path(__file__))
        self.assertTrue(evaluate(report(), sample)["technical_pass"])
