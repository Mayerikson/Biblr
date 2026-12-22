"""Synthetic offline integration of persisted search trend evidence."""
import contextlib
from datetime import date, datetime, timedelta, timezone
import io
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from vbp import cli, market_opportunities, source_ingestion, trend_intelligence, trend_observations, opportunity_evidence, source_pilot
from vbp.intelligence_registry import Alias, CanonicalTopic, CanonicalTopicRegistry, SourceRegistry
from vbp.registry_reporting import RegistryManifest
from vbp.state import State

AS_OF = date(2026, 12, 20)
NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
MANIFEST = RegistryManifest(SourceRegistry([]), CanonicalTopicRegistry([
    CanonicalTopic("synthetic-topic", "Synthetic", (
        Alias("pt-BR", "Tema sintético"), Alias("en", "Synthetic topic")), "synthetic"),
]), "a" * 64)


def rss(*terms):
    return ("<rss><channel>" + "".join("<item><title>" + t + "</title></item>" for t in terms)
            + "</channel></rss>").encode()


class MarketOpportunityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / "estado.sqlite3"

    def seed(self):
        state = State(self.path)
        calls = []
        def fake(country):
            calls.append(country)
            return rss("Tema sintético", "Outro termo") if country == "BR" else rss("Synthetic topic")
        with patch("socket.create_connection", side_effect=AssertionError("no network")):
            result = source_ingestion.collect(state, sources=["trends.rss"], geos=["BR", "US"],
                                              network_authorized=True, trend_fetcher=fake, now=NOW)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(calls, ["BR", "US"])

    def review(self, **kw):
        return market_opportunities.review(AS_OF, ["BR", "US"], db_path=self.path, **kw)

    def test_real_ingestion_contract_and_two_way_cards(self):
        self.seed()
        before = self.path.read_bytes()
        with patch("socket.create_connection", side_effect=AssertionError("no network")):
            result = self.review(manifest=MANIFEST, topic="Tema sintético")
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(result["discovery"]["total_cards"], 2)
        card = result["discovery"]["cards"][0]
        self.assertEqual(card["candidate_id"], "topic:synthetic-topic")
        self.assertEqual([s["country"] for s in card["trend_evidence"]], ["BR", "US"])
        self.assertEqual(result["owner_proposal"]["trend_evidence"], card["trend_evidence"])
        self.assertTrue(all(s["demand_volume"] is None for s in card["trend_evidence"]))
        self.assertIsNone(card["assessment"]["opportunity_score"])
        self.assertFalse(result["ranking_authorized"])
        self.assertEqual(result["network_requests"], 0)
        self.assertEqual(result["discovery"]["cards"][1]["market_presence"][1]["status"], "IDENTITY_NOT_RESOLVED_UNKNOWN")

    def test_missing_state_or_table_does_not_create_schema(self):
        with self.assertRaises(ValueError):
            self.review()
        self.assertFalse(self.path.exists())
        state = State(self.path)
        result = self.review(topic="Tema novo")
        self.assertEqual(result["discovery"]["total_cards"], 0)
        self.assertEqual([m["status"] for m in result["markets"]], ["NO_SNAPSHOT_UNKNOWN"] * 2)
        self.assertFalse(result["comparison"]["owner_topic_rejected"])
        with state.conn() as conn:
            self.assertIsNone(conn.execute("SELECT name FROM sqlite_master WHERE name='source_ingestion_observations'").fetchone())

    def test_unmatched_exact_text_is_not_topic_identity(self):
        self.seed()
        result = self.review(topic="Outro termo")
        self.assertEqual(result["discovery"]["total_cards"], 3)
        self.assertEqual(result["owner_proposal"]["trend_evidence"], [])
        self.assertEqual(len(result["owner_proposal"]["identity_review_candidates"]), 1)
        self.assertIsNone(result["owner_proposal"]["assessment"]["opportunity_score"])

    def test_latest_snapshot_and_future_snapshot_not_mixed(self):
        self.seed()
        def fake(country):
            return rss("Outro termo futuro")
        state = State(self.path)
        future = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
        source_ingestion.collect(state, sources=["trends.rss"], geos=["BR"], network_authorized=True,
                                 trend_fetcher=fake, now=future)
        report = self.review()
        self.assertNotIn("Outro termo futuro", json.dumps(report))
        self.assertEqual(report["markets"][0]["items_seen"], 2)

    def test_ambiguous_snapshot_fails_closed(self):
        self.seed()
        with contextlib.closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute("""INSERT INTO source_ingestion_observations
                          SELECT 'synthetic-invalid',source_id,'Invalid synthetic',country,locale,metric,unit,
                          window_start,window_end,collected_at,?,value,coverage,series_id,granularity,details_json
                          FROM source_ingestion_observations WHERE country='BR' LIMIT 1""", ("f" * 64,))
        result = self.review()
        self.assertEqual(result["markets"][0]["status"], "INVALID_OR_AMBIGUOUS_SNAPSHOT_UNKNOWN")
        self.assertEqual(result["markets"][1]["status"], "SNAPSHOT_AVAILABLE")
        self.assertEqual(result["discovery"]["total_cards"], 1)


    def test_bounded_br_us_http_transport_contract(self):
        state = State(self.path)
        requested = []
        def simulated_open(request, *, timeout):
            requested.append((request.full_url, request.get_method(), timeout))
            if request.full_url.endswith("geo=BR"):
                return io.BytesIO(rss("Tema sintético"))
            if request.full_url.endswith("geo=US"):
                return io.BytesIO(rss("Synthetic topic"))
            raise AssertionError("unexpected market")
        with patch("socket.create_connection", side_effect=AssertionError("no network")), \
                patch.object(trend_intelligence.urllib.request, "build_opener",
                             return_value=SimpleNamespace(open=simulated_open)) as opener:
            result = source_ingestion.collect(
                state, sources=["trends.rss"], geos=["BR", "US"],
                network_authorized=True, now=NOW)
        self.assertEqual(requested, [
            ("https://trends.google.com/trending/rss?geo=BR", "GET", 20),
            ("https://trends.google.com/trending/rss?geo=US", "GET", 20)])
        self.assertEqual(opener.call_count, 2)
        self.assertTrue(all(isinstance(call.args[0], trend_intelligence._NoRedirect)
                            for call in opener.call_args_list))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["sources"][0]["metadata"]["markets_succeeded"], 2)
        report = self.review(manifest=MANIFEST)
        self.assertEqual([m["items_seen"] for m in report["markets"]], [1, 1])
        self.assertEqual(report["market_demand"], "UNKNOWN")
        self.assertFalse(report["ranking_authorized"])

    def test_bounded_transport_partial_failure_never_retries(self):
        state = State(self.path)
        requested = []
        def simulated_open(request, *, timeout):
            requested.append(request.full_url)
            if request.full_url.endswith("geo=BR"):
                raise OSError("synthetic transport failure")
            return io.BytesIO(rss("Synthetic topic"))
        with patch("socket.create_connection", side_effect=AssertionError("no network")), \
                patch.object(trend_intelligence.urllib.request, "build_opener",
                             return_value=SimpleNamespace(open=simulated_open)):
            result = source_ingestion.collect(
                state, sources=["trends.rss"], geos=["BR", "US"],
                network_authorized=True, now=NOW)
        self.assertEqual(requested, [
            "https://trends.google.com/trending/rss?geo=BR",
            "https://trends.google.com/trending/rss?geo=US"])
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["sources"][0]["metadata"]["markets_failed"], 1)
        report = self.review()
        self.assertEqual([m["status"] for m in report["markets"]],
                         ["NO_SNAPSHOT_UNKNOWN", "SNAPSHOT_AVAILABLE"])
        self.assertFalse(report["ranking_authorized"])

    def test_retry_same_second_cannot_count_previous_failed_market(self):
        self.seed()
        state = State(self.path)
        def fake(country):
            if country == "BR":
                raise OSError("synthetic failure")
            return rss("Synthetic topic")
        with patch("socket.create_connection", side_effect=AssertionError("offline only")):
            report = source_ingestion.collect(
                state, sources=["trends.rss"], geos=["BR", "US"],
                network_authorized=True, now=NOW, trend_fetcher=fake)
        source = report["sources"][0]
        self.assertEqual(report["status"], "partial")
        self.assertEqual(source["records_seen"], 1)
        self.assertEqual(source["records_new"], 0)
        self.assertEqual(source["metadata"]["market_results"], [
            {"country": "BR", "collection_status": "FAILED", "items_reported": 0,
             "projection_status": "NOT_RUN", "canonical_observations_matched": 0},
            {"country": "US", "collection_status": "OK", "items_reported": 1,
             "projection_status": "CANONICAL_PERSISTENCE_MATCH", "canonical_observations_matched": 1},
        ])
        self.assertEqual(source["metadata"]["markets_with_verified_projection"], 1)
        self.assertNotIn("Synthetic topic", json.dumps(report))
        # Historical snapshots are deliberately still available for review.
        self.assertEqual([m["items_seen"] for m in self.review()["markets"]], [2, 1])
        history = source_ingestion.status(state)["runs"]
        self.assertIn(source["metadata"], [r["metadata"] for r in history])

    def test_same_second_different_payload_pointer_cannot_satisfy_new_capture(self):
        # The existing pointer resolves a same-second tie by snapshot ID.
        # Arrange for the first capture to win that tie deterministically.
        def snapshot_key(term):
            digest = hashlib.sha256(rss(term)).hexdigest()
            return hashlib.sha256(f"BR|{digest}".encode()).hexdigest()[:24]
        first, second = sorted(["Old synthetic", "New synthetic"], key=snapshot_key, reverse=True)
        self.collect_at(NOW, {"BR": [first]})
        with patch("socket.create_connection", side_effect=AssertionError("offline only")):
            report = source_ingestion.collect(
                State(self.path), sources=["trends.rss"], geos=["BR"],
                network_authorized=True, now=NOW, trend_fetcher=lambda c: rss(second))
        source = report["sources"][0]
        self.assertEqual(report["status"], "error")
        self.assertEqual(source["error_code"], "canonical_projection_incomplete")
        self.assertEqual(source["records_seen"], 0)
        self.assertEqual(source["metadata"]["markets_succeeded"], 1)
        self.assertEqual(source["metadata"]["market_results"][0]["projection_status"],
                         "CURRENT_CAPTURE_NOT_PROJECTED")

    def test_same_day_unchanged_payload_has_verified_persistence_not_new_data(self):
        self.seed()
        with patch("socket.create_connection", side_effect=AssertionError("offline only")):
            report = source_ingestion.collect(
                State(self.path), sources=["trends.rss"], geos=["BR", "US"],
                network_authorized=True, now=NOW + timedelta(minutes=1),
                trend_fetcher=lambda c: rss("Tema sintético", "Outro termo") if c == "BR"
                else rss("Synthetic topic"))
        source = report["sources"][0]
        self.assertEqual(report["status"], "ok")
        self.assertEqual(source["records_seen"], 3)
        self.assertEqual(source["records_new"], 0)
        self.assertEqual(source["metadata"]["markets_with_verified_projection"], 2)
        self.assertEqual([m["canonical_observations_matched"] for m in
                          source["metadata"]["market_results"]], [2, 1])
        self.assertFalse(source["metadata"]["source_homologated"])
        self.assertFalse(source["metadata"]["ranking_authorized"])

    def test_ok_transport_without_canonical_write_is_not_success(self):
        with patch("socket.create_connection", side_effect=AssertionError("offline only")), \
                patch.object(source_ingestion, "_record_observations", return_value=0):
            report = source_ingestion.collect(
                State(self.path), sources=["trends.rss"], geos=["BR", "US"],
                network_authorized=True, now=NOW, trend_fetcher=lambda c: rss("Synthetic"))
        source = report["sources"][0]
        self.assertEqual(report["status"], "error")
        self.assertEqual(source["metadata"]["markets_succeeded"], 2)
        self.assertEqual(source["metadata"]["markets_with_verified_projection"], 0)
        self.assertEqual([m["projection_status"] for m in source["metadata"]["market_results"]],
                         ["CANONICAL_PERSISTENCE_MISMATCH"] * 2)

    def collect_at(self, when, feeds):
        state = State(self.path)
        with patch("socket.create_connection", side_effect=AssertionError("no network")):
            result = source_ingestion.collect(
                state, sources=["trends.rss"], geos=list(feeds), network_authorized=True,
                now=when, trend_fetcher=lambda country: rss(*feeds[country]))
        self.assertEqual(result["status"], "ok")

    def test_multiple_days_same_payload_is_not_independent_demand(self):
        self.collect_at(NOW - timedelta(days=2), {"BR": ["Tema sintético"]})
        self.collect_at(NOW, {"BR": ["Tema sintético"], "US": ["Synthetic topic"]})
        before = self.path.read_bytes()
        with patch("socket.create_connection", side_effect=AssertionError("offline only")):
            report = self.review(manifest=MANIFEST, topic="Tema sintético", lookback_days=3)
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(report["temporal_window"]["start_utc"], "2026-12-18")
        br, us = report["owner_proposal"]["temporal_presence"]
        self.assertEqual(br["status"], "MULTIPLE_LISTING_DAYS_SAME_PAYLOAD")
        self.assertEqual(br["listed_dates"], ["2026-12-18", "2026-12-20"])
        self.assertEqual(br["distinct_listing_payloads"], 1)
        self.assertEqual(br["days_without_valid_snapshot_unknown"], 1)
        self.assertEqual(us["status"], "SINGLE_LISTING_DAY")
        self.assertEqual(us["days_without_valid_snapshot_unknown"], 2)
        self.assertEqual(br["consistent_demand"], "UNKNOWN")
        self.assertIsNone(br["demand_volume"])
        self.assertEqual(report["discovery"]["cards"][0]["temporal_presence"],
                         report["owner_proposal"]["temporal_presence"])
        self.assertFalse(report["ranking_authorized"])

    def test_latest_persisted_per_day_and_distinct_payloads_without_gap_imputation(self):
        self.collect_at(NOW - timedelta(days=4), {"BR": ["Tema sintético"]})
        self.collect_at(NOW - timedelta(days=3), {"BR": ["Tema sintético", "A"]})
        self.collect_at(NOW - timedelta(days=2, hours=1), {"BR": ["Tema sintético"]})
        self.collect_at(NOW - timedelta(days=2), {"BR": ["Unrelated"]})
        self.collect_at(NOW, {"BR": ["Tema sintético", "B"]})
        self.collect_at(NOW + timedelta(days=1), {"BR": ["Tema sintético", "Future"]})
        report = self.review(manifest=MANIFEST, topic="Tema sintético", lookback_days=4)
        br = report["owner_proposal"]["temporal_presence"][0]
        self.assertEqual(br["status"], "MULTIPLE_LISTING_DAYS_DISTINCT_PAYLOADS")
        self.assertEqual(br["listed_dates"], ["2026-12-17", "2026-12-20"])
        self.assertEqual(br["listing_day_count"], 2)
        self.assertEqual(br["distinct_listing_payloads"], 2)
        self.assertEqual(br["not_listed_snapshot_days_unknown"], 1)
        self.assertEqual(br["days_without_valid_snapshot_unknown"], 1)
        self.assertEqual(report["market_demand"], "UNKNOWN")
        self.assertNotIn("Future", json.dumps(report))

    def test_historical_curated_proposal_not_in_latest_and_unknown_unresolved(self):
        self.collect_at(NOW - timedelta(days=1), {"BR": ["Tema sintético"], "US": ["Synthetic topic"]})
        self.collect_at(NOW, {"BR": ["Outro termo"], "US": ["Other term"]})
        result = self.review(manifest=MANIFEST, topic="Tema sintético", lookback_days=2)
        owner = result["owner_proposal"]
        self.assertEqual(owner["trend_evidence"], [])
        self.assertEqual(owner["trend_evidence_status"], "HISTORICAL_LISTING_LINKED_FOR_REVIEW")
        self.assertEqual([r["listing_day_count"] for r in owner["temporal_presence"]], [1, 1])
        self.assertIsNone(owner["assessment"]["opportunity_score"])
        unknown = self.review(topic="Tema sintético", lookback_days=2)
        self.assertEqual([r["status"] for r in unknown["owner_proposal"]["temporal_presence"]],
                         ["IDENTITY_NOT_RESOLVED_UNKNOWN"] * 2)
        self.assertFalse(unknown["comparison"]["owner_topic_rejected"])
        suggestions = unknown["owner_proposal"]["historical_exact_text_review_candidates"]
        self.assertEqual(len(suggestions), 1)
        self.assertEqual(suggestions[0]["country"], "BR")
        self.assertEqual(suggestions[0]["listed_dates"], ["2026-12-19"])
        self.assertTrue(suggestions[0]["identity_review_required"])
        self.assertEqual(suggestions[0]["match_kind"], "EXACT_TEXT_ONLY_NOT_TOPIC_IDENTITY")
        self.assertIsNone(unknown["owner_proposal"]["assessment"]["opportunity_score"])

    def test_historical_discovery_keeps_curated_candidates_distinct_from_latest(self):
        self.collect_at(NOW - timedelta(days=2), {"BR": ["Tema sintético", "A"]})
        self.collect_at(NOW - timedelta(days=1), {"BR": ["Tema sintético", "B"],
                                                  "US": ["Synthetic topic"]})
        self.collect_at(NOW, {"BR": ["Outro termo"], "US": ["Other term"]})
        before = self.path.read_bytes()
        default = self.review(manifest=MANIFEST, topic="Tema sintético", lookback_days=3)
        self.assertEqual(default["discovery"]["total_cards"], 2)
        self.assertIsNone(default["owner_proposal"]["matches_discovered_candidate_id"])
        with patch("socket.create_connection", side_effect=AssertionError("offline only")):
            report = self.review(manifest=MANIFEST, topic="Tema sintético",
                                 lookback_days=3, include_historical=True)
        self.assertEqual(before, self.path.read_bytes())
        discovery = report["discovery"]
        self.assertEqual(discovery["latest_persisted_candidate_count"], 2)
        self.assertEqual(discovery["historical_only_candidate_count"], 3)
        self.assertEqual(discovery["total_cards"], 5)
        self.assertTrue(all(c["candidate_kind"] == "TREND_REVIEW_CANDIDATE"
                            for c in discovery["cards"][:2]))
        card = discovery["cards"][2]
        self.assertEqual(card["candidate_id"], "topic:synthetic-topic")
        self.assertEqual(card["candidate_kind"], "HISTORICAL_TREND_REVIEW_CANDIDATE")
        self.assertEqual(card["trend_evidence"], [])
        self.assertEqual([s["country"] for s in card["historical_listing_evidence"]], ["BR", "US"])
        self.assertTrue(all(s["collected_at"] == (NOW - timedelta(days=1)).isoformat()
                            for s in card["historical_listing_evidence"]))
        self.assertEqual([r["status"] for r in card["market_presence"]], ["NOT_LISTED_UNKNOWN"] * 2)
        self.assertEqual(card["temporal_presence"][0]["status"],
                         "MULTIPLE_LISTING_DAYS_DISTINCT_PAYLOADS")
        owner = report["owner_proposal"]
        self.assertEqual(owner["matches_discovered_candidate_id"], card["candidate_id"])
        self.assertEqual(owner["trend_evidence"], [])
        self.assertEqual(owner["historical_listing_evidence"], card["historical_listing_evidence"])
        self.assertEqual(owner["trend_evidence_status"], "HISTORICAL_LISTING_LINKED_FOR_REVIEW")
        self.assertIsNone(card["assessment"]["opportunity_score"])
        self.assertEqual(report["network_requests"], 0)
        self.assertFalse(report["ranking_authorized"])
        limited = self.review(manifest=MANIFEST, lookback_days=3,
                              include_historical=True, limit=2)["discovery"]
        self.assertEqual(limited["total_cards"], 5)
        self.assertEqual(limited["cards"], discovery["cards"][:2])

    def test_historical_unresolved_terms_remain_country_scoped(self):
        self.collect_at(NOW - timedelta(days=1), {"BR": ["Shared"], "US": ["Shared"]})
        self.collect_at(NOW, {"BR": ["Current"], "US": ["Current"]})
        report = self.review(topic="Shared", locale="pt-BR", lookback_days=2,
                             include_historical=True)
        older = [c for c in report["discovery"]["cards"]
                 if c["candidate_kind"] == "HISTORICAL_TREND_REVIEW_CANDIDATE"]
        self.assertEqual(len(older), 2)
        self.assertNotEqual(older[0]["candidate_id"], older[1]["candidate_id"])
        self.assertEqual([r["status"] for r in older[0]["market_presence"]],
                         ["NOT_LISTED_UNKNOWN", "IDENTITY_NOT_RESOLVED_UNKNOWN"])
        self.assertEqual([r["status"] for r in older[1]["market_presence"]],
                         ["IDENTITY_NOT_RESOLVED_UNKNOWN", "NOT_LISTED_UNKNOWN"])
        self.assertIsNone(report["owner_proposal"]["matches_discovered_candidate_id"])
        self.assertEqual(report["owner_proposal"]["historical_listing_evidence"], [])

    def test_historical_discovery_excludes_invalid_superseded_outside_and_future_days(self):
        self.collect_at(NOW - timedelta(days=5), {"BR": ["Outside"]})
        self.collect_at(NOW - timedelta(days=2, hours=1), {"BR": ["Superseded"]})
        self.collect_at(NOW - timedelta(days=2), {"BR": ["Invalid"]})
        self.collect_at(NOW - timedelta(days=1), {"BR": ["Valid"]})
        self.collect_at(NOW, {"BR": ["Latest"]})
        self.collect_at(NOW + timedelta(days=1), {"BR": ["Future"]})
        with contextlib.closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute("""INSERT INTO source_ingestion_observations
                         SELECT 'invalid-history',source_id,'Invalid second row',country,locale,
                         metric,unit,window_start,window_end,collected_at,?,value,coverage,
                         series_id,granularity,details_json
                         FROM source_ingestion_observations WHERE query='Invalid'""", ("f" * 64,))
        report = self.review(lookback_days=3, include_historical=True)
        self.assertEqual([c["label"] for c in report["discovery"]["cards"]], ["Latest", "Valid"])
        self.assertEqual(report["temporal_window"]["market_coverage"][0]["invalid_snapshot_dates"],
                         ["2026-12-18"])
        self.assertEqual(report["discovery"]["cards"][1]["market_presence"][1]["status"],
                         "SNAPSHOT_UNAVAILABLE_UNKNOWN")
        with self.assertRaises(ValueError):
            self.review(include_historical="true")

    def test_invalid_latest_daily_snapshot_does_not_fall_back(self):
        self.collect_at(NOW - timedelta(days=1, hours=1), {"BR": ["Tema sintético"]})
        self.collect_at(NOW - timedelta(days=1), {"BR": ["Tema sintético", "B"]})
        self.collect_at(NOW, {"BR": ["Tema sintético"]})
        with contextlib.closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute("""INSERT INTO source_ingestion_observations
                         SELECT 'invalid-day',source_id,'Invalid day',country,locale,metric,unit,
                         window_start,window_end,collected_at,?,value,coverage,series_id,granularity,details_json
                         FROM source_ingestion_observations WHERE country='BR' AND collected_at=?
                         LIMIT 1""", ("f" * 64, (NOW - timedelta(days=1)).isoformat()))
        result = self.review(manifest=MANIFEST, topic="Tema sintético", lookback_days=2)
        br = result["owner_proposal"]["temporal_presence"][0]
        self.assertEqual(br["listed_dates"], ["2026-12-20"])
        self.assertEqual(br["days_without_valid_snapshot_unknown"], 1)
        self.assertEqual(result["temporal_window"]["market_coverage"][0]["invalid_snapshot_dates"],
                         ["2026-12-19"])
        self.assertEqual(br["status"], "SINGLE_LISTING_DAY")

    def test_curated_aliases_count_one_day_and_unresolved_market_stays_separate(self):
        manifest = RegistryManifest(SourceRegistry([]), CanonicalTopicRegistry([
            CanonicalTopic("synthetic-topic", "Synthetic", (
                Alias("pt-BR", "Tema sintético"), Alias("pt-BR", "Outra grafia"),
                Alias("en", "Synthetic topic")), "synthetic"),
        ]), "a" * 64)
        self.collect_at(NOW, {"BR": ["Tema sintético", "Outra grafia", "Exato"],
                              "US": ["Synthetic topic", "Exato"]})
        result = self.review(manifest=manifest, lookback_days=1)
        self.assertEqual(result["discovery"]["total_cards"], 3)
        self.assertEqual(result["discovery"]["cards"][0]["temporal_presence"][0]["listing_day_count"], 1)
        exact = next(c for c in result["discovery"]["cards"] if c["candidate_id"].startswith("term:BR:"))
        self.assertEqual(exact["temporal_presence"][0]["identity_scope"], "EXACT_MARKET_TERM_ONLY")
        self.assertIsNone(exact["temporal_presence"][1]["listing_day_count"])
        self.assertEqual(exact["temporal_presence"][1]["status"], "IDENTITY_NOT_RESOLVED_UNKNOWN")
        limited = self.review(manifest=manifest, limit=1, lookback_days=1)
        self.assertEqual(limited["discovery"]["total_cards"], 3)
        self.assertEqual(limited["discovery"]["returned_cards"], 1)

    def test_lookback_bounds_and_cli(self):
        State(self.path)
        for value in (0, 31, True, 1.5, None):
            with self.assertRaises(ValueError):
                self.review(lookback_days=value)
        with patch.object(cli, "load_config", return_value=SimpleNamespace(workspace=self.root)), \
                patch.object(cli, "_state", side_effect=AssertionError("no State")), \
                patch("socket.create_connection", side_effect=AssertionError("no network")), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            rc = cli.main(["sources", "market-opportunities", "--as-of", AS_OF.isoformat(),
                           "--lookback-days", "3", "--include-historical"])
        self.assertEqual(rc, 3)
        report = json.loads(out.getvalue())
        self.assertEqual(report["temporal_window"]["days"], 3)
        self.assertEqual(report["discovery"]["historical_only_candidate_count"], 0)
        self.assertEqual(report["temporal_window"]["market_coverage"][0]["missing_snapshot_dates"],
                         ["2026-12-18", "2026-12-19", "2026-12-20"])
        self.assertFalse(report["ranking_authorized"])

    def observation(self, day, *, query="Tema sintético", country="BR", locale="pt-BR",
                    digest="b" * 64, value=42, source="trends.csv",
                    metric="relative_search_interest", unit="index_0_100"):
        return {"source_id": source, "query": query, "country": country, "locale": locale,
                "metric": metric, "unit": unit, "window_start": day, "window_end": day,
                "collected_at": NOW.isoformat(), "payload_sha256": digest, "value": value,
                "coverage": "unknown", "series_id": "synthetic-export", "granularity": "day"}

    def bundle(self, rows):
        path = self.root / "observations.json"
        path.write_text(json.dumps({"schema_version": 1, "observations": rows}), encoding="utf-8")
        return path

    def test_same_research_evidence_for_discovery_and_proposal_without_merging_metrics(self):
        self.seed()
        path = self.bundle([
            self.observation("2026-12-17", value=30),
            self.observation("2026-12-18", value=40),
            self.observation("2026-12-19", country="US", query="Synthetic topic", locale="en", value=55),
            self.observation("2026-12-19", digest="c" * 64),
            self.observation("2026-12-19", country="ZZ", source="wikimedia.pageviews",
                             metric="pageviews_user_all_access", unit="views", value=100),
            self.observation("2026-12-19", country="GB"),
            self.observation("2026-12-19", query="Unmapped synthetic"),
        ])
        before = self.path.read_bytes()
        with patch("socket.create_connection", side_effect=AssertionError("offline only")):
            result = self.review(manifest=MANIFEST, topic="Tema sintético", observations_path=path)
        self.assertEqual(self.path.read_bytes(), before)
        owner = result["owner_proposal"]
        first = result["discovery"]["cards"][0]
        self.assertEqual(owner["research_evidence"], first["research_evidence"])
        self.assertEqual(owner["matches_discovered_candidate_id"], first["candidate_id"])
        self.assertEqual(owner["evidence_status"], "CANONICAL_TREND_ITEMS_LISTED")
        series = owner["research_evidence"]["temporal_series"]
        self.assertEqual(len(series), 4)
        self.assertEqual({r["country"] for r in series}, {"BR", "US", "ZZ"})
        comparable = [r for r in series if r["comparability"] == "STRUCTURALLY_COMPARABLE"]
        self.assertEqual(len(comparable), 1)
        self.assertEqual([p["value"] for p in comparable[0]["points"]], [30, 40])
        self.assertEqual(0, comparable[0]["metadata_eligible_count"])
        self.assertEqual(owner["research_evidence"]["demand"], "REVIEW_REQUIRED")
        self.assertEqual(result["market_demand"], "UNKNOWN")
        self.assertEqual(result["research_evidence_summary"]["unattached_observation_rows"], 2)
        self.assertIsNone(owner["assessment"]["opportunity_score"])
        self.assertFalse(result["ranking_authorized"])
        self.assertEqual(owner["assessment"]["dimensions"], {})

    def csv_series(self, header, periods, values, *, geo="BR"):
        query, locale = ("Tema sintético", "pt-BR") if geo == "BR" else ("Synthetic topic", "en")
        payload = (header + "," + query + "\n" + "\n".join(
            f"{period},{value}" for period, value in zip(periods, values, strict=True))).encode("utf-8")
        bundle, audit = trend_observations.convert(payload, kind="csv", geo=geo,
                                                   locale=locale, collected_at=NOW)
        self.assertFalse(audit["ranking_authorized"])
        return bundle["observations"]

    def test_relative_interest_distinguishes_isolated_peak_from_shift_in_median(self):
        self.seed()
        dates = [(AS_OF - timedelta(days=28-i)).isoformat() for i in range(28)]
        spike = self.csv_series("Day", dates, [10]*27 + [100])
        shift = self.csv_series("Day", dates, [10]*14 + [60]*14)
        path = self.bundle(spike + shift)
        before = self.path.read_bytes()
        with patch("socket.create_connection", side_effect=AssertionError("offline only")):
            report = self.review(manifest=MANIFEST, topic="Tema sintético", observations_path=path)
        owner = report["owner_proposal"]
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(owner["research_evidence"], report["discovery"]["cards"][0]["research_evidence"])
        series = owner["research_evidence"]["temporal_series"]
        self.assertEqual(len(series), 2)
        by_peak = {s["relative_interest_profile"]["latest_window"]["max_index"]:
                   s["relative_interest_profile"] for s in series}
        isolated, shifted = by_peak[100], by_peak[60]
        self.assertEqual(isolated["latest_window"]["median_index"], 10)
        self.assertEqual(isolated["latest_window"]["periods_at_max_index"], 1)
        self.assertEqual(isolated["latest_window"]["peak_minus_median_index_points"], 90)
        self.assertEqual(isolated["median_change_index_points"], 0)
        self.assertEqual(shifted["latest_window"]["median_index"], 60)
        self.assertEqual(shifted["latest_window"]["periods_at_max_index"], 14)
        self.assertEqual(shifted["median_change_index_points"], 50)
        for profile in by_peak.values():
            self.assertEqual(profile["status"], "DESCRIPTIVE_COMPARISON_AVAILABLE")
            self.assertEqual(profile["minimum_periods"], 28)
            self.assertEqual(profile["latest_window_end_age_days"], 1)
            self.assertEqual(profile["consistent_demand"], "UNKNOWN")
            self.assertFalse(profile["ranking_authorized"])
        self.assertEqual(report["market_demand"], "UNKNOWN")
        self.assertIsNone(owner["assessment"]["opportunity_score"])
        self.assertFalse(report["recommendation_authorized"])

    def test_relative_interest_profile_short_gapped_censored_and_edition_attention(self):
        State(self.path)
        dates = [(AS_OF - timedelta(days=28-i)).isoformat() for i in range(28)]
        short = self.csv_series("Day", dates[:-1], [20]*27)
        gapped = self.csv_series("Day", dates, [20]*13 + [""] + [20]*14)
        censored = self.csv_series("Day", dates, [20]*13 + ["<1"] + [20]*14)
        wiki = self.observation("2026-12-19", country="ZZ", source="wikimedia.pageviews",
                                metric="pageviews_user_all_access", unit="views", value=100)
        path = self.bundle(short + gapped + censored + [wiki])
        report = self.review(manifest=MANIFEST, topic="Tema sintético", observations_path=path)
        series = report["owner_proposal"]["research_evidence"]["temporal_series"]
        profiles = [s["relative_interest_profile"] for s in series]
        self.assertCountEqual([p["status"] for p in profiles],
                              ["INSUFFICIENT_PERIODS", "NOT_COMPARABLE", "NOT_COMPARABLE", "NOT_APPLICABLE"])
        for profile in profiles:
            self.assertIsNone(profile.get("latest_window"))
            self.assertEqual(profile["consistent_demand"], "UNKNOWN")

    def test_relative_interest_period_windows_and_zero_index_are_descriptive(self):
        State(self.path)
        weeks = [(date(2026, 10, 19) + timedelta(weeks=i)).isoformat() for i in range(8)]
        months = ["2025-12"] + [f"2026-{i:02d}" for i in range(1, 12)]
        weekly = self.csv_series("Week", weeks, [0, 0, 0, 0, 0, 0, 0, 100], geo="US")
        monthly = self.csv_series("Month", months, [5]*6 + [10]*6)
        report = self.review(manifest=MANIFEST, topic="Tema sintético", observations_path=self.bundle(weekly + monthly))
        profiles = {s["granularity"]: s["relative_interest_profile"] for s in
                    report["owner_proposal"]["research_evidence"]["temporal_series"]}
        w, m = profiles["week"], profiles["month"]
        self.assertEqual(w["minimum_periods"], 8)
        self.assertEqual(w["previous_window"]["zero_index_periods"], 4)
        self.assertEqual(w["latest_window"]["positive_index_periods"], 1)
        self.assertEqual(w["median_change_index_points"], 0)
        self.assertEqual(w["latest_window"]["end"], "2026-12-13")
        self.assertEqual(m["minimum_periods"], 12)
        self.assertEqual(m["latest_window"]["end"], "2026-11-30")
        self.assertEqual(m["latest_window_end_age_days"], 20)
        self.assertEqual(m["median_change_index_points"], 5)
        self.assertEqual(m["consistent_demand"], "UNKNOWN")

    def test_monthly_temporal_classification_two_way(self):
        self.seed()
        months = ["2025-12"] + [
            f"2026-{i:02d}" for i in range(1, 12)
        ]
        rows = self.csv_series(
            "Month", months, [10]*11 + [40]
        )
        before = self.path.read_bytes()

        with patch("socket.create_connection",
                   side_effect=AssertionError("offline only")):
            report = self.review(
                manifest=MANIFEST,
                topic="Tema sintético",
                observations_path=self.bundle(rows),
            )

        owner = report["owner_proposal"]
        discovery = report["discovery"]["cards"][0]

        self.assertEqual(
            owner["research_evidence"],
            discovery["research_evidence"],
        )

        series = owner["research_evidence"]["temporal_series"]
        self.assertEqual(len(series), 1)

        temporal = series[0]["temporal_classification"]
        self.assertEqual(temporal["status"], "ASSESSABLE")
        self.assertIn("TRENDING", temporal["classifications"])
        self.assertEqual(temporal["observations"], 12)
        self.assertFalse(temporal["series_combined"])
        self.assertFalse(temporal["source_homologated"])
        self.assertFalse(temporal["ranking_authorized"])
        self.assertIsNone(temporal["predicted_views"])
        self.assertIsNone(temporal["recommendation"])
        self.assertIsNone(owner["assessment"]["opportunity_score"])
        self.assertFalse(report["ranking_authorized"])
        self.assertEqual(before, self.path.read_bytes())

    def test_monthly_temporal_classification_fail_closed(self):
        State(self.path)
        months = ["2025-12"] + [
            f"2026-{i:02d}" for i in range(1, 12)
        ]

        stale = self.csv_series(
            "Month", months[:-1], [10]*11
        )
        censored = self.csv_series(
            "Month", months, [10]*11 + ["<1"]
        )
        short = self.csv_series(
            "Month", months[6:], [10]*5 + [40]
        )
        gapped = self.csv_series(
            "Month", months[:5] + months[6:], [20]*11
        )

        report = self.review(
            manifest=MANIFEST,
            topic="Tema sintético",
            observations_path=self.bundle(
                stale + censored + short + gapped
            ),
        )

        series = report["owner_proposal"][
            "research_evidence"
        ]["temporal_series"]

        self.assertEqual(len(series), 4)

        for item in series:
            temporal = item["temporal_classification"]
            self.assertEqual(
                temporal["status"], "INSUFFICIENT_DATA"
            )
            self.assertEqual(temporal["classifications"], [])
            self.assertFalse(temporal["ranking_authorized"])
            self.assertIsNone(temporal["predicted_views"])

    def write_bundle(self, name, rows):
        path = self.root / name
        path.write_text(json.dumps({"schema_version": 1, "observations": rows}), encoding="utf-8")
        return path

    def test_separate_country_exports_remain_independent_and_order_invariant(self):
        self.seed()
        days = [(AS_OF - timedelta(days=28-i)).isoformat() for i in range(28)]
        br = self.write_bundle("br.json", self.csv_series("Day", days, [10]*28))
        us = self.write_bundle("us.json", self.csv_series("Day", days, [20]*14 + [60]*14, geo="US"))
        before = self.path.read_bytes()
        with patch("socket.create_connection", side_effect=AssertionError("offline only")):
            report = self.review(manifest=MANIFEST, topic="Tema sintético", observations_path=[br, us])
            reversed_report = self.review(manifest=MANIFEST, topic="Tema sintético", observations_path=[us, br])
        self.assertEqual(report, reversed_report)
        self.assertEqual(before, self.path.read_bytes())
        summary = report["research_evidence_summary"]
        digests = sorted(hashlib.sha256(p.read_bytes()).hexdigest() for p in (br, us))
        self.assertEqual(summary["observation_bundle_sha256s"], digests)
        self.assertIsNone(summary["observation_bundle_sha256"])
        self.assertEqual(summary["observation_rows"], 56)
        by_country = {s["country"]:s for s in report["owner_proposal"]["research_evidence"]["temporal_series"]}
        self.assertEqual(set(by_country), {"BR", "US"})
        for country, path in (("BR", br), ("US", us)):
            series = by_country[country]
            self.assertEqual(series["observation_bundle_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(series["period_count"], 28)
            self.assertEqual(series["relative_interest_profile"]["consistent_demand"], "UNKNOWN")
        self.assertEqual(by_country["BR"]["relative_interest_profile"]["median_change_index_points"], 0)
        self.assertEqual(by_country["US"]["relative_interest_profile"]["median_change_index_points"], 40)
        self.assertFalse(report["ranking_authorized"])

    def test_multiple_bundle_cli_and_single_bundle_compatibility(self):
        self.seed()
        br = self.write_bundle("br.json", [self.observation("2026-12-19")])
        us = self.write_bundle("us.json", [self.observation("2026-12-19", country="US",
                                                       locale="en", query="Synthetic topic")])
        base = ["sources", "market-opportunities", "--as-of", AS_OF.isoformat(),
                "--registry", "synthetic.json", "--topic", "Tema sintético", "--observations", str(br)]
        with patch.object(cli, "load_config", return_value=SimpleNamespace(workspace=self.root)), \
                patch.object(cli.registry_reporting, "load_registry_manifest", return_value=MANIFEST), \
                patch("socket.create_connection", side_effect=AssertionError("no network")):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(cli.main(base), 0)
            one = json.loads(out.getvalue())["research_evidence_summary"]
            self.assertEqual(one["observation_bundle_sha256"], hashlib.sha256(br.read_bytes()).hexdigest())
            self.assertEqual(one["observation_bundle_sha256s"], [one["observation_bundle_sha256"]])
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(cli.main(base + ["--observations", str(us)]), 0)
            result = json.loads(out.getvalue())
            self.assertEqual(result["research_evidence_summary"]["observation_rows"], 2)
            self.assertEqual(len(result["owner_proposal"]["research_evidence"]["temporal_series"]), 2)

    def test_multiple_bundles_reject_duplicate_exports_and_bounds(self):
        self.seed()
        row = self.observation("2026-12-19")
        first = self.write_bundle("first.json", [row])
        duplicate = self.write_bundle("changed.json", [{**row, "series_id": "changed", "value": 70}])
        malformed = self.root / "malformed.json"
        malformed.write_text("not JSON")
        for paths in ([first, first], [first, duplicate], [first, malformed], [],
                      [first]*5):
            with self.subTest(paths=len(paths)):
                with self.assertRaises(ValueError):
                    self.review(manifest=MANIFEST, observations_path=paths)
        large = self.write_bundle("large.json", [
            self.observation("2026-12-19", query=f"Synthetic {i}") for i in range(500)])
        with self.assertRaisesRegex(ValueError, "combined observation rows"):
            self.review(manifest=MANIFEST, observations_path=[first, large])
        with self.assertRaises(ValueError):
            self.review(observations_path=[first])

    def test_historical_evidence_available_without_rss_for_curated_owner(self):
        State(self.path)
        bundle = self.bundle([self.observation("2026-12-17"), self.observation("2026-12-18")])
        result = self.review(manifest=MANIFEST, topic="Tema sintético", observations_path=bundle)
        self.assertEqual(result["discovery"]["total_cards"], 0)
        owner = result["owner_proposal"]
        self.assertEqual(owner["evidence_status"], "NO_CANONICAL_TREND_EVIDENCE_UNKNOWN")
        self.assertEqual(owner["research_evidence"]["temporal_series"][0]["period_count"], 2)
        self.assertEqual(owner["temporal_presence"][0]["status"], "NO_VALID_SNAPSHOT_UNKNOWN")
        self.assertEqual(result["market_demand"], "UNKNOWN")
        self.assertFalse(result["comparison"]["owner_topic_rejected"])
        self.assertIsNone(owner["assessment"]["opportunity_score"])

    def test_receipt_explicit_opt_in_default_state_and_bibliography_is_not_demand(self):
        self.seed()
        plan = source_pilot.build_plan(AS_OF, second_source=source_pilot.CROSSREF)
        request = plan.requests[1]
        manifest = RegistryManifest(SourceRegistry([]), CanonicalTopicRegistry([
            CanonicalTopic("synthetic-topic", "Synthetic", (
                Alias("pt-BR", plan.requests[0].term), Alias("pt-BR", "Tema sintético"),
                Alias("en", "Synthetic topic")), "synthetic"),
        ]), "a" * 64)
        receipt = {"status": "RECEIPT_PARTIAL", "verified_successful_captures": 1,
                   "captures": [{"id": request.id, "source_id": request.source_id,
                                 "evidence": {"capture_sha256": "a" * 64,
                                              "request_sha256": request.request_sha256,
                                              "payload_sha256": "b" * 64,
                                              "captured_at": NOW.isoformat(),
                                              "converted": [{"doi": "10.9999/synthetic",
                                                             "title": "Synthetic", "type": "journal-article"}]}}]}
        with patch.object(opportunity_evidence.source_pilot_diagnostics, "verify_receipt",
                          return_value=receipt) as verify, \
                patch("socket.create_connection", side_effect=AssertionError("offline only")):
            no_pilot = self.review(manifest=manifest, topic="Tema sintético")
            verify.assert_not_called()
            self.assertEqual(no_pilot["research_evidence_summary"]["pilot_receipt_status"], "NOT_PROVIDED")
            report = self.review(manifest=manifest, topic="Tema sintético", pilot_as_of=AS_OF)
            verify.assert_called_once_with(AS_OF, db_path=self.path, include_evidence=True)
            owner = report["owner_proposal"]
            self.assertEqual(owner["research_evidence"], report["discovery"]["cards"][0]["research_evidence"])
            self.assertEqual(owner["research_evidence"]["bibliographic_candidate_count"], 1)
            self.assertEqual(owner["research_evidence"]["factual_feasibility"], "RELEVANCE_REVIEW_REQUIRED")
            self.assertEqual(owner["research_evidence"]["demand"], "UNKNOWN")
            self.assertEqual(report["research_evidence_summary"]["pilot_receipt_status"], "RECEIPT_PARTIAL")
            self.assertFalse(report["ranking_authorized"])
            unknown = self.review(manifest=MANIFEST, topic="Tema sintético", pilot_as_of=AS_OF,
                                  pilot_db=self.root / "alternate.sqlite")
            self.assertEqual(verify.call_args.kwargs["db_path"], self.root / "alternate.sqlite")
            self.assertEqual(unknown["research_evidence_summary"]["unattached_pilot_captures"], 1)
            self.assertEqual(unknown["owner_proposal"]["research_evidence"]["bibliography"], [])

    def test_evidence_inputs_fail_closed_without_registry_or_valid_receipt(self):
        State(self.path)
        before = self.path.read_bytes()
        bundle = self.bundle([self.observation("2026-12-17")])
        for changes in (
            {"observations_path": bundle},
            {"pilot_as_of": AS_OF},
            {"manifest": MANIFEST, "pilot_db": self.path},
            {"manifest": MANIFEST, "pilot_as_of": AS_OF + timedelta(days=1)},
            {"manifest": MANIFEST, "pilot_as_of": AS_OF},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.review(**changes)
        self.assertEqual(self.path.read_bytes(), before)
        with patch.object(opportunity_evidence.source_pilot_diagnostics, "verify_receipt",
                          side_effect=ValueError("tampered receipt")):
            with self.assertRaises(ValueError):
                self.review(manifest=MANIFEST, pilot_as_of=AS_OF)
        duplicate = self.bundle([self.observation("2026-12-17")] * 2)
        with self.assertRaises(ValueError):
            self.review(manifest=MANIFEST, observations_path=duplicate)

    def test_exact_text_not_linked_to_unresolved_proposal(self):
        self.seed()
        bundle = self.bundle([self.observation("2026-12-17", query="Outro termo")])
        result = self.review(manifest=MANIFEST, topic="Outro termo", observations_path=bundle)
        self.assertEqual(result["owner_proposal"]["research_evidence"]["temporal_series"], [])
        self.assertEqual(result["research_evidence_summary"]["unattached_observation_rows"], 1)
        self.assertEqual(result["owner_proposal"]["evidence_status"], "TOPIC_IDENTITY_REVIEW_REQUIRED")
        self.assertFalse(result["comparison"]["owner_topic_rejected"])

    def test_free_proposal_can_inspect_exact_historical_query_without_identity(self):
        State(self.path)
        dates = [(AS_OF - timedelta(days=28-i)).isoformat() for i in range(28)]
        payload = ("Day,Outro termo: (Brazil)\n" + "\n".join(
            f"{day},{10 if i < 14 else 60}" for i, day in enumerate(dates))).encode("utf-8")
        body, _ = trend_observations.convert(payload, kind="csv", geo="BR",
                                             locale="pt-BR", collected_at=NOW)
        path = self.bundle(body["observations"])
        before = self.path.read_bytes()
        with patch("socket.create_connection", side_effect=AssertionError("offline only")):
            report = self.review(manifest=MANIFEST, topic="Outro termo", observations_path=path)
        owner = report["owner_proposal"]
        self.assertEqual(owner["identity"]["status"], "UNRESOLVED")
        self.assertEqual(owner["research_evidence"]["temporal_series"], [])
        self.assertEqual(owner["research_evidence"]["demand"], "UNKNOWN")
        self.assertEqual(report["research_evidence_summary"]["unattached_observation_rows"], 28)
        series, = owner["historical_exact_query_review_series"]
        self.assertEqual(series["match_kind"], "EXACT_QUERY_ONLY_NOT_TOPIC_IDENTITY")
        self.assertTrue(series["identity_review_required"])
        self.assertEqual(series["country"], "BR")
        self.assertEqual(series["locale"], "pt-BR")
        self.assertEqual(series["relative_interest_profile"]["median_change_index_points"], 50)
        self.assertEqual(series["metadata_eligible_count"], 0)
        self.assertFalse(series["ranking_authorized"])
        self.assertEqual(series["observation_bundle_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertIsNone(owner["assessment"]["opportunity_score"])
        self.assertFalse(report["recommendation_authorized"])
        self.assertEqual(self.path.read_bytes(), before)

    def test_literal_preview_separates_market_locale_exports_and_future_capture(self):
        State(self.path)
        base = self.observation("2026-12-17", query="Outro termo")
        path = self.bundle([
            base, {**base, "country": "US"}, {**base, "country": "US", "locale": "en"},
            {**base, "country": "GB"}, {**base, "query": "outro termo"},
            {**base, "query": "Outro termo distinto"},
            {**base, "series_id": "future", "collected_at": (NOW + timedelta(days=1)).isoformat()},
            {**base, "source_id": "wikimedia.pageviews", "country": "ZZ",
             "metric": "pageviews_user_all_access", "unit": "views"},
            {**base, "source_id": "unsupported"},
        ])
        other = self.write_bundle("other.json", [{**base, "payload_sha256": "c" * 64,
                                                 "window_start": "2026-12-18",
                                                 "window_end": "2026-12-18"}])
        report = self.review(manifest=MANIFEST, topic="Outro termo", observations_path=[other, path])
        series = report["owner_proposal"]["historical_exact_query_review_series"]
        self.assertEqual(sorted(s["country"] for s in series), ["BR", "BR", "US"])
        self.assertTrue(all(s["period_count"] == 1 for s in series))
        self.assertTrue(all(s["locale"] == "pt-BR" and s["query"] == "Outro termo" for s in series))
        self.assertEqual(report["research_evidence_summary"]["unattached_observation_rows"], 10)
        self.assertEqual(report["owner_proposal"]["research_evidence"]["temporal_series"], [])
        self.assertEqual(self.review(manifest=MANIFEST, topic="Tema sintético",
                                    observations_path=path)["owner_proposal"]["historical_exact_query_review_series"], [])
        self.assertIsNone(self.review(manifest=MANIFEST, observations_path=path)["owner_proposal"])

    def test_cli_optional_evidence_arguments_and_bad_date(self):
        State(self.path)
        bundle = self.bundle([self.observation("2026-12-19")])
        base = ["sources", "market-opportunities", "--as-of", AS_OF.isoformat(),
                "--registry", "synthetic.json", "--topic", "Tema sintético",
                "--observations", str(bundle)]
        with patch.object(cli, "load_config", return_value=SimpleNamespace(workspace=self.root)), \
                patch.object(cli.registry_reporting, "load_registry_manifest", return_value=MANIFEST), \
                patch.object(cli, "_state", side_effect=AssertionError("no State")), \
                patch("socket.create_connection", side_effect=AssertionError("no network")), \
                contextlib.redirect_stdout(io.StringIO()) as out, \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(cli.main(base), 3)
            result = json.loads(out.getvalue())
            self.assertEqual(result["research_evidence_summary"]["observation_rows"], 1)
            self.assertEqual(result["owner_proposal"]["research_evidence"]["temporal_series"][0]["period_count"], 1)
            self.assertEqual(cli.main(base + ["--pilot-as-of", "20261220"]), 2)
            self.assertEqual(cli.main(base + ["--pilot-db", str(self.path)]), 2)
            self.assertNotIn(str(self.root), err.getvalue())

    def test_cli_no_state_creation_no_network(self):
        State(self.path)
        args = ["sources", "market-opportunities", "--as-of", AS_OF.isoformat()]
        with patch.object(cli, "load_config", return_value=SimpleNamespace(workspace=self.root)), \
                patch.object(cli, "_state", side_effect=AssertionError("no State")), \
                patch("socket.create_connection", side_effect=AssertionError("no network")), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            rc = cli.main(args)
        self.assertEqual(rc, 3)
        self.assertEqual(json.loads(out.getvalue())["network_requests"], 0)
        for countries in ([], ["BR", "BR"], ["BR", "US", "IN"], ["XX"]):
            with self.assertRaises(ValueError):
                market_opportunities.review(AS_OF, countries, db_path=self.path)


if __name__ == "__main__":
    unittest.main()
