"""Replay public CC0 evidence offline without inferring demand or market."""
import hashlib
import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from vbp.wikimedia_observations import convert
from vbp.registry_reporting import (
    build_registry_readiness, encode_observation_bundle,
    load_observations, load_registry_manifest,
)

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/evidence/wikimedia-rute-2026-12-19"
SHA256 = "812c2f0cf9b494e51aa7505ba311fade14f77ade54ae77d55916b47eb914fdcb"


class TestWikimediaRealObservations(unittest.TestCase):
    def test_capture_replay_and_fail_closed_readiness(self):
        payload = (EVIDENCE / "response.json").read_bytes()
        meta = json.loads((EVIDENCE / "capture.json").read_text(encoding="utf-8"))
        self.assertEqual(hashlib.sha256(payload).hexdigest(), SHA256)
        self.assertEqual(meta["sha256"], SHA256)
        self.assertEqual(len(payload), meta["bytes"])
        self.assertEqual(meta["http_status"], 200)
        self.assertEqual(meta["request_url"],
                         "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
                         "pt.wikipedia.org/all-access/user/Rute/daily/20261201/20261207")
        doc, audit = convert(
            payload, project=meta["project"], article=meta["article"],
            start=date.fromisoformat(meta["start"]), end=date.fromisoformat(meta["end"]),
            collected_at=datetime.fromisoformat(meta["captured_at"]),
        )
        self.assertEqual((audit["expected_days"], audit["observations"], audit["missing_days"]),
                         (7, 7, 0))
        self.assertEqual([row["value"] for row in doc["observations"]], [0, 0, 0, 0, 0, 1, 1])
        self.assertTrue(all(row["country"] == "ZZ" for row in doc["observations"]))
        self.assertFalse(audit["source_homologated"])
        self.assertFalse(audit["ranking_authorized"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "observations.json"
            path.write_bytes(encode_observation_bundle(doc))
            observations, digest = load_observations(path)
            registry = load_registry_manifest(ROOT / "config/intelligence-registry.example.json")
            report = build_registry_readiness(
                registry, observations, observations_sha256=digest, as_of=date(2026, 12, 19),
            )
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(report["blocked_count"], 7)
        self.assertEqual(report["metadata_eligible_count"], 0)
        self.assertIsNone(report["opportunity_score"])
        self.assertFalse(report["ranking_authorized"])
        self.assertTrue(report["human_review_required"])
        self.assertTrue(all("SOURCE_METADATA_INELIGIBLE" in row["reasons"]
                            for row in report["observations"]))
