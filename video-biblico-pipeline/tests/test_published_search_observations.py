import copy
from datetime import date
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from vbp import opportunity_evidence, published_search_observations as published, market_opportunities
from vbp.intelligence_registry import Alias, CanonicalTopic, CanonicalTopicRegistry, Source, SourceRegistry
from vbp.registry_reporting import RegistryManifest, build_registry_readiness, encode_observation_bundle, load_observations
from vbp.state import State

QUERY = "Example format"


def fixture():
    months = [f"2025-{i:02d}" for i in range(11, 13)] + [f"2026-{i:02d}" for i in range(1, 11)]
    countries = {geo: {"name": name, "geoId": geo_id} for geo, (name, geo_id) in published.COUNTRIES.items()}
    return {"category": "formats", "label": "Synthetic", "unit": "file format",
            "snapshot": "2026-11", "generatedAt": "2026-12-04T06:39:17Z",
            "source": published.SOURCE_LABEL, "language": "languageConstants/1000",
            "brands": [{"name": QUERY, "vendor": "Synthetic"}], "countries": countries,
            "data": {geo: {**meta, "brands": {QUERY: {"monthly": [
                {"ym": ym, "v": (i + 1) * 1000 * (1 if geo == "BR" else 2)}
                for i, ym in enumerate(months)]}}} for geo, meta in countries.items()}}


def convert(doc=None, query=QUERY):
    raw = json.dumps(fixture() if doc is None else doc).encode()
    return published.convert(raw, expected_sha256=hashlib.sha256(raw).hexdigest(), query=query)


class PublishedSearchObservationsTests(unittest.TestCase):
    def test_structure_and_explicit_estimate_semantics(self):
        body, audit = convert()
        self.assertEqual(len(body["observations"]), 24)
        self.assertEqual({r["country"] for r in body["observations"]}, {"BR", "US"})
        self.assertEqual({r["locale"] for r in body["observations"]}, {"en"})
        self.assertEqual({r["metric"] for r in body["observations"]}, {published.METRIC})
        self.assertEqual(body["observations"][0]["window_start"], "2025-11-01")
        self.assertEqual(body["observations"][11]["window_end"], "2026-10-31")
        self.assertEqual(audit["observation_bundle_sha256"], hashlib.sha256(encode_observation_bundle(body)).hexdigest())
        for key in ("acquisition_attested", "source_homologated", "source_rights_verified", "ranking_authorized"):
            self.assertFalse(audit[key])

    def test_digest_and_scope_rejections(self):
        raw = json.dumps(fixture()).encode()
        with self.assertRaises(ValueError):
            published.convert(raw, expected_sha256="0"*64, query=QUERY)
        for fields in ({"language": "languageConstants/1014"}, {"category": "other"},
                       {"unit": "other"}, {"source": "unknown"}, {"generatedAt": "2026-10-31T12:00:00Z"},
                       {"generatedAt": "2026-12-04"}, {"snapshot": "2026-12"}):
            doc = fixture()
            doc.update(fields)
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                convert(doc)
        with self.assertRaises(ValueError):
            convert(query="Not present")

    def test_incomplete_duplicate_invalid_or_wrong_market_reject(self):
        for kind in ("missing", "duplicate", "bad_month", "null", "bool", "float", "negative", "country", "metadata"):
            doc = fixture()
            points = doc["data"]["BR"]["brands"][QUERY]["monthly"]
            if kind == "missing":
                points.pop()
            elif kind == "duplicate":
                points[-1] = copy.deepcopy(points[0])
            elif kind == "bad_month":
                points[-1]["ym"] = "2026-11"
            elif kind in ("null", "bool", "float", "negative"):
                points[-1]["v"] = {"null": None, "bool": True, "float": 100.5, "negative": -1}[kind]
            elif kind == "country":
                doc["data"]["BR"]["geoId"] = 2840
            else:
                doc["countries"]["US"]["name"] = "Brazil"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                convert(doc)

    def test_invalid_json_and_input_bound(self):
        for raw in (b'{"category":1,"category":1}', b'{' , b'x' * (published.MAX_SNAPSHOT_BYTES + 1)):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                published.convert(raw, expected_sha256=hashlib.sha256(raw).hexdigest(), query=QUERY)

    def test_unknown_coverage_blocks_even_favorable_source_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            body, _ = convert()
            path = Path(tmp) / "bundle.json"
            path.write_bytes(encode_observation_bundle(body))
            rows, digest = load_observations(path)
            source = Source(published.SOURCE_ID, "synthetic", "MANUAL", "manual_qualitative",
                            ("BR", "US"), ("en",), endpoint_reference="synthetic", terms_reference="synthetic",
                            license_reference="synthetic", cost_ceiling_microusd=0, review_reference="synthetic",
                            reviewed_until=date(2026, 12, 31))
            manifest = RegistryManifest(SourceRegistry([source]), CanonicalTopicRegistry([
                CanonicalTopic("test-format", "Synthetic", (Alias("en", QUERY),), "synthetic")
            ]), "a" * 64)
            readiness = build_registry_readiness(manifest, rows, observations_sha256=digest,
                                                  as_of=date(2026, 12, 21))
            self.assertEqual(readiness["metadata_eligible_count"], 0)
            self.assertTrue(all("UNKNOWN_COVERAGE" in r["reasons"] for r in readiness["observations"]))

    def test_real_card_contract_separate_markets_no_ranking(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = root / "state.sqlite3"
            State(db)
            bundle = root / "estimate.json"
            body, audit = convert()
            bundle.write_bytes(encode_observation_bundle(body))
            rows, _ = load_observations(bundle)
            self.assertEqual(len(rows), 24)
            manifest = RegistryManifest(SourceRegistry([]), CanonicalTopicRegistry([
                CanonicalTopic("test-format", "Synthetic", (Alias("en", QUERY),), "synthetic")
            ]), "a" * 64)
            before = db.read_bytes()
            report = market_opportunities.review(date(2026, 12, 21), ("BR", "US"),
                db_path=db, manifest=manifest, topic=QUERY, locale="en", observations_path=bundle)
            self.assertEqual(before, db.read_bytes())
            self.assertEqual(report["market_demand"], "UNKNOWN")
            self.assertFalse(report["ranking_authorized"])
            self.assertEqual(report["network_requests"], 0)
            proposal = report["owner_proposal"]
            self.assertIsNone(proposal["assessment"]["opportunity_score"])
            evidence = proposal["research_evidence"]
            self.assertEqual(evidence["demand"], "UNKNOWN")
            series = evidence["temporal_series"]
            self.assertEqual([s["country"] for s in series], ["BR", "US"])
            for s in series:
                self.assertEqual(s["relative_interest_profile"]["status"], "NOT_APPLICABLE")
                profile = s["published_estimate_profile"]
                self.assertEqual(profile["status"], "DESCRIPTIVE_ESTIMATE_COMPARISON_AVAILABLE")
                self.assertEqual(profile["latest_window"]["period_count"], 6)
                self.assertEqual(profile["consistent_demand"], "UNKNOWN")
                self.assertFalse(profile["ranking_authorized"])
                self.assertEqual(s["metadata_eligible_count"], 0)
                self.assertEqual(s["observation_bundle_sha256"], audit["observation_bundle_sha256"])
            body["observations"].pop(11)
            bundle.write_bytes(encode_observation_bundle(body))
            report = market_opportunities.review(date(2026, 12, 21), ("BR", "US"),
                db_path=db, manifest=manifest, topic=QUERY, locale="en", observations_path=bundle)
            first = report["owner_proposal"]["research_evidence"]["temporal_series"][0]
            self.assertEqual(first["comparability"], "NOT_COMPARABLE")
            self.assertEqual(first["published_estimate_profile"]["status"], "NOT_COMPARABLE")
