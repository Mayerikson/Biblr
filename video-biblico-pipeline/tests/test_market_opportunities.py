"""Synthetic offline integration of persisted search trend evidence."""
import contextlib
from datetime import date, datetime, timezone
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from vbp import cli, market_opportunities, source_ingestion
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
        with sqlite3.connect(self.path) as conn:
            conn.execute("""INSERT INTO source_ingestion_observations
                          SELECT 'synthetic-invalid',source_id,'Invalid synthetic',country,locale,metric,unit,
                          window_start,window_end,collected_at,?,value,coverage,series_id,granularity,details_json
                          FROM source_ingestion_observations WHERE country='BR' LIMIT 1""", ("f" * 64,))
        result = self.review()
        self.assertEqual(result["markets"][0]["status"], "INVALID_OR_AMBIGUOUS_SNAPSHOT_UNKNOWN")
        self.assertEqual(result["markets"][1]["status"], "SNAPSHOT_AVAILABLE")
        self.assertEqual(result["discovery"]["total_cards"], 1)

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
