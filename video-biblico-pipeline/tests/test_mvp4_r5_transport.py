"""R5 adapter tests: synthetic authority, response and credential only."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from email.message import Message
from io import BytesIO
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import urllib.request
import urllib.response

from labs.mvp4 import r5_transport as r5
from labs.mvp4.task_failover import TaskEvidence
from vbp.multimodal.contracts import AuthorizationGrant, PriceQuote
from vbp.multimodal.ledger import AuthorizationLedger
from vbp.obs import Observer
from vbp.state import State
from test_mvp4_short_script import fixture

NOW = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)
BEFORE, AFTER = NOW - timedelta(minutes=1), NOW + timedelta(minutes=3)


def authority():
    grant = AuthorizationGrant("synthetic-only", r5.SLOT, r5.MODEL, "text",
                               r5.OPERATION, Decimal("0"), "BRL", "FIXTURE_ONLY",
                               BEFORE, AFTER, max_calls=1, editorial_profile_id=r5.PROFILE)
    evidence = TaskEvidence(r5.SLOT, r5.MODEL, r5.OPERATION, "llm", BEFORE, AFTER,
                            credential=True, quota=True, transport=True, rights=True,
                            json_mode=True, bounded_output=True, no_extra_charge=True,
                            independent_entitlement=True, funding="EXISTING_CREDITS")
    quote = PriceQuote(Decimal("0"), "BRL", "incremental cash/request", "FIXTURE_ONLY",
                       BEFORE, AFTER)
    return r5.R5Authority(grant, evidence, quote, 30, r5.MODEL, "FIXTURE_ONLY",
                          Decimal("0.01"), Decimal("0.02"), "FIXTURE_ONLY",
                          private_context_confirmed=True, free_route_unavailable=True,
                          original_stop_rule_clear=True)


def response():
    return {"model": r5.MODEL, "choices": [{"finish_reason": "stop",
             "message": {"content": json.dumps(fixture(), ensure_ascii=False)}}],
            "usage": {"prompt_tokens": 650, "completion_tokens": 260, "total_tokens": 910}}


class MockHTTPS(urllib.request.HTTPSHandler):
    def __init__(self, data, status, on_send):
        super().__init__()
        self.data, self.status, self.on_send = data, status, on_send
        self.calls = 0

    def https_open(self, req):
        self.calls += 1
        self.on_send(req)
        headers = Message()
        if self.status == 302:
            headers["Location"] = "https://example.invalid/never-follow"
        result = urllib.response.addinfourl(BytesIO(self.data), headers, req.full_url, self.status)
        result.msg = "fixture"
        return result


class R5TransportTests(unittest.TestCase):
    def setUp(self):
        self.start = tempfile.TemporaryDirectory()
        self.addCleanup(self.start.cleanup)
        self.root = Path(self.start.name)
        self.ledger = AuthorizationLedger(self.root / "ledger.sqlite")
        self.state = State(self.root / "state.sqlite")
        self.obs = Observer(self.root / "runs", run_id="fixture", echo=False)
        self.a = authority()
        self.ledger.add_grant(self.a.grant)
        self.actual_build_opener = urllib.request.build_opener
        for target in ("socket.socket", "socket.create_connection", "urllib.request.urlopen"):
            patcher = patch(target, side_effect=AssertionError("real network forbidden"))
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch("labs.mvp4.r5_transport._now", return_value=NOW)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = patch.dict(os.environ, {"OPENAI_API_KEY_1": "FIXTURE_ONLY"}, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def statuses(self):
        with sqlite3.connect(self.root / "ledger.sqlite") as con:
            return [x[0] for x in con.execute("select status from multimodal_reservations")]

    def install_transport(self, *, data=None, status=200, raw=None):
        def verify(req):
            self.assertEqual(self.statuses(), ["STARTED"])
            self.assertEqual(req.full_url, r5.URL)
            self.assertEqual(req.get_method(), "POST")
            self.assertEqual(req.get_header("Authorization"), "Bearer FIXTURE_ONLY")
            body = json.loads(req.data)
            self.assertEqual(body["model"], r5.MODEL)
            self.assertEqual(body["max_completion_tokens"], 1024)
            self.assertEqual(body["response_format"], {"type": "json_object"})
            self.assertEqual(body["n"], 1)
            self.assertIs(body["stream"], False)
            self.assertIs(body["store"], False)
            self.assertEqual(body["reasoning_effort"], "none")
            self.assertEqual(body["service_tier"], "default")
            self.assertEqual(len(body["messages"]), 1)
            self.assertEqual(body["messages"][0]["content"], r5._fixed_briefing()[1])
            self.assertEqual(self.obs.metrics["llm_calls"], 1)
            self.assertEqual(self.obs.metrics["tokens_est"], 2836)
            self.assertNotIn("FIXTURE_ONLY", req.data.decode())

        raw = raw if raw is not None else json.dumps(data if data is not None else response()).encode()
        handler = MockHTTPS(raw, status, verify)
        patcher = patch("urllib.request.build_opener",
                        side_effect=lambda *args: self.actual_build_opener(*args, handler))
        patcher.start()
        self.addCleanup(patcher.stop)
        return handler

    def invoke(self, a=None, **kwargs):
        return r5.run_r5(self.a if a is None else a, ledger=self.ledger,
                         state=self.state, observer=self.obs, **kwargs)

    def assert_no_cache(self):
        with sqlite3.connect(self.root / "state.sqlite") as con:
            self.assertEqual(con.execute("select count(*) from llm_cache").fetchone()[0], 0)
        self.assertEqual(self.obs.metrics["retries"], 0)
        self.assertEqual(self.obs.metrics["fallbacks"], 0)

    def test_presence_only_no_secret_or_implicit_fallback(self):
        self.assertEqual(r5.presence_report()["credential"], "PRESENT")
        self.assertEqual(r5.presence_report("OPENAI_API_KEY")["credential"], "NOT_LOCATED")
        self.assertEqual(r5.presence_report("OPENAI_API_KEY_2")["status"], "BLOCKED")
        self.assertNotIn("FIXTURE_ONLY", json.dumps(r5.presence_report()))
        self.assertFalse(r5.presence_report()["live_requests_allowed"])
        self.assertEqual(self.statuses(), [])

    def test_missing_gates_block_before_dispatch(self):
        for a in (replace(self.a, founder_minutes_remaining=0),
                  replace(self.a, founder_minutes_remaining=301),
                  replace(self.a, original_stop_rule_clear=False),
                  replace(self.a, private_context_confirmed=False),
                  replace(self.a, free_route_unavailable=False),
                  replace(self.a, catalog_model="other"),
                  replace(self.a, specific_approval_ref=""),
                  replace(self.a, economic_estimate_brl=Decimal("0")),
                  replace(self.a, economic_ceiling_brl=Decimal("0.001")),
                  replace(self.a, cash_quote=replace(self.a.cash_quote, estimated_cost=Decimal("1"))),
                  replace(self.a, grant=replace(self.a.grant, max_calls=2)),
                  replace(self.a, grant=replace(self.a.grant, expires_at=NOW)),
                  replace(self.a, evidence=replace(self.a.evidence, quota=False)),
                  replace(self.a, evidence=replace(self.a.evidence, no_extra_charge=False)),
                  replace(self.a, evidence=replace(self.a.evidence, valid_until=NOW)),
                  replace(self.a, evidence=replace(self.a.evidence, rights=False)),
                  replace(self.a, evidence=replace(self.a.evidence, independent_entitlement=False))):
            with self.subTest(a=a), patch("urllib.request.build_opener", side_effect=AssertionError("must not send")):
                report, script = self.invoke(a)
                self.assertEqual(report["status"], "BLOCKED")
                self.assertIsNone(script)
                self.assertEqual(self.statuses(), [])

    def test_missing_registered_grant(self):
        a = replace(self.a, grant=replace(self.a.grant, grant_id="absent"))
        report, script = self.invoke(a)
        self.assertEqual(report["reason"], "private_grant_not_registered")
        self.assertIsNone(script)
        self.assertEqual(self.statuses(), [])

    def test_deadline_blocks(self):
        with patch("labs.mvp4.r5_transport._now", return_value=r5.DEADLINE):
            report, script = self.invoke()
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIsNone(script)
        self.assertEqual(self.statuses(), [])

    def test_missing_secret_blocks_without_using_second_account(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY_2": "FIXTURE_ONLY"}, clear=True):
            report, _ = self.invoke()
        self.assertEqual(report["reason"], "credential_not_located")
        self.assertEqual(self.statuses(), [])

    def test_ci_forbidden_even_with_valid_grant_and_credential(self):
        with patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}):
            report, script = self.invoke()
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIsNone(script)
        self.assertEqual(self.statuses(), [])

    def test_private_paths_inside_checkout_block(self):
        with patch.object(self.obs, "dir", Path(r5.__file__).parent):
            report, script = self.invoke()
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIsNone(script)
        self.assertEqual(self.statuses(), [])

    def test_preexisting_exclusive_marker_blocks_without_dispatch(self):
        r5._claim_one_shot(self.root / "ledger.sqlite")
        report, script = self.invoke()
        self.assertEqual(report["reason"], "one_shot_already_claimed_or_reconciliation_required")
        self.assertIsNone(script)
        self.assertEqual(self.statuses(), [])

    def test_explicit_legacy_alias(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "FIXTURE_ONLY"}, clear=True):
            h = self.install_transport()
            report, script = self.invoke(credential_env="OPENAI_API_KEY")
        self.assertEqual(report["status"], "TECHNICAL_PASS")
        self.assertEqual(h.calls, 1)
        self.assertEqual(script, fixture())

    def test_valid_shape_gate_and_no_replay(self):
        h = self.install_transport()
        report, script = self.invoke()
        self.assertEqual(report["status"], "TECHNICAL_PASS")
        self.assertEqual(report["words"], 72)
        self.assertEqual(report["reservation_status"], "SETTLED_ESTIMATED")
        self.assertEqual(report["actual_billing_brl"], "UNKNOWN")
        self.assertEqual(report["editorial_approval"], "PENDING")
        self.assertEqual(script, fixture())
        self.assertNotIn("Nilo", json.dumps(report))
        self.assertNotIn("FIXTURE_ONLY", json.dumps(report))
        blocked, again = self.invoke()
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertIsNone(again)
        self.assertEqual(h.calls, 1)
        self.assert_no_cache()

    def test_invalid_narrative_shape_preserves_json_without_retry(self):
        data = response()
        script = {"unrecognized": "fixture"}
        data["choices"][0]["message"]["content"] = json.dumps(script)
        h = self.install_transport(data=data)
        report, raw = self.invoke()
        self.assertEqual(report["status"], "TECHNICAL_FAIL")
        self.assertEqual(raw, script)
        self.assertEqual(h.calls, 1)
        self.assert_no_cache()

    def test_duration_fail_preserves_original_without_retry(self):
        data = response()
        script = fixture()
        script["secoes"][0]["texto"] = script["gancho"] + " " + script["secoes"][0]["texto"] + " " + script["gancho"]
        data["choices"][0]["message"]["content"] = json.dumps(script)
        h = self.install_transport(data=data)
        report, raw = self.invoke()
        self.assertEqual(report["status"], "TECHNICAL_FAIL", report)
        self.assertEqual(report.get("words"), 132)
        self.assertEqual(raw, script)
        self.assertEqual(h.calls, 1)
        self.assert_no_cache()

    def assert_uncertain(self, *, data=None, status=200, raw=None):
        h = self.install_transport(data=data, status=status, raw=raw)
        report, script = self.invoke()
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(report["inference"], "UNKNOWN")
        self.assertIsNone(script)
        self.assertEqual(self.statuses(), ["UNKNOWN"])
        self.assertEqual(h.calls, 1)
        self.assertEqual(self.invoke()[0]["status"], "BLOCKED")
        self.assertEqual(h.calls, 1)
        self.assert_no_cache()

    def test_redirect_not_followed(self):
        self.assert_uncertain(status=302)

    def test_http_429_no_retry(self):
        self.assert_uncertain(status=429)

    def test_wrong_model(self):
        data = response()
        data["model"] = "unexpected"
        self.assert_uncertain(data=data)

    def test_output_cap(self):
        data = response()
        data["usage"] = {"prompt_tokens": 650, "completion_tokens": 1025, "total_tokens": 1675}
        self.assert_uncertain(data=data)

    def test_input_estimate_exceeded(self):
        data = response()
        data["usage"] = {"prompt_tokens": 837, "completion_tokens": 4, "total_tokens": 841}
        self.assert_uncertain(data=data)

    def test_missing_usage(self):
        data = response()
        data.pop("usage")
        self.assert_uncertain(data=data)

    def test_inconsistent_usage(self):
        data = response()
        data["usage"]["total_tokens"] = 911
        self.assert_uncertain(data=data)

    def test_length_finish(self):
        data = response()
        data["choices"][0]["finish_reason"] = "length"
        self.assert_uncertain(data=data)

    def test_strict_json(self):
        data = response()
        data["choices"][0]["message"]["content"] = '{"a":1,"a":2}'
        self.assert_uncertain(data=data)

    def test_response_size(self):
        self.assert_uncertain(raw=b"x" * (r5.RESPONSE_BYTES_LIMIT + 1))


if __name__ == "__main__":
    unittest.main()
