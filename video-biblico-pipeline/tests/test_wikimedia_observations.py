import hashlib
import json
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

from vbp.wikimedia_observations import convert
from vbp.registry_reporting import encode_observation_bundle, load_observations, load_registry_manifest
from vbp.intelligence_registry import Source

STAMP = datetime(2026, 12, 19, 4, tzinfo=timezone.utc)
ROW = {"project": "pt.wikipedia", "article": "Rute_e_Noemi", "granularity": "daily",
       "timestamp": "2026120100", "access": "all-access", "agent": "user", "views": 0}


class TestWikimediaObservations(unittest.TestCase):
    def convert(self, items=None, payload=None, **kw):
        if payload is None:
            payload = json.dumps({"items": [ROW] if items is None else items}).encode()
        args = dict(project="pt.wikipedia", article="Rute e Noemi", start=date(2026,12,1),
                    end=date(2026,12,3), collected_at=STAMP)
        args.update(kw)
        return convert(payload, **args)

    def test_non_market_zero_and_missing(self):
        payload = json.dumps({"items": [ROW]}).encode()
        doc, audit = self.convert(payload=payload)
        o = doc["observations"][0]
        self.assertEqual((o["country"], o["locale"], o["value"]), ("ZZ", "pt-BR", 0))
        self.assertEqual(o["payload_sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(audit["missing_days"], 2)
        self.assertEqual(audit["market"], "UNAVAILABLE")
        self.assertFalse(audit["ranking_authorized"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "obs.json"
            path.write_bytes(encode_observation_bundle(doc))
            self.assertEqual(len(load_observations(path)[0]), 1)

    def test_market_sentinel_never_score_eligible(self):
        s = Source("wikimedia.pageviews", "wikimedia", "MANUAL", "manual_qualitative",
                   ("ZZ",), ("pt-BR",), endpoint_reference="e", terms_reference="t",
                   license_reference="l", cost_ceiling_microusd=0, review_reference="r",
                   reviewed_until=date(2027,1,1))
        self.assertFalse(s.scoring_eligible(as_of=STAMP.date(), country="ZZ", locale="pt-BR"))

    def test_metadata_and_types_rejected(self):
        for changes in ({"project":"en.wikipedia"}, {"agent":"all-agents"}, {"access":"desktop"},
                        {"article":"Other"}, {"views":True}, {"views":-1}, {"views":1.5},
                        {"timestamp":"2026120101"}, {"timestamp":"2026120400"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.convert([{**ROW, **changes}])

    def test_duplicate_and_invalid_json(self):
        with self.assertRaises(ValueError):
            self.convert([ROW, ROW])
        with self.assertRaises(ValueError):
            self.convert(payload=b'{"items":[],"items":[]}')
        with self.assertRaises(ValueError):
            self.convert(payload=b'{"items":[NaN]}')

    def test_empty_and_future_window(self):
        doc, audit = self.convert([])
        self.assertEqual(doc["observations"], [])
        self.assertEqual(audit["missing_days"], 3)
        with self.assertRaises(ValueError):
            self.convert(end=STAMP.date())
        with self.assertRaises(ValueError):
            self.convert(collected_at=STAMP.replace(tzinfo=None))

    def test_candidate_catalog_is_unapproved(self):
        registry = load_registry_manifest(Path(__file__).resolve().parents[1] / 'config/intelligence-registry.example.json')
        self.assertEqual(len(registry.sources.list()), 10)
        self.assertTrue(all(s.classification == 'UNVERIFIED' for s in registry.sources.list()))
        self.assertEqual(registry.sources.get('youtube.data').policy, 'isolated')
        self.assertEqual(registry.sources.get('wikimedia.pageviews').countries, ('ZZ',))

    def test_different_payload_independent_series(self):
        a, _ = self.convert()
        b, _ = self.convert([{**ROW, "views": 12}])
        self.assertNotEqual(a["observations"][0]["series_id"], b["observations"][0]["series_id"])
