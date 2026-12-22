import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
from vbp.budget import Budget
from vbp.model_quality import CRITERIA
from vbp.multimodal.contracts import CapabilityRequest, ProviderCapability, PriceQuote, RouteMode
from vbp.multimodal.registry import ProviderRegistry
from vbp.production_feasibility import assess_integrated_readiness


class TestIntegratedReadiness(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 21, tzinfo=timezone.utc)
        self.budget = Budget(max_cost_brl=0)
        self.task = "hybrid-storyboard"
        self.identity = dict(provider="synthetic", model="test-model", case_id=self.task, dataset_version="test-v1", prompt_sha256="synthetic-prompt")
        self.row = dict(self.identity, status="COMPLETED", raw_output="{}")
        self.review = dict(identity=self.identity.copy(), output_sha256=sha256(b"{}").hexdigest(), checks={k: dict(status="PASS", reason="Synthetic review") for k in CRITERIA})

    def evaluate(self, *, model="test-model", operation=None, cost=0, stale=False, tokens=100, privacy="remote_allowed"):
        operation = operation or self.task
        quote = PriceQuote(Decimal(cost), "BRL", "operation", "synthetic", self.now-timedelta(days=2), self.now+timedelta(days=-1 if stale else 1))
        provider = ProviderCapability("synthetic", model, frozenset({"text"}), frozenset({operation}), quote)
        registry = ProviderRegistry([provider])
        request = CapabilityRequest(task_id="synthetic-task", capability="text", operation=operation, editorial_profile_id="synthetic-profile", mode=RouteMode.AUTOMATIC, idempotency_key="synthetic-key", currency="BRL", privacy_class=privacy, require_commercial_use=False, allow_verified_zero_cost=True)
        before = self.budget.report()["used"]
        result = assess_integrated_readiness("Synthetic topic", request, registry, self.budget, tokens_est=tokens, row=self.row, review=self.review, now=self.now)
        self.assertEqual(self.budget.report()["used"], before)
        self.assertFalse(result["dispatch_authorized"])
        self.assertFalse(result["production_authorized"])
        self.assertFalse(result["automated_approval"])
        return result

    def test_exact_model_and_task(self):
        result = self.evaluate()
        self.assertTrue(result["model_binding_verified"])
        self.assertTrue(result["task_binding_verified"])
        self.assertEqual(result["status"], "INSUFFICIENT_DATA")
        self.assertEqual(result["checks"]["budget"]["status"], "UNKNOWN")
        self.assertEqual(result["checks"]["quality"]["status"], "UNKNOWN")

    def test_different_model(self):
        result = self.evaluate(model="other-model")
        self.assertFalse(result["model_binding_verified"])
        self.assertFalse(result["task_binding_verified"])

    def test_different_task(self):
        result = self.evaluate(operation="documentary-narration")
        self.assertTrue(result["model_binding_verified"])
        self.assertFalse(result["task_binding_verified"])

    def test_paid_route_requires_approval(self):
        result = self.evaluate(cost=1)
        self.assertEqual(result["production_preview"]["status"], "NEEDS_APPROVAL")

    def test_stale_price_blocks(self):
        result = self.evaluate(stale=True)
        self.assertEqual(result["status"], "BLOCKED")

    def test_exhausted_budget_blocks(self):
        result = self.evaluate(tokens=10**12)
        self.assertEqual(result["checks"]["budget"]["status"], "FAIL")
        self.assertEqual(result["checks"]["tool_access"]["status"], "UNKNOWN")

    def test_unsupported_privacy_blocks(self):
        result = self.evaluate(privacy="local_only")
        self.assertEqual(result["status"], "BLOCKED")

    def test_matching_quality_failure_blocks(self):
        self.review["checks"]["rights_claims"]["status"] = "FAIL"
        result = self.evaluate()
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["checks"]["quality"]["status"], "FAIL")

    def test_unrelated_quality_failure_not_transferred(self):
        self.review["checks"]["rights_claims"]["status"] = "FAIL"
        result = self.evaluate(model="other-model")
        self.assertEqual(result["checks"]["quality"]["status"], "UNKNOWN")

    def test_non_text_budget_rejected(self):
        from vbp.production_feasibility import preview_production
        request = CapabilityRequest(task_id="video", capability="video_production", operation="motion", editorial_profile_id="synthetic-profile", mode=RouteMode.AUTOMATIC, idempotency_key="video-key")
        with self.assertRaises(ValueError):
            preview_production(request, ProviderRegistry(), self.budget, tokens_est=100)
