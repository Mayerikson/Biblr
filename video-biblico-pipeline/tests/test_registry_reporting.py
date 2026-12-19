import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from vbp.registry_reporting import load_registry_manifest, load_observations, build_registry_readiness

TODAY = date(2026, 12, 19)

class RegistryReportingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "manifest.json"
        self.obs_path = Path(self.temp.name) / "observations.json"
        self.source = dict(source_id="fixture", provider_id="fixture", classification="OFFICIAL_FREE",
                           policy="cross_source_composable", countries=["BR"], locales=["pt-BR"],
                           endpoint_reference="synthetic", terms_reference="synthetic",
                           license_reference="synthetic", review_reference="synthetic",
                           reviewed_until="2026-12-19", quota_per_day=1, cost_ceiling_microusd=0)
        self.topic = dict(topic_id="ruth", definition="Synthetic test definition", provenance="fixture",
                          aliases=[{"locale":"pt-BR","label":"Rute"}])
        self.row = dict(source_id="fixture", query="Rute", country="BR", locale="pt-BR",
                        metric="interest", unit="relative", window_start="2026-12-18",
                        window_end="2026-12-18", collected_at="2026-12-19T00:00:00+00:00",
                        payload_sha256="a"*64, value=0, coverage="sample", series_id="fixture", granularity="day")

    def load(self, sources=None, topics=None):
        self.path.write_text(json.dumps(dict(schema_version=1, sources=sources if sources is not None else [self.source],
                                            topics=topics if topics is not None else [self.topic])), encoding="utf-8")
        return load_registry_manifest(self.path)

    def observations(self, rows):
        self.obs_path.write_text(json.dumps(dict(schema_version=1, observations=rows)), encoding="utf-8")
        return load_observations(self.obs_path)

    def report(self, rows, manifest=None):
        observations, digest = self.observations(rows)
        return build_registry_readiness(manifest or self.load(), observations,
                                        observations_sha256=digest, as_of=TODAY)

    def test_empty_is_not_zero_demand(self):
        report = self.report([])
        self.assertEqual(report["status"], "NO_DATA")
        self.assertIsNone(report["opportunity_score"])
        self.assertFalse(report["ranking_authorized"])

    def test_eligible_zero_is_not_missing_but_not_authorized(self):
        report = self.report([self.row])
        self.assertEqual(report["metadata_eligible_count"], 1)
        self.assertEqual(report["observations"][0]["topic_id"], "ruth")
        self.assertFalse(report["ranking_authorized"])
        self.assertEqual(len(report["registry_sha256"]), 64)

    def test_unknown_source_and_topic_missing_value(self):
        row = dict(self.row, source_id="unknown", query="unresolved", value=None)
        report = self.report([row])
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(report["observations"][0]["reasons"],
                         ["UNKNOWN_SOURCE", "TOPIC_UNRESOLVED", "MISSING_VALUE"])

    def test_expiry_ambiguity_and_isolated_source(self):
        other = dict(self.topic, topic_id="other")
        manifest = self.load([dict(self.source, reviewed_until="2026-12-18", policy="isolated")],
                             [self.topic, other])
        report = self.report([self.row], manifest)
        self.assertEqual(report["observations"][0]["reasons"],
                         ["SOURCE_METADATA_INELIGIBLE", "TOPIC_AMBIGUOUS"])

    def test_duplicate_json_version_and_oversize(self):
        for body in ('{"schema_version":1,"schema_version":1,"sources":[],"topics":[]}',
                     '{"schema_version":true,"sources":[],"topics":[]}', " "*262145):
            self.path.write_text(body, encoding="utf-8")
            with self.assertRaises(ValueError):
                load_registry_manifest(self.path)

    def test_duplicate_observation_window_and_nonfinite(self):
        with self.assertRaises(ValueError):
            self.observations([self.row, dict(self.row, value=10)])
        with self.assertRaises(ValueError):
            self.observations([dict(self.row, value=float("nan"))])

    def test_future_or_unknown_coverage(self):
        report = self.report([dict(self.row, collected_at="2026-12-20T00:00:00+00:00", coverage="unknown")])
        self.assertEqual(report["observations"][0]["reasons"],
                         ["INVALID_OBSERVATION_TIME", "UNKNOWN_COVERAGE"])

if __name__ == "__main__":
    unittest.main()
