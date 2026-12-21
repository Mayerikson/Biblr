import contextlib
import copy
from datetime import date, timedelta
import io
import json
import unittest
from unittest.mock import patch

from vbp import cli, country_cloud_preflight as cloud, source_pilot_preflight, wikimedia_country_discovery as geo


AS_OF = date(2026, 12, 20)


class CountryCloudPreflightTests(unittest.TestCase):
    def test_exact_same_day_proposal_and_legacy_round_not_reusable(self):
        report = cloud.prepare(AS_OF)
        self.assertEqual(report["plan"], geo.plan(AS_OF))
        self.assertEqual(report["plan_sha256"], report["plan"]["plan_sha256"])
        self.assertNotEqual(report["plan_sha256"], source_pilot_preflight.prepare(AS_OF)["plan_sha256"])
        self.assertEqual(report["plan"]["day"], "2026-12-18")
        self.assertEqual([row["country"] for row in report["profile"]["requests"]], ["BR", "US"])
        self.assertEqual(report["profile"]["quota_family"], "wikimedia_public_analytics")
        self.assertTrue(report["profile"]["shared_provider_quota_required"])
        self.assertTrue(report["profile"]["prior_round_not_a_grant"])
        self.assertEqual(report["profile"]["max_proposed_total_attempts"], 2)
        self.assertEqual(report["profile"]["max_proposed_total_raw_response_bytes"], 2 * geo.MAX_BYTES)
        self.assertEqual(report["profile"]["min_spacing_after_completion_seconds"], 15)
        self.assertEqual(report["profile"]["credentials"], "none")
        self.assertEqual(report["profile"]["max_retries"], 0)
        self.assertEqual(report["profile"]["max_redirects"], 0)
        self.assertTrue(report["profile"]["stop_round_on_first_error"])

    def test_budget_is_estimate_and_runtime_fails_closed(self):
        report = cloud.prepare(AS_OF)
        runtime = report["runtime"]
        self.assertEqual(runtime["proposed_max_metered_compute_equivalent_micro_usd"], 30_000)
        self.assertEqual(runtime["incremental_cost_ceiling_brl"], 0)
        for field in ("actual_remaining_allowance_micro_usd", "actual_remaining_storage_bytes", "actual_incremental_charge_brl"):
            self.assertIsNone(runtime[field])
        for field in ("public_repository_live_execution_allowed", "automatic_schedule", "artifact_storage_is_durable_ledger"):
            self.assertFalse(runtime[field])
        self.assertTrue(runtime["pricing_requires_current_account_revalidation"])
        self.assertEqual(report["status"], "BLOCKED_RUNTIME_AND_REVIEW_UNVERIFIED")
        self.assertFalse(report["review_template"]["approved"])
        self.assertEqual(report["review_template"]["evidence_required"], [gate["id"] for gate in report["gates"]])
        self.assertFalse(any(gate["status"] == "PASS" for gate in report["gates"]))
        for field in ("network_requests", "live_authorized", "source_grants_issued", "source_homologated", "ranking_authorized"):
            self.assertFalse(report[field])

    def test_proposal_deterministic_and_exact_plan_changes(self):
        baseline = cloud.prepare(AS_OF)
        self.assertEqual(baseline, cloud.prepare(AS_OF))
        single = cloud.prepare(AS_OF, ["BR"])
        self.assertEqual(single["profile"]["max_proposed_total_attempts"], 1)
        self.assertNotEqual(baseline["profile_sha256"], single["profile_sha256"])
        self.assertNotEqual(baseline["profile_sha256"], cloud.prepare(AS_OF, ["JP", "IN"])["profile_sha256"])
        self.assertNotEqual(baseline["profile_sha256"], cloud.prepare(AS_OF + timedelta(days=1))["profile_sha256"])
        for bad_countries in ([], ["BR", "US", "JP"], ["BR", "BR"], ["ZZ"]):
            with self.subTest(countries=bad_countries), self.assertRaises(ValueError):
                cloud.prepare(AS_OF, bad_countries)

    def test_transport_scope_mismatch_rejected(self):
        packet = geo.plan(AS_OF)
        for field, value in (("url", "https://example.com/"), ("request_sha256", "0" * 64),
                             ("url", packet["requests"][0]["url"] + "?unexpected=1")):
            with self.subTest(field=field):
                drifted = copy.deepcopy(packet)
                drifted["requests"][0][field] = value
                with patch.object(geo, "plan", return_value=drifted), self.assertRaises(ValueError):
                    cloud.prepare(AS_OF)

    def test_cli_is_offline_and_does_not_accept_live_flag(self):
        args = ["sources", "country-cloud-plan", "--as-of", AS_OF.isoformat()]
        buffer = io.StringIO()
        with patch.object(cli, "load_config", side_effect=AssertionError("must be offline")), \
                patch.object(cli, "_state", side_effect=AssertionError("must not create state")), \
                patch("vbp.research_discovery.SafeWebFetcher.fetch", side_effect=AssertionError("must not fetch")), \
                contextlib.redirect_stdout(buffer):
            self.assertEqual(cli.main(args), 0)
        self.assertEqual(json.loads(buffer.getvalue())["network_requests"], 0)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            cli.main(args + ["--confirm-network"])
        self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
