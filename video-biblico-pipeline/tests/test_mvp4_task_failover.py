"""M4-05 synthetic fixtures; no live transport, credentials or external spend."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labs.mvp4.task_failover import (
    TaskEvidence, extended_candidate_config, identify_task, local_inventory,
    main, plan_script, run_fixture_script,
)
from vbp.budget import Budget
from vbp.multimodal.catalog import registry_from_config
from vbp.multimodal.contracts import AuthorizationGrant, CapabilityRequest, PriceQuote, ProviderCapability, RouteMode
from vbp.multimodal.ledger import AuthorizationLedger
from vbp.multimodal.registry import ProviderRegistry
from vbp.obs import Observer
from vbp.state import State
from test_mvp4_short_script import config, fixture

NOW = datetime(2026, 12, 28, tzinfo=timezone.utc)
PROFILE = "original-fiction-lab"
EPISODE = {"id": "SYNTH", "titulo": "Jardim", "tema": "Uma semente", "referencias": "", "personagens": "Nilo"}


def request():
    return CapabilityRequest("fixture", "text", "generate_script", PROFILE, RouteMode.AUTOMATIC,
                             "run-one", min_quality=0.8, currency="BRL", require_commercial_use=False)


def make_candidate(slot, family="llm", cost="0", score=0.9, model="fixture"):
    quote = PriceQuote(Decimal(cost), "BRL", "fictional request", "FIXTURE",
                       NOW - timedelta(minutes=1), NOW + timedelta(minutes=3))
    item = ProviderCapability(slot, model, {"text"}, {"generate_script"}, quote,
                              quality_score=0.0, commercial_use=False)
    reserve = slot.startswith("openai_")
    ev = TaskEvidence(slot, model, "generate_script", family, NOW - timedelta(minutes=1),
                      NOW + timedelta(minutes=3), credential=True, quota=True, transport=True,
                      rights=True, json_mode=True, bounded_output=True, no_extra_charge=True,
                      independent_entitlement=reserve, funding="EXISTING_CREDITS" if reserve else "FREE",
                      benchmark_id="fixture-benchmark", benchmark_score=score)
    grant = AuthorizationGrant("fixture-" + slot + "-" + model, slot, model, "text", "generate_script",
                               Decimal(cost), "BRL", "FIXTURE", NOW - timedelta(minutes=1),
                               NOW + timedelta(minutes=3), editorial_profile_id=PROFILE)
    return item, ev, grant


def bundle(*rows):
    return ProviderRegistry(x[0] for x in rows), {(x[0].provider_id, x[0].model_id): x[1] for x in rows}, {
        (x[0].provider_id, x[0].model_id): x[2] for x in rows}


def planned(*rows, **kwargs):
    registry, evidence, grants = bundle(*rows)
    return plan_script(request(), registry, evidence, grants, now=NOW,
                       max_attempts=kwargs.pop("max_attempts", 9),
                       max_cost_brl=kwargs.pop("max_cost_brl", "1"), **kwargs)


class TaskFailoverTests(unittest.TestCase):
    def setUp(self):
        self.net = patch("urllib.request.urlopen", side_effect=AssertionError("no network"))
        self.net.start()
        self.addCleanup(self.net.stop)
        self.sock = patch("socket.create_connection", side_effect=AssertionError("no network"))
        self.sock.start()
        self.addCleanup(self.sock.stop)

    def test_task_taxonomy_blocks_unknown_media_and_keeps_local_deterministic(self):
        self.assertEqual(identify_task("validate_json")["model_families"], ["deterministic"])
        self.assertEqual(identify_task("generate_script")["model_families"], ["slm", "llm"])
        self.assertEqual(identify_task("generate_image")["capability"], "image_generation")
        self.assertEqual(identify_task("generate_video")["status"], "HOLD")
        self.assertEqual(identify_task("embed_text")["status"], "HOLD")
        self.assertEqual(identify_task("unrecognized")["status"], "BLOCKED")

    def test_extended_config_disabled_no_prices_anthropic_no_transport(self):
        cfg = extended_candidate_config()
        reg = registry_from_config(cfg)
        self.assertEqual(len(reg.all()), 10)
        self.assertTrue(all(not item.enabled and item.price is None for item in reg.all()))
        self.assertEqual(cfg["llm"]["cadeia"], [])
        self.assertNotIn("openai", cfg["llm"]["provedores"])
        self.assertNotIn("anthropic", cfg["llm"]["provedores"])
        self.assertEqual(cfg["llm"]["provedores"]["openai_2"]["api_key_env"], "OPENAI_API_KEY_2")

    def test_inventory_sanitized_and_duplicate_account_credential_blocked(self):
        with patch.dict(os.environ, {"PRIVATE_A": "fixture-same-secret", "PRIVATE_B": "fixture-same-secret",
                                     "ANTHROPIC_API_KEY": "fixture-claude-secret"}, clear=True), patch(
                "labs.mvp4.provider_readiness._windows_user_value", return_value=""):
            report = local_inventory(aliases={"openai_1": "PRIVATE_A", "openai_2": "PRIVATE_B"})
        self.assertEqual(report["status"], "BLOCKED")
        self.assertTrue(report["openai_duplicate"])
        self.assertEqual(report["openai_independent_quota"], "NOT_VERIFIED")
        dumped = json.dumps(report)
        for forbidden in ("PRIVATE_A", "PRIVATE_B", "fixture-same-secret", "fixture-claude-secret"):
            self.assertNotIn(forbidden, dumped)

    def test_local_inventory_two_distinct_aliases_and_sanitized_cli_error(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY_1": "fixture-one", "OPENAI_API_KEY_2": "fixture-two"},
                        clear=True), patch("labs.mvp4.provider_readiness._windows_user_value", return_value=""):
            report = local_inventory()
        self.assertEqual(report["status"], "PRESENCE_ONLY")
        self.assertFalse(report["openai_duplicate"])
        self.assertFalse(report["live_requests_allowed"])
        with patch("sys.stdout", new_callable=io.StringIO) as output:
            self.assertEqual(main(["--env-file", "/private-file-does-not-exist"]), 2)
            self.assertNotIn("/private-file", output.getvalue())

    def test_free_slm_then_llm_then_two_openai_slots(self):
        plan, report = planned(make_candidate("openai_2", cost="0.02"), make_candidate("gemini"),
                               make_candidate("openai_1", cost="0.01"), make_candidate("groq", "slm"))
        self.assertEqual([x.request.requested_provider for x in plan], ["groq", "gemini", "openai_1", "openai_2"])
        self.assertEqual(report["worst_case_estimated_brl"], "0.03")
        self.assertTrue(all(not x.request.allow_verified_zero_cost for x in plan))
        self.assertEqual(len({x.request.idempotency_key for x in plan}), 4)

    def test_cost_and_attempt_ceilings_and_one_per_provider(self):
        rows = [make_candidate("groq", model="a"), make_candidate("groq", model="b"),
                make_candidate("openai_1", cost="0.02"), make_candidate("openai_2", cost="0.03")]
        plan, report = planned(*rows, max_attempts=2, max_cost_brl="0.02")
        self.assertEqual([x.request.requested_provider for x in plan], ["groq", "openai_1"])
        self.assertEqual(report["worst_case_estimated_brl"], "0.02")

    def test_unknown_or_wrong_task_benchmark_blocked_but_fixture_qualification_explicit(self):
        row = make_candidate("groq")
        no_bench = (row[0], replace(row[1], benchmark_id=None, benchmark_score=None), row[2])
        self.assertFalse(planned(no_bench)[0])
        self.assertTrue(planned(no_bench, qualification=True)[0])
        wrong = (row[0], replace(row[1], operation="classify_text"), row[2])
        self.assertFalse(planned(wrong, qualification=True)[0])
        low = (row[0], replace(row[1], benchmark_score=0.5), row[2])
        self.assertFalse(planned(low)[0])

    def test_missing_gates_disabled_paid_other_provider_and_unsupported_anthropic(self):
        row = make_candidate("groq")
        for field in ("credential", "quota", "transport", "rights", "json_mode", "bounded_output", "no_extra_charge"):
            with self.subTest(field=field):
                self.assertFalse(planned((row[0], replace(row[1], **{field: False}), row[2]))[0])
        self.assertFalse(planned((replace(row[0], enabled=False), row[1], row[2]))[0])
        self.assertFalse(planned((replace(row[0], price=None), row[1], row[2]))[0])
        self.assertFalse(planned((row[0], replace(row[1], valid_until=NOW), row[2]))[0])
        self.assertFalse(planned(make_candidate("groq", cost="0.01"))[0])
        self.assertFalse(planned(make_candidate("anthropic"))[0])
        self.assertFalse(planned(make_candidate("omnirouters"))[0])
        slot = make_candidate("openai_2", cost="0.03")
        self.assertFalse(planned((slot[0], replace(slot[1], independent_entitlement=False), slot[2]))[0])

    def test_missing_expired_or_multicall_grant_no_plan(self):
        row = make_candidate("groq")
        for grant in (None, replace(row[2], expires_at=NOW), replace(row[2], max_calls=2),
                      replace(row[2], editorial_profile_id=None)):
            self.assertFalse(planned((row[0], row[1], grant))[0])

    def test_non_script_and_commercial_requests_blocked(self):
        registry, evidence, grants = bundle(make_candidate("groq"))
        for req in (replace(request(), operation="generate_video"), replace(request(), require_commercial_use=True),
                    replace(request(), privacy_class="local_only"), replace(request(), editorial_profile_id="other")):
            self.assertFalse(plan_script(req, registry, evidence, grants, now=NOW,
                                         max_attempts=3, max_cost_brl="0")[0])

    def run_case(self, rows, responses, *, put_grants=True, max_calls=3):
        registry, evidence, grants = bundle(*rows)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            ledger = AuthorizationLedger(path / "fixture-ledger.sqlite3")
            if put_grants:
                for grant in grants.values():
                    ledger.add_grant(grant)
            state = State(path / "fixture-state.sqlite3")
            observer = Observer(path, echo=False)
            budget = Budget(max_llm_calls=max_calls, max_retries_per_stage=0, max_cost_brl=0)
            report, candidate = run_fixture_script(request(), registry, evidence, grants,
                  cfg=config(), episode=EPISODE, ledger=ledger, state=state, observer=observer, budget=budget,
                  responses=responses, now=NOW, max_attempts=3, max_cost_brl="0")
            with ledger._connect() as conn:
                statuses = [r["status"] for r in conn.execute("SELECT status FROM multimodal_reservations ORDER BY rowid")]
            return report, candidate, statuses, budget.used["llm_calls"]

    def test_fixture_completed_invalid_then_valid_then_stop(self):
        rows = [make_candidate("groq", "slm"), make_candidate("gemini"), make_candidate("openrouter")]
        invalid = fixture()
        invalid["secoes"][0]["texto"] += " Texto excessivo." * 50
        valid = fixture()
        report, candidate, statuses, calls = self.run_case(rows, {
            ("groq", "fixture"): json.dumps(invalid), ("gemini", "fixture"): json.dumps(valid),
            ("openrouter", "fixture"): None})
        self.assertEqual(report["status"], "FIXTURE_PASS")
        self.assertEqual(candidate, valid)
        self.assertEqual(calls, 2)
        self.assertEqual([r["result"] for r in report["outcomes"]], ["BLOCKED", "PASS"])
        self.assertEqual(statuses, ["SETTLED_ESTIMATED", "SETTLED_ESTIMATED"])
        self.assertEqual(report["inference"], "NOT_RUN")
        self.assertEqual(report["editorial_approval"], "PENDING")
        self.assertNotIn("Nilo", json.dumps(report))

    def test_fixture_uncertain_dispatch_blocks_next_candidate(self):
        rows = [make_candidate("groq", "slm"), make_candidate("gemini")]
        report, candidate, statuses, calls = self.run_case(rows, {
            ("groq", "fixture"): None, ("gemini", "fixture"): json.dumps(fixture())})
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(report["reason"], "dispatch_or_budget_requires_reconciliation")
        self.assertIsNone(candidate)
        self.assertEqual(calls, 1)
        self.assertEqual(statuses, ["UNKNOWN"])

    def test_fixture_grant_not_registered_blocks_before_dispatch(self):
        rows = [make_candidate("groq", "slm"), make_candidate("gemini")]
        report, candidate, statuses, calls = self.run_case(rows, {
            ("groq", "fixture"): json.dumps(fixture()), ("gemini", "fixture"): json.dumps(fixture())},
            put_grants=False)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIsNone(candidate)
        self.assertEqual(calls, 0)
        self.assertEqual(statuses, [])


if __name__ == "__main__":
    unittest.main()
