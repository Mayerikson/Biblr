from copy import deepcopy
from decimal import Decimal
from .budget import BudgetExceeded
from .multimodal.router import decide_route
from .multimodal.contracts import DecisionStatus


def preview_production(request, registry, budget, *, tokens_est, now=None):
    if isinstance(tokens_est, bool) or not isinstance(tokens_est, int) or tokens_est <= 0:
        raise ValueError("Positive integer token estimate required")
    if request is not None and request.capability != "text":
        raise ValueError("LLM budget preview supports text capability only")
    decision = decide_route(request, registry, now=now)
    result = dict(status=decision.status.value, reason=decision.reason, dispatch_authorized=False, budget_reserved=False, actual_cost_brl=0)
    result.update(provider_id=decision.provider_id, model_id=decision.model_id, actual_cost_brl=None)
    if decision.status is not DecisionStatus.PASS:
        result["blocked_gate"] = "tool_access" if decision.status is DecisionStatus.BLOCKED else None
        return result
    if decision.currency != "BRL" or decision.estimated_cost != Decimal("0"):
        result.update(status="BLOCKED", reason="zero_cost_required", blocked_gate="budget")
        return result
    simulation = deepcopy(budget)
    try:
        simulation.reserve_llm(tokens_est, 0.0)
    except BudgetExceeded as exc:
        result.update(status="BLOCKED", reason=str(exc), blocked_gate="budget")
        return result
    result.update(status="READY_FOR_HUMAN_REVIEW", budget_preview=simulation.report())
    return result


def review_production_preview(topic, preview, *, evidence_id):
    from .editorial_opportunity import review_production_feasibility
    if not isinstance(evidence_id, str) or not evidence_id.strip():
        raise ValueError("Evidence reference required")
    checks = {}
    if preview.get("status") == "BLOCKED" and preview.get("blocked_gate") in ("budget", "tool_access"):
        checks[preview["blocked_gate"]] = {"status": "FAIL", "evidence_ids": [evidence_id]}
    result = review_production_feasibility(topic, checks)
    result["preview_only"] = True
    result["dispatch_authorized"] = False
    return result


def assess_integrated_readiness(topic, request, registry, budget, *, tokens_est, row, review, now=None):
    from .model_quality import review_model_output
    from .editorial_opportunity import review_production_feasibility
    quality = review_model_output(row, review)
    preview = preview_production(request, registry, budget, tokens_est=tokens_est, now=now)
    checks = {}
    if preview["status"] == "BLOCKED" and preview.get("blocked_gate") in ("budget", "tool_access"):
        checks[preview["blocked_gate"]] = {"status": "FAIL", "evidence_ids": ["local-production-preview"]}
    result = review_production_feasibility(topic, checks)
    result["benchmark_quality"] = quality
    result["production_preview"] = preview
    result["preview_only"] = True
    result["dispatch_authorized"] = False
    result["model_binding_verified"] = bool(preview["status"] == "READY_FOR_HUMAN_REVIEW" and preview["provider_id"] == quality["identity"]["provider"] and preview["model_id"] == quality["identity"]["model"])
    result["task_binding_verified"] = bool(result["model_binding_verified"] and request.capability == "text" and request.operation == quality["identity"]["case_id"])
    if result["task_binding_verified"] and quality["status"] == "BLOCKED":
        checks["quality"] = {"status": "FAIL", "evidence_ids": ["sha256:" + quality["output_sha256"]]}
        assessment = review_production_feasibility(topic, checks)
        result.update(assessment)
    result["production_authorized"] = False
    return result
