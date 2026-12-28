"""Offline-only synthetic OpenAI reserve comparisons and counterexamples."""
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
import json
import unittest
from unittest.mock import patch

from labs.mvp4.openai_benchmark import (
    CatalogSnapshot, FixtureResponse, benchmark_openai_fixtures, bounded_fixture_payload,
)
from scripts.benchmark_models import MAX_OUTPUT_TOKENS_EST
from test_mvp4_short_script import config, fixture
import test_mvp4_task_failover as prior


def catalog(slot, *models):
    return CatalogSnapshot(slot, frozenset(models), prior.NOW - timedelta(minutes=1),
                           prior.NOW + timedelta(minutes=1))


def response(script=None, **overrides):
    result = FixtureResponse(json.dumps(fixture() if script is None else script),
                             300, 400, 120, reported_cost_brl=Decimal("0"))
    return replace(result, **overrides)


class OpenAIReserveBenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.net = patch("urllib.request.urlopen", side_effect=AssertionError("no network"))
        self.net.start()
        self.addCleanup(self.net.stop)
        self.sock = patch("socket.create_connection", side_effect=AssertionError("no socket"))
        self.sock.start()
        self.addCleanup(self.sock.stop)
        self.first = prior.make_candidate("openai_1", family="slm", model="fixture-small")
        self.second = prior.make_candidate("openai_2", family="llm", model="fixture-large")
        self.catalogs = {"openai_1": catalog("openai_1", "fixture-small"),
                         "openai_2": catalog("openai_2", "fixture-large")}
        self.responses = {("openai_1", "fixture-small"): response(),
                          ("openai_2", "fixture-large"): response(latency_ms=250)}

    def run_benchmark(self, *rows, **overrides):
        registry, evidence, grants = prior.bundle(*(rows or (self.first, self.second)))
        arguments = dict(catalogs=self.catalogs, responses=self.responses, cfg=config(),
                         episode=prior.EPISODE, now=prior.NOW, max_completion_tokens=512,
                         max_tokens_est=20_000, max_calls=2)
        arguments.update(overrides)
        return benchmark_openai_fixtures(prior.request(), registry, evidence, grants, **arguments)

    def test_payload_is_one_json_request_with_hard_completion_field(self):
        body = bounded_fixture_payload("fixture-small", "synthetic JSON", 512)
        self.assertEqual(body["max_completion_tokens"], 512)
        self.assertEqual(body["messages"], [{"role": "user", "content": "synthetic JSON"}])
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertEqual(body["n"], 1)
        self.assertIs(body["stream"], False)
        self.assertIs(body["store"], False)
        for forbidden in ("max_tokens", "api_key", "tools", "url"):
            self.assertNotIn(forbidden, body)
        for cap in (True, 0, -1, 1.5, MAX_OUTPUT_TOKENS_EST + 1):
            with self.subTest(cap=cap), self.assertRaises(ValueError):
                bounded_fixture_payload("fixture-small", "synthetic JSON", cap)

    def test_both_slots_same_task_no_selection_no_promoted_benchmark(self):
        report = self.run_benchmark()
        self.assertEqual(report["status"], "FIXTURE_REVIEW_ONLY", report)
        self.assertEqual([row["provider"] for row in report["outcomes"]], ["openai_1", "openai_2"])
        self.assertEqual(report["technical_passes"], 2)
        self.assertEqual(report["fixture_budget"]["used"]["llm_calls"], 2)
        self.assertEqual(report["estimated_brl_per_technical_fixture_pass"], "0")
        self.assertEqual(report["promotion"], "NOT_APPROVED")
        self.assertIsNone(report["selected_model"])
        self.assertFalse(report["live_requests_allowed"])
        self.assertEqual(report["inference"], "NOT_RUN")
        self.assertEqual(report["actual_billing_brl"], "UNKNOWN")
        for row in report["outcomes"]:
            self.assertEqual(row["semantic_review"], "PENDING")
            self.assertEqual(row["request_shape"]["max_completion_tokens"], 512)
            self.assertGreaterEqual(row["words"], 45)
            self.assertLessEqual(row["words"], 94)
        self.assertEqual(report["outcomes"][1]["fixture_latency_ms"], 250)
        self.assertNotIn("Nilo", json.dumps(report))
        self.assertNotIn("Uma semente", json.dumps(report))

    def test_missing_wrong_slot_wrong_model_and_stale_catalog_block(self):
        for catalogs in (
            {},
            {"openai_1": catalog("openai_2", "fixture-small")},
            {"openai_1": catalog("openai_1", "different-id")},
            {"openai_1": replace(self.catalogs["openai_1"], valid_until=prior.NOW)},
            {"openai_1": replace(self.catalogs["openai_1"], verified_at=prior.NOW.replace(tzinfo=None))},
        ):
            with self.subTest(catalogs=catalogs):
                report = self.run_benchmark(self.first, catalogs=catalogs)
                self.assertEqual(report["status"], "BLOCKED")
                self.assertEqual(report["reason"], "no_qualified_fixture_candidate")
                self.assertFalse(report["outcomes"])

    def test_free_candidate_keeps_precedence(self):
        report = self.run_benchmark(self.first, self.second, prior.make_candidate("groq", "slm"))
        self.assertEqual(report["reason"], "free_candidate_first")
        self.assertFalse(report["outcomes"])

    def test_qualification_never_substitutes_for_paid_quota_or_rights_gates(self):
        quote, evidence, grant = self.first
        for field in ("credential", "quota", "transport", "rights", "json_mode",
                      "bounded_output", "no_extra_charge", "independent_entitlement"):
            with self.subTest(field=field):
                report = self.run_benchmark((quote, replace(evidence, **{field: False}), grant))
                self.assertEqual(report["status"], "BLOCKED")
                self.assertFalse(report["outcomes"])
        paid = prior.make_candidate("openai_1", model="fixture-small", cost="0.01")
        self.assertFalse(self.run_benchmark(paid)["outcomes"])

    def test_expired_or_missing_grant_blocks(self):
        item, ev, g = self.first
        for grant in (None, replace(g, expires_at=prior.NOW), replace(g, max_calls=2)):
            report = self.run_benchmark((item, ev, grant))
            self.assertFalse(report["outcomes"])

    def test_completed_overlength_preserved_and_second_fixture_reviewed(self):
        invalid = fixture()
        invalid["secoes"][0]["texto"] += " Caminhou pelo jardim." * 50
        self.responses[("openai_1", "fixture-small")] = response(invalid)
        report = self.run_benchmark()
        self.assertEqual([x["technical_status"] for x in report["outcomes"]], ["FAIL", "PASS"])
        self.assertGreater(report["outcomes"][0]["words"], 94)
        self.assertIn("duracao_estimada", report["outcomes"][0]["failed_checks"])
        self.assertEqual(report["technical_passes"], 1)
        self.assertEqual(report["technical_failures"], 1)

    def test_invalid_json_and_truncation_are_not_accepted(self):
        for first in (response(raw="{invalid"), response(finish_reason="length")):
            with self.subTest(first=first):
                self.responses[("openai_1", "fixture-small")] = first
                report = self.run_benchmark()
                self.assertEqual([x["technical_status"] for x in report["outcomes"]], ["FAIL", "PASS"])

    def test_malformed_unicode_is_sanitized(self):
        self.responses[("openai_1", "fixture-small")] = response(raw="\ud800")
        report = self.run_benchmark()
        self.assertEqual([x["technical_status"] for x in report["outcomes"]], ["FAIL", "PASS"])
        self.assertEqual(report["outcomes"][0]["failed_checks"], ["invalid_fixture_output"])

    def test_unknown_or_excess_usage_stops_before_second(self):
        for first, reason in (
            (None, "fixture_usage_unknown"),
            (response(completion_tokens=513), "fixture_usage_exceeds_reservation"),
            (response(prompt_tokens=100_000), "fixture_usage_exceeds_reservation"),
            (response(completion_tokens=True), "fixture_usage_unknown"),
            (response(finish_reason="unknown"), "fixture_completion_unknown"),
        ):
            with self.subTest(reason=reason):
                self.responses[("openai_1", "fixture-small")] = first
                report = self.run_benchmark()
                self.assertEqual(report["reason"], reason)
                self.assertEqual(len(report["outcomes"]), 1)
                self.assertIsNone(report["estimated_brl_per_technical_fixture_pass"])

    def test_unknown_or_nonzero_cost_stops_before_second(self):
        for cost, reason in ((None, "fixture_cost_unknown"), (Decimal("0.01"), "fixture_cost_not_zero"),
                             (Decimal("NaN"), "fixture_cost_unknown"), (True, "fixture_cost_unknown")):
            with self.subTest(cost=cost):
                self.responses[("openai_1", "fixture-small")] = response(reported_cost_brl=cost)
                report = self.run_benchmark()
                self.assertEqual(report["reason"], reason)
                self.assertEqual(len(report["outcomes"]), 1)
                self.assertIsNone(report["estimated_brl_per_technical_fixture_pass"])

    def test_budget_reserves_input_and_full_completion_before_review(self):
        report = self.run_benchmark()
        reservation = report["outcomes"][0]["estimated_tokens_reserved"]
        self.assertEqual(reservation, report["estimated_input_tokens"] + 512)
        blocked = self.run_benchmark(max_tokens_est=reservation - 1)
        self.assertEqual(blocked["reason"], "fixture_budget_exceeded")
        self.assertFalse(blocked["outcomes"])
        self.assertEqual(blocked["fixture_budget"]["used"]["llm_calls"], 0)
        partial = self.run_benchmark(max_tokens_est=reservation)
        self.assertEqual(partial["reason"], "fixture_budget_exceeded")
        self.assertEqual(len(partial["outcomes"]), 1)
        self.assertEqual(partial["fixture_budget"]["used"]["llm_calls"], 1)
        self.assertIsNone(partial["estimated_brl_per_technical_fixture_pass"])
        one = self.run_benchmark(max_calls=1)
        self.assertEqual(len(one["outcomes"]), 1)

    def test_wrong_short_fixture_and_invalid_limits_block(self):
        self.assertEqual(self.run_benchmark(cfg=config(60))["reason"], "outside_fixed_short_fixture")
        for overrides in ({"max_calls": 3}, {"max_calls": True}, {"max_tokens_est": 0},
                          {"max_completion_tokens": MAX_OUTPUT_TOKENS_EST + 1}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                self.run_benchmark(**overrides)

    def test_existing_router_one_rejected_then_other_pass_and_no_retry(self):
        invalid = fixture()
        invalid["secoes"][0]["texto"] += " Texto excessivo." * 50
        report, candidate, statuses, calls = prior.TaskFailoverTests().run_case(
            [self.first, self.second], {("openai_1", "fixture-small"): json.dumps(invalid),
                                        ("openai_2", "fixture-large"): json.dumps(fixture())})
        self.assertEqual(report["status"], "FIXTURE_PASS")
        self.assertEqual(candidate, fixture())
        self.assertEqual(calls, 2)
        self.assertEqual(statuses, ["SETTLED_ESTIMATED", "SETTLED_ESTIMATED"])
        self.assertEqual([r["provider"] for r in report["outcomes"]], ["openai_1", "openai_2"])

    def test_existing_router_first_pass_never_attempts_second(self):
        report, candidate, statuses, calls = prior.TaskFailoverTests().run_case(
            [self.first, self.second], {("openai_1", "fixture-small"): json.dumps(fixture()),
                                        ("openai_2", "fixture-large"): None})
        self.assertEqual(report["status"], "FIXTURE_PASS")
        self.assertEqual(candidate, fixture())
        self.assertEqual(calls, 1)
        self.assertEqual(statuses, ["SETTLED_ESTIMATED"])

    def test_existing_router_ambiguous_first_blocks_second(self):
        report, candidate, statuses, calls = prior.TaskFailoverTests().run_case(
            [self.first, self.second], {("openai_1", "fixture-small"): None,
                                        ("openai_2", "fixture-large"): json.dumps(fixture())})
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIsNone(candidate)
        self.assertEqual(calls, 1)
        self.assertEqual(statuses, ["UNKNOWN"])


if __name__ == "__main__":
    unittest.main()
