"""Synthetic, topic-neutral tests for the two editorial intake modes."""
import contextlib
from datetime import date, datetime, timezone, timedelta
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from vbp import cli, country_opportunities as opp, wikimedia_country_discovery as geo, source_pilot, opportunity_evidence
from vbp.intelligence_registry import Alias, CanonicalTopic, CanonicalTopicRegistry, SourceRegistry
from vbp.registry_reporting import RegistryManifest


AS_OF = date(2026, 12, 20)
STAMP = datetime(2026, 12, 20, tzinfo=timezone.utc)
# Invented examples spanning different possible subject categories.
MANIFEST = RegistryManifest(SourceRegistry([]), CanonicalTopicRegistry([
    CanonicalTopic("synthetic-astronomy", "Synthetic scientific topic", (
        Alias("pt-BR", "Astronomia sintética"), Alias("en", "Synthetic astronomy")), "synthetic"),
    CanonicalTopic("synthetic-history", "Synthetic historical topic", (
        Alias("pt-BR", "História sintética"),), "synthetic"),
    CanonicalTopic("synthetic-collision-a", "Synthetic ambiguous A", (Alias("en", "Synthetic collision"),), "synthetic"),
    CanonicalTopic("synthetic-collision-b", "Synthetic ambiguous B", (Alias("en", "Synthetic collision"),), "synthetic"),
    CanonicalTopic("synthetic-unlisted", "Synthetic topic without a listed page", (
        Alias("pt-BR", "Artes sintéticas"),), "synthetic"),
]), "a" * 64)


def article(title, project, rank, views):
    return {"article": title, "project": project, "rank": rank, "views_ceil": views}


def write_fixture(root, country, articles):
    packet = geo.plan(AS_OF, [country])
    day = date.fromisoformat(packet["day"])
    data = {"items": [{"country": country, "access": geo.ACCESS, "year": f"{day:%Y}",
                       "month": f"{day:%m}", "day": f"{day:%d}", "articles": articles}]}
    path = root / packet["requests"][0]["fixture"]
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


class CountryOpportunityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.br = write_fixture(self.root, "BR", [
            article("Astronomia_sintética", "pt.wikipedia", 1, 9000),
            article("Synthetic_astronomy", "en.wikipedia", 4, 5000),
            article("História_sintética", "pt.wikipedia", 8, 2000),
            article("Synthetic_collision", "en.wikipedia", 5, 4400),
            article("Synthetic_unmapped", "en.wikipedia", 6, 4000),
        ])
        self.us = write_fixture(self.root, "US", [
            article("Synthetic_astronomy", "en.wikipedia", 2, 7000),
            article("Synthetic_collision", "en.wikipedia", 4, 3000),
        ])

    def replay(self, **kwargs):
        args = {"captured_at": STAMP, "manifest": MANIFEST, **kwargs}
        return opp.replay_briefs(AS_OF, ["BR", "US"], self.root, **args)

    def test_discovery_groups_identity_without_merging_metrics(self):
        report = self.replay()
        self.assertEqual(report["discovery"]["page_candidates_observed"], 5)
        self.assertEqual(report["discovery"]["canonical_topics_with_listed_pages"], 2)
        self.assertEqual(report["discovery"]["unresolved_page_candidates"], 2)
        cards = report["discovery"]["cards"]
        self.assertEqual(len(cards), 4)
        astronomy = cards[0]
        self.assertEqual(astronomy["candidate_id"], "topic:synthetic-astronomy")
        self.assertEqual(astronomy["page_count"], 2)
        english = next(p for p in astronomy["pages"] if p["project"] == "en.wikipedia")
        portuguese = next(p for p in astronomy["pages"] if p["project"] == "pt.wikipedia")
        self.assertEqual([x["views_ceil"] for x in english["country_evidence"]], [5000, 7000])
        self.assertEqual(portuguese["country_evidence"][1]["status"], "NOT_LISTED_UNKNOWN")
        self.assertIsNone(portuguese["country_evidence"][1]["views_ceil"])
        self.assertEqual(report["discovery"]["ordering"], "canonical_topic_id_then_exact_page_identity_not_ranked")
        for card in cards:
            self.assertEqual(card["assessment"]["status"], "INSUFFICIENT_DATA")
            self.assertIsNone(card["assessment"]["opportunity_score"])
            self.assertIsNone(card["assessment"]["source_coverage"])
            self.assertEqual(card["assessment"]["dimensions"], {})
            self.assertEqual(card["advice"], "RESEARCH_MORE")
            self.assertEqual(len(card["conditions_to_reconsider"]), 9)
        self.assertEqual(report["network_requests"], 0)
        for flag in ("ranking_authorized", "source_homologated", "live_authorized", "recommendation_authorized"):
            self.assertIs(report[flag], False)
        self.assertIsNone(report["discovery"]["recommendation"])

    def test_owner_and_discovery_use_same_evaluator_even_when_card_paginated(self):
        report = self.replay(topic="História sintética", limit=1)
        owner = report["owner_proposal"]
        self.assertEqual(owner["matches_discovered_candidate_id"], "topic:synthetic-history")
        self.assertEqual(owner["candidate_kind"], "OWNER_PROPOSAL")
        self.assertEqual(owner["page_count"], 1)
        discovered = report["discovery"]["cards"][0]
        self.assertNotEqual(owner["candidate_id"], discovered["candidate_id"])
        self.assertTrue(owner["assessment"]["owner_selected"])
        self.assertFalse(discovered["assessment"]["owner_selected"])
        self.assertEqual(owner["assessment"]["weights_version"], discovered["assessment"]["weights_version"])
        self.assertEqual(owner["assessment"]["missing_dimensions"], discovered["assessment"]["missing_dimensions"])
        self.assertEqual(report["comparison"]["status"], "INSUFFICIENT_DATA")
        self.assertFalse(report["comparison"]["owner_topic_rejected"])
        self.assertIsNone(report["comparison"]["recommended_topic"])
        self.assertEqual(report["discovery"]["next_offset"], 1)

    def test_free_topic_not_listed_not_rejected_and_unregistered_title_is_not_proven(self):
        for topic, locale, expected, possible in (
                ("Tema novo fora do cadastro", "pt-BR", "UNRESOLVED", 0),
                ("Artes sintéticas", "pt-BR", "MATCHED", 0),
                ("Synthetic unmapped", "en", "UNRESOLVED", 1),
                ("Synthetic collision", "en", "AMBIGUOUS", 1)):
            with self.subTest(topic=topic):
                report = self.replay(topic=topic, locale=locale)
                card = report["owner_proposal"]
                self.assertEqual(card["identity"]["status"], expected)
                self.assertEqual(card["page_count"], 0)
                self.assertEqual(len(card["identity_review_candidates"]), possible)
                self.assertIsNone(card["assessment"]["opportunity_score"])
                self.assertEqual(card["advice"], "RESEARCH_MORE")
                self.assertFalse(report["comparison"]["owner_topic_rejected"])
        unregistered = self.replay(manifest=None, topic="Synthetic astronomy", locale="en")
        self.assertEqual(unregistered["discovery"]["canonical_topics_with_listed_pages"], 0)
        self.assertEqual(unregistered["owner_proposal"]["identity"]["status"], "REGISTRY_NOT_PROVIDED")
        self.assertEqual(unregistered["owner_proposal"]["page_count"], 0)
        self.assertEqual(len(unregistered["owner_proposal"]["identity_review_candidates"]), 1)

    def test_missing_and_corrupt_fixture_unknown_and_deterministic_pagination(self):
        first = self.replay(limit=2)
        second = self.replay(limit=2, offset=first["discovery"]["next_offset"])
        all_cards = self.replay()["discovery"]["cards"]
        self.assertEqual(first["discovery"]["cards"] + second["discovery"]["cards"], all_cards)
        self.assertIsNone(second["discovery"]["next_offset"])
        self.us.write_bytes(b"invalid")
        report = self.replay(topic="Astronomia sintética")
        self.assertEqual(report["replay_status"], "PARTIAL")
        self.assertEqual(report["country_lists"][1]["status"], "FIXTURE_UNAVAILABLE_OR_INVALID")
        for page in report["owner_proposal"]["pages"]:
            self.assertEqual(page["country_evidence"][1]["status"], "COUNTRY_LIST_UNAVAILABLE_UNKNOWN")
            self.assertIsNone(page["country_evidence"][1]["views_ceil"])
        self.br.unlink()
        report = self.replay(topic="Astronomia sintética")
        self.assertEqual(report["discovery"]["total_cards"], 0)
        self.assertEqual(report["owner_proposal"]["page_count"], 0)
        self.assertFalse(report["comparison"]["owner_topic_rejected"])

    def observation(self, day, *, query="Astronomia sintética", country="BR",
                    digest="b" * 64, value=42, source="trends.csv",
                    metric="relative_search_interest", unit="index_0_100"):
        return {"source_id": source, "query": query, "country": country, "locale": "pt-BR",
                "metric": metric, "unit": unit, "window_start": day, "window_end": day,
                "collected_at": STAMP.isoformat(), "payload_sha256": digest,
                "value": value, "coverage": "unknown", "series_id": "synthetic-export",
                "granularity": "day"}

    def bundle(self, rows):
        path = self.root / "observations.json"
        path.write_text(json.dumps({"schema_version": 1, "observations": rows}), encoding="utf-8")
        return path

    def test_separate_observation_bundles_use_shared_evidence_projection(self):
        br = self.bundle([self.observation("2026-12-19", value=30)])
        private_br = self.root / "br.json"
        br.rename(private_br)
        us = self.bundle([self.observation("2026-12-19", country="US", value=55,
                                           digest="c" * 64)])
        report = self.replay(topic="Astronomia sintética", observations_path=[private_br, us])
        evidence = report["owner_proposal"]["research_evidence"]
        self.assertEqual(evidence, report["discovery"]["cards"][0]["research_evidence"])
        self.assertEqual({s["country"] for s in evidence["temporal_series"]}, {"BR", "US"})
        self.assertEqual(report["research_evidence_summary"]["observation_rows"], 2)
        self.assertFalse(report["ranking_authorized"])

    def test_ambiguous_owner_query_is_previewed_but_not_attached(self):
        row = {**self.observation("2026-12-17", query="Synthetic collision", country="US"),
               "locale": "en"}
        path = self.bundle([row, {**row, "window_start": "2026-12-18", "window_end": "2026-12-18"}])
        report = self.replay(topic="Synthetic collision", locale="en", observations_path=path)
        owner = report["owner_proposal"]
        self.assertEqual(owner["identity"]["status"], "AMBIGUOUS")
        self.assertEqual(owner["research_evidence"]["temporal_series"], [])
        series, = owner["historical_exact_query_review_series"]
        self.assertEqual(series["match_kind"], "EXACT_QUERY_ONLY_NOT_TOPIC_IDENTITY")
        self.assertEqual(series["period_count"], 2)
        self.assertEqual(series["metadata_eligible_count"], 0)
        self.assertIn("TOPIC_AMBIGUOUS", series["readiness_reasons"])
        self.assertEqual(report["research_evidence_summary"]["unattached_observation_rows"], 2)
        self.assertTrue(all(not c["research_evidence"]["temporal_series"] for c in report["discovery"]["cards"]))
        self.assertIsNone(owner["assessment"]["opportunity_score"])
        self.assertFalse(report["ranking_authorized"])

    def test_series_shared_by_owner_and_discovery_but_not_scored(self):
        path = self.bundle([self.observation("2026-12-17", value=30),
                            self.observation("2026-12-18", value=40),
                            self.observation("2026-12-19", country="US", value=55),
                            self.observation("2026-12-19", digest="c" * 64),
                            self.observation("2026-12-19", country="ZZ", source="wikimedia.pageviews",
                                             metric="pageviews_user_all_access", unit="views"),
                            self.observation("2026-12-19", query="Unmapped synthetic")])
        report = self.replay(topic="Astronomia sintética", observations_path=path)
        owner = report["owner_proposal"]
        evidence = owner["research_evidence"]
        self.assertEqual(evidence, report["discovery"]["cards"][0]["research_evidence"])
        self.assertEqual(len(evidence["temporal_series"]), 4)
        comparable = [s for s in evidence["temporal_series"]
                      if s["comparability"] == "STRUCTURALLY_COMPARABLE"]
        self.assertEqual(len(comparable), 1)
        self.assertEqual([p["value"] for p in comparable[0]["points"]], [30, 40])
        self.assertEqual(comparable[0]["metadata_eligible_count"], 0)
        self.assertEqual(comparable[0]["verification"], "LOCAL_MANIFEST_METADATA_ONLY")
        self.assertEqual(report["research_evidence_summary"]["unattached_observation_rows"], 1)
        self.assertIsNone(owner["assessment"]["opportunity_score"])
        self.assertEqual(owner["assessment"]["dimensions"], {})
        self.assertFalse(report["ranking_authorized"])

    def test_gaps_missing_bogus_and_future_values_never_comparable(self):
        for rows, reason in (
                ([self.observation("2026-12-15"), self.observation("2026-12-17")], "GAP_OR_OVERLAP"),
                ([self.observation("2026-12-17"), self.observation("2026-12-18", value=None)], "MISSING_OR_INVALID_VALUE"),
                ([self.observation("2026-12-17"), self.observation("2026-12-18", value=101)], "MISSING_OR_INVALID_VALUE"),
                ([self.observation("2026-12-19"), self.observation("2026-12-20")], "INCOMPLETE_OR_FUTURE_WINDOW"),
                ([self.observation("2026-12-17", source="crossref.works"), self.observation("2026-12-18", source="crossref.works")],
                 "UNSUPPORTED_METRIC_SEMANTICS")):
            with self.subTest(reason=reason):
                card = self.replay(topic="Astronomia sintética", observations_path=self.bundle(rows))["owner_proposal"]
                series = card["research_evidence"]["temporal_series"][0]
                self.assertEqual(series["comparability"], "NOT_COMPARABLE")
                self.assertIn(reason, series["comparability_blockers"])
                self.assertIsNone(card["assessment"]["opportunity_score"])

    def test_bibliography_only_via_verified_receipt_and_curated_alias(self):
        plan = source_pilot.build_plan(AS_OF, second_source=source_pilot.CROSSREF)
        request = plan.requests[1]
        alias = plan.requests[0].term
        manifest = RegistryManifest(SourceRegistry([]), CanonicalTopicRegistry([
            CanonicalTopic("synthetic-linked", "Synthetic fixture identity",
                           (Alias("pt-BR", alias), Alias("pt-BR", "Tema vinculado")), "synthetic"),
        ]), "a" * 64)
        captured = {"capture_sha256": "a" * 64, "request_sha256": request.request_sha256,
                    "payload_sha256": "b" * 64, "captured_at": STAMP.isoformat(),
                    "pilot_topic_id": request.topic_id,
                    "converted": [{"doi": "10.9999/synthetic", "title": "Synthetic", "type": "journal-article"}]}
        receipt = {"status": "RECEIPT_PASS", "verified_successful_captures": 1,
                   "captures": [{"id": request.id, "source_id": request.source_id,
                                 "raw_payload_reverified": False, "evidence": captured}]}
        with patch.object(opportunity_evidence.source_pilot_diagnostics, "verify_receipt", return_value=receipt) as verify:
            report = self.replay(topic="Tema vinculado", manifest=manifest,
                                 pilot_db=self.root / "example.sqlite3", pilot_as_of=AS_OF)
            verify.assert_called_once_with(AS_OF, db_path=self.root / "example.sqlite3", include_evidence=True)
            card = report["owner_proposal"]
            self.assertEqual(card["research_evidence"]["bibliographic_candidate_count"], 1)
            self.assertEqual(card["research_evidence"]["factual_feasibility"], "RELEVANCE_REVIEW_REQUIRED")
            self.assertEqual(card["research_evidence"]["demand"], "UNKNOWN")
            self.assertIsNone(card["assessment"]["opportunity_score"])
            self.assertEqual(card["assessment"]["dimensions"], {})
            unknown = self.replay(topic="Tema livre", pilot_db=self.root / "example.sqlite3", pilot_as_of=AS_OF)
            self.assertEqual(unknown["research_evidence_summary"]["unattached_pilot_captures"], 1)
            self.assertEqual(unknown["owner_proposal"]["research_evidence"]["bibliography"], [])
        with patch.object(opportunity_evidence.source_pilot_diagnostics, "verify_receipt", side_effect=ValueError("tamper")):
            with self.assertRaises(ValueError):
                self.replay(pilot_db=self.root / "example.sqlite3", pilot_as_of=AS_OF)

    def test_invalid_evidence_inputs_fail_closed(self):
        for changes in ({"pilot_db": self.root / "missing.sqlite"}, {"pilot_as_of": AS_OF},
                        {"pilot_db": self.root / "missing.sqlite", "pilot_as_of": AS_OF + timedelta(days=1)},
                        {"manifest": None, "observations_path": self.bundle([])}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.replay(**changes)
        path = self.bundle([self.observation("2026-12-17")] * 2)
        with self.assertRaises(ValueError):
            self.replay(observations_path=path)

    def pilot_receipt(self, partial=False):
        plan = source_pilot.build_plan(AS_OF, second_source=source_pilot.CROSSREF)
        captures = []
        for req in plan.requests[:1] if partial else plan.requests:
            captures.append({
                "id": req.id, "source_id": req.source_id,
                "raw_payload_reverified": req.source_id == source_pilot.WIKI,
                **({"observations": 14, "missing_days": 0}
                   if req.source_id == source_pilot.WIKI else {"bibliographic_records": 3}),
                "unrequested_private_data": "DO_NOT_PROJECT_SYNTHETIC_PRIVATE",
            })
        return {"status": "RECEIPT_PARTIAL" if partial else "RECEIPT_PASS",
                "verified_successful_captures": len(captures),
                "reserved_attempts": 2 if partial else 4,
                "ledger_chronology_verified": True, "captures": captures}

    def test_pilot_review_without_geography_or_registry(self):
        receipt = self.pilot_receipt()
        with patch.object(opp.source_pilot_diagnostics, "verify_receipt", return_value=receipt) as verify, \
                patch.object(opp.geo, "replay", side_effect=AssertionError("no geographic fixture")), \
                patch("socket.create_connection", side_effect=AssertionError("no network")):
            report = opp.pilot_briefs(AS_OF, db_path=self.root / "synthetic.sqlite", topic="Tema livre")
        verify.assert_called_once_with(AS_OF, db_path=self.root / "synthetic.sqlite")
        self.assertEqual(report["verified_successful_captures"], 4)
        self.assertEqual(report["geographic_discovery"], "NOT_RUN")
        self.assertEqual(len(report["pilot_subjects"]), 2)
        self.assertEqual(report["market_demand"], "UNKNOWN")
        self.assertIsNone(report["actual_audience_market"])
        for card in report["pilot_subjects"]:
            self.assertEqual(card["candidate_kind"], "PILOT_REVIEW_SUBJECT")
            self.assertTrue(card["identity_review_required"])
            wiki, crossref = card["pilot_evidence"]
            self.assertEqual(wiki["temporal_status"], "COMPLETE_VERIFIED_DAILY_WINDOW")
            self.assertEqual(wiki["observations"], 14)
            self.assertTrue(wiki["raw_payload_reverified"])
            self.assertEqual(crossref["bibliographic_records"], 3)
            self.assertFalse(crossref["raw_payload_reverified"])
            self.assertEqual(crossref["relevance"], "REVIEW_REQUIRED")
            self.assertIsNone(card["assessment"]["opportunity_score"])
        self.assertNotIn("DO_NOT_PROJECT_SYNTHETIC_PRIVATE", json.dumps(report))
        self.assertNotIn(str(self.root), json.dumps(report))
        self.assertEqual(report["owner_proposal"]["linked_pilot_subject_ids"], [])
        self.assertFalse(report["comparison"]["owner_topic_rejected"])
        self.assertFalse(report["recommendation_authorized"])
        self.assertFalse(report["ranking_authorized"])
        self.assertEqual(report["network_requests"], 0)

    def test_pilot_review_partial_receipt_never_invents_zero(self):
        with patch.object(opp.source_pilot_diagnostics, "verify_receipt", return_value=self.pilot_receipt(partial=True)):
            report = opp.pilot_briefs(AS_OF, db_path=self.root / "synthetic.sqlite")
        self.assertEqual(report["receipt_status"], "RECEIPT_PARTIAL")
        wiki, crossref = report["pilot_subjects"][1]["pilot_evidence"]
        self.assertIsNone(wiki["observations"])
        self.assertIsNone(wiki["missing_days"])
        self.assertIsNone(crossref["bibliographic_records"])
        self.assertIsNone(crossref["raw_payload_reverified"])
        self.assertEqual(wiki["status"], "NO_VERIFIED_CAPTURE_UNKNOWN")
        self.assertEqual(crossref["relevance"], "UNKNOWN")

    def test_pilot_review_owner_link_requires_exact_curated_alias(self):
        wiki = source_pilot.build_plan(AS_OF, second_source=source_pilot.CROSSREF).requests[0]
        mt = RegistryManifest(SourceRegistry([]), CanonicalTopicRegistry([
            CanonicalTopic("synthetic-linked", "Test identity", (
                Alias("pt-BR", wiki.term), Alias("pt-BR", "Tema vinculado")), "synthetic"),
        ]), "a" * 64)
        with patch.object(opp.source_pilot_diagnostics, "verify_receipt", return_value=self.pilot_receipt()):
            linked = opp.pilot_briefs(AS_OF, db_path=self.root / "synthetic.sqlite",
                                      manifest=mt, topic="Tema vinculado")
            unlinked = opp.pilot_briefs(AS_OF, db_path=self.root / "synthetic.sqlite", topic=wiki.term)
        self.assertEqual(linked["owner_proposal"]["linked_pilot_subject_ids"], ["pilot:" + wiki.topic_id])
        self.assertEqual(linked["owner_proposal"]["pilot_evidence_status"], "LINKED_FOR_REVIEW")
        self.assertEqual(unlinked["owner_proposal"]["linked_pilot_subject_ids"], [])
        self.assertIsNone(linked["owner_proposal"]["assessment"]["opportunity_score"])

    def test_pilot_review_cli_no_state_creation_no_network(self):
        from types import SimpleNamespace
        args = ["sources", "pilot-opportunities", "--as-of", AS_OF.isoformat(), "--topic", "Tema livre"]
        with patch.object(cli, "load_config", return_value=SimpleNamespace(workspace=self.root)), \
                patch.object(cli, "_state", side_effect=AssertionError("no State")), \
                patch("socket.create_connection", side_effect=AssertionError("no network")), \
                patch.object(opp.source_pilot_diagnostics, "verify_receipt", return_value=self.pilot_receipt()) as verify, \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main(args), 0)
        verify.assert_called_once_with(AS_OF, db_path=self.root / "estado.sqlite3")
        self.assertEqual(json.loads(out.getvalue())["mode"], "offline_pilot_opportunity_review")
        self.assertFalse((self.root / "estado.sqlite3").exists())
        with patch.object(cli, "load_config", return_value=SimpleNamespace(workspace=self.root)), \
                patch.object(opp.source_pilot_diagnostics, "verify_receipt", side_effect=ValueError("invalid")), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(cli.main(args), 2)
            self.assertNotIn(str(self.root), err.getvalue())

    def test_validation_and_cli_never_load_config_or_network(self):
        for changes in ({"limit": 0}, {"limit": 51}, {"offset": -1}, {"offset": True},
                        {"topic": ""}, {"topic": "x" * 201}, {"topic": "line\nnext"},
                        {"locale": "en"}, {"topic": "x", "locale": "xx"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.replay(**changes)
        args = ["sources", "country-opportunities", "--as-of", AS_OF.isoformat(),
                "--replay-dir", str(self.root), "--captured-at", STAMP.isoformat(),
                "--topic", "Tema livre"]
        output = io.StringIO()
        with patch.object(cli, "load_config", side_effect=AssertionError("no config")), \
                patch.object(cli, "_state", side_effect=AssertionError("no State")), \
                patch("socket.create_connection", side_effect=AssertionError("no network")), \
                contextlib.redirect_stdout(output):
            self.assertEqual(cli.main(args), 0)
        self.assertEqual(json.loads(output.getvalue())["owner_proposal"]["assessment"]["status"], "INSUFFICIENT_DATA")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            cli.main(args + ["--confirm-network"])
        self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
