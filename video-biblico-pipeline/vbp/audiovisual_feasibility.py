"""Read-only audiovisual route preview; never dispatches or approves media."""
from dataclasses import replace
from decimal import Decimal
from .asset_preparation import plan_asset_preparation
from .multimodal.contracts import DecisionStatus
from .multimodal.router import decide_route


def preview_audiovisual(request, registry, *, available=(), now=None,
                        workload_seconds=None, deadline_seconds=None):
    if request.capability != "video_production":
        raise ValueError("video_production capability required")
    assets = plan_asset_preparation(request.operation, available)
    policy = replace(request, currency="BRL", require_commercial_use=True,
                     allow_verified_zero_cost=True)
    decision = decide_route(policy, registry, now=now,
                            workload_seconds=workload_seconds,
                            deadline_seconds=deadline_seconds)
    status = decision.status.value
    reason = decision.reason
    if decision.status is DecisionStatus.PASS:
        if decision.currency != "BRL" or decision.estimated_cost != Decimal("0"):
            status, reason = "BLOCKED", "zero_cost_required"
        elif assets["missing"]:
            status, reason = "BLOCKED", "missing_asset_declarations"
        else:
            status = "READY_FOR_HUMAN_REVIEW"
    return {"status": status, "reason": reason,
            "provider_id": decision.provider_id, "model_id": decision.model_id,
            "assets": assets, "quota_status": "NOT_ASSESSED",
            "artistic_status": "NOT_ASSESSED", "dispatch_authorized": False,
            "publication_eligible": False}
