from copy import deepcopy
from decimal import Decimal
from .budget import BudgetExceeded
from .multimodal.router import decide_route
from .multimodal.contracts import DecisionStatus


def preview_production(request, registry, budget, *, tokens_est, now=None):
    decision = decide_route(request, registry, now=now)
    result = dict(status=decision.status.value, reason=decision.reason, dispatch_authorized=False, budget_reserved=False, actual_cost_brl=0)
    if decision.status is not DecisionStatus.PASS:
        return result
    if decision.currency != "BRL" or decision.estimated_cost != Decimal("0"):
        result.update(status="BLOCKED", reason="zero_cost_required")
        return result
    simulation = deepcopy(budget)
    try:
        simulation.reserve_llm(tokens_est, 0.0)
    except BudgetExceeded as exc:
        result.update(status="BLOCKED", reason=str(exc))
        return result
    result.update(status="READY_FOR_HUMAN_REVIEW", budget_preview=simulation.report())
    return result


def review_production_preview(topic, preview, *, evidence_id):
    from .editorial_opportunity import review_production_feasibility
    if not isinstance(evidence_id, str) or not evidence_id.strip():
        raise ValueError("Evidence reference required")
    checks = {}
    if preview.get("status") == "READY_FOR_HUMAN_REVIEW":
        checks["budget"] = {"status": "PASS", "evidence_ids": [evidence_id]}
    elif preview.get("status") == "BLOCKED":
        checks["tool_access"] = {"status": "FAIL", "evidence_ids": [evidence_id]}
    result = review_production_feasibility(topic, checks)
    result["preview_only"] = True
    result["dispatch_authorized"] = False
    return result
