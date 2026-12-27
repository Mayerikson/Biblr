"""Synthetic CPU-only color fixtures. No model, personal assets or generation service."""

import copy
import hashlib
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from labs.mvp4.quality.wan004_evidence import _jobs, measure_pixels, validate_wan004


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.report = dict(benchmark_id="wan-benchmark-004", baseline_id="wan-benchmark-003",
                           status="PASS", rendered=True, weights_downloaded=True,
                           missing_classes=[], total_seconds=10, jobs=[
                               dict(seed=seed, prompt_id=str(seed), cached=[], inference_seconds=2,
                                    output_bytes=1, sha256="a" * 64, pixels="SHA256=" + "b" * 64)
                               for seed in (22, 23, 24)])

    def test_contract(self):
        self.assertEqual(len(_jobs(self.report)), 3)

    def test_reject_report_defects(self):
        for key, value in [("baseline_id", "x"), ("missing_classes", ["X"]), ("status", "FAIL"),
                           ("rendered", 1), ("weights_downloaded", False),
                           ("total_seconds", 2), ("total_seconds", float("inf")), ("jobs", [])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                _jobs({**self.report, key: value})

    def test_reject_job_defects(self):
        for key, value in [("seed", True), ("seed", 23), ("cached", ["8"]), ("cached", [8]),
                           ("cached", "8"), ("prompt_id", "23"), ("prompt_id", ""),
                           ("sha256", "x"), ("pixels", "x"), ("inference_seconds", -1),
                           ("inference_seconds", float("nan")), ("output_bytes", True)]:
            report = copy.deepcopy(self.report)
            report["jobs"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                _jobs(report)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg tools unavailable")
class LocalClipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.report = dict(benchmark_id="wan-benchmark-004", baseline_id="wan-benchmark-003",
                          status="PASS", rendered=True, weights_downloaded=True,
                          missing_classes=[], total_seconds=10, jobs=[])
        for seed, color in zip((22, 23, 24), ("red", "green", "blue")):
            path = cls.root / f"wan-benchmark-004-{seed}.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                            f"color={color}:s=832x480:r=24", "-frames:v", "65",
                            "-c:v", "libx264", "-threads", "1", str(path)],
                           check=True, timeout=60)
            cls.report["jobs"].append(dict(seed=seed, prompt_id=str(seed), cached=[], inference_seconds=2,
                                           sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                           output_bytes=path.stat().st_size, pixels=measure_pixels(path)))

    def test_real_decode_and_no_artistic_approval(self):
        result = validate_wan004(self.root, self.report)
        self.assertEqual(result["technical_status"], "PASS")
        self.assertEqual(len(result["clips"]), 3)
        self.assertEqual(result["motion_status"], "NOT_ASSESSED")
        self.assertEqual(result["weights_residency"], "NOT_VERIFIED")
        self.assertFalse(result["publication_eligible"])
        self.assertTrue(result["human_review_required"])

    def test_wrong_hash_size_and_pixels(self):
        for key, value in [("sha256", "0" * 64), ("output_bytes", 1),
                           ("pixels", self.report["jobs"][1]["pixels"])]:
            report = copy.deepcopy(self.report)
            report["jobs"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_wan004(self.root, report)

    def test_duplicate_decoded_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report = copy.deepcopy(self.report)
            for job in report["jobs"]:
                shutil.copyfile(self.root / "wan-benchmark-004-22.mp4",
                                root / f"wan-benchmark-004-{job['seed']}.mp4")
                for key in ("sha256", "output_bytes", "pixels"):
                    job[key] = self.report["jobs"][0][key]
            with self.assertRaisesRegex(ValueError, "duplicate"):
                validate_wan004(root, report)

    def test_invalid_format(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "short.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                            "color=red:s=16x16:r=24", "-frames:v", "2",
                            "-c:v", "libx264", str(path)], check=True, timeout=60)
            with self.assertRaisesRegex(ValueError, "format"):
                measure_pixels(path)
