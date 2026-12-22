import unittest
from decimal import Decimal
from unittest.mock import patch
from vbp.budget import Budget
from vbp.multimodal.contracts import RouteDecision, DecisionStatus
from vbp.production_feasibility import preview_production


class TestProductionFeasibility(unittest.TestCase):
    def test_route_and_budget_guards(self):
        budget = Budget(max_cost_brl=0)
        before = budget.report()
        cases = [(DecisionStatus.PASS, Decimal(0), "BRL", "READY_FOR_HUMAN_REVIEW"), (DecisionStatus.PASS, Decimal(1), "BRL", "BLOCKED"), (DecisionStatus.PASS, Decimal(0), "USD", "BLOCKED"), (DecisionStatus.BLOCKED, None, None, "BLOCKED"), (DecisionStatus.NEEDS_APPROVAL, None, None, "NEEDS_APPROVAL")]
        for status, cost, currency, expected in cases:
            with self.subTest(status=status, cost=cost, currency=currency):
                decision = RouteDecision(status, "test", "test", cost, currency, "test")
                with patch("vbp.production_feasibility.decide_route", return_value=decision):
                    result = preview_production(None, None, budget, tokens_est=100)
                self.assertEqual(result["status"], expected)
                self.assertFalse(result["dispatch_authorized"])
                self.assertFalse(result["budget_reserved"])
                self.assertEqual(budget.report(), before)

    def test_exhausted_budget(self):
        budget = Budget(max_cost_brl=0)
        before = budget.report()
        decision = RouteDecision(DecisionStatus.PASS, "test", "test", Decimal(0), "BRL", "test")
        with patch("vbp.production_feasibility.decide_route", return_value=decision):
            result = preview_production(None, None, budget, tokens_est=10**12)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(budget.report(), before)
        self.assertFalse(result["dispatch_authorized"])

    def test_editorial_gate_integration(self):
        from vbp.production_feasibility import review_production_preview
        for status, expected in [("READY_FOR_HUMAN_REVIEW", "INSUFFICIENT_DATA"), ("BLOCKED", "BLOCKED"), ("NEEDS_APPROVAL", "INSUFFICIENT_DATA")]:
            with self.subTest(status=status):
                result = review_production_preview("Synthetic topic", {"status": status, "blocked_gate": "tool_access"}, evidence_id="synthetic-preview-001")
                self.assertEqual(result["status"], expected)
                self.assertFalse(result["automated_approval"])
                self.assertFalse(result["dispatch_authorized"])
                self.assertEqual(result["checks"]["quality"]["status"], "UNKNOWN")
                self.assertEqual(result["checks"]["commercial_rights"]["status"], "UNKNOWN")
                self.assertEqual(result["checks"]["privacy"]["status"], "UNKNOWN")

    def test_invalid_token_estimates(self):
        for value in (0, -1, True, 1.5, None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    preview_production(None, None, Budget(max_cost_brl=0), tokens_est=value)

    def test_budget_block_not_tool_failure(self):
        from vbp.production_feasibility import review_production_preview
        result = review_production_preview("Synthetic topic", {"status": "BLOCKED", "blocked_gate": "budget"}, evidence_id="synthetic-budget")
        self.assertEqual(result["checks"]["budget"]["status"], "FAIL")
        self.assertEqual(result["checks"]["tool_access"]["status"], "UNKNOWN")

    def test_preview_does_not_prove_budget(self):
        from vbp.production_feasibility import review_production_preview
        result = review_production_preview("Synthetic topic", {"status": "READY_FOR_HUMAN_REVIEW"}, evidence_id="synthetic-preview")
        self.assertEqual(result["checks"]["budget"]["status"], "UNKNOWN")
        self.assertFalse(result["dispatch_authorized"])
