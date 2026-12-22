"""Policy-first route planning. This module never dispatches provider requests."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import math

from .contracts import (
    AuthorizationGrant, CandidateAssessment, CapabilityRequest, DecisionStatus,
    RouteDecision, RouteMode,
)
from .registry import ProviderRegistry


def _authorized(item, request: CapabilityRequest, grant: AuthorizationGrant | None,
                now: datetime) -> bool:
    quote = item.price
    if quote is None:
        return False
    if quote.estimated_cost == Decimal("0") and request.allow_verified_zero_cost:
        return True
    return grant is not None and grant.permits(
        provider_id=item.provider_id,
        model_id=item.model_id,
        capability=request.capability,
        operation=request.operation,
        cost=quote.estimated_cost,
        currency=quote.currency,
        editorial_profile_id=request.editorial_profile_id,
        now=now,
    )


def decide_route(
    request: CapabilityRequest,
    registry: ProviderRegistry,
    *,
    grant: AuthorizationGrant | None = None,
    now: datetime | None = None,
    workload_seconds: dict[tuple[str, str], float] | None = None,
    deadline_seconds: float | None = None,
) -> RouteDecision:
    """Choose an eligible route or return NEEDS_APPROVAL/BLOCKED.

    A decision is metadata only. A PASS is not a spend reservation: the caller
    must successfully reserve the scoped grant in AuthorizationLedger before
    dispatch. This function never executes a network request or mutates state.
    """
    if deadline_seconds is not None:
        if isinstance(deadline_seconds, bool) or not isinstance(deadline_seconds, (int, float)) or not math.isfinite(deadline_seconds) or deadline_seconds <= 0:
            raise ValueError("invalid delivery deadline")
    instant = now or datetime.now(timezone.utc)
    providers = registry.matching(request.capability, request.operation)
    assessments: list[CandidateAssessment] = []
    eligible = []

    for item in providers:
        reason = "eligible"
        if not item.enabled:
            reason = "provider_disabled"
        elif request.privacy_class not in item.privacy_classes:
            reason = "privacy_class_not_supported"
        elif request.require_commercial_use and not item.commercial_terms_current(instant):
            reason = "commercial_use_not_verified_or_stale"
        elif float(item.quality_score) < float(request.min_quality):
            reason = "quality_below_minimum"
        elif item.price is None:
            reason = "price_unknown"
        elif not item.price.is_current(instant):
            reason = "price_stale_or_not_yet_valid"
        elif item.price.currency != request.currency:
            reason = "currency_mismatch"
        elif request.mode is RouteMode.MANUAL and (
            item.provider_id != request.requested_provider or item.model_id != request.requested_model
        ):
            reason = "not_the_manually_selected_model"

        if reason == "eligible" and deadline_seconds is not None:
            estimate = (workload_seconds or {}).get((item.provider_id, item.model_id))
            if isinstance(estimate, bool) or not isinstance(estimate, (int, float)) or not math.isfinite(estimate) or estimate <= 0:
                reason = "compute_estimate_missing_or_invalid"
            elif estimate > deadline_seconds:
                reason = "delivery_deadline_exceeded"

        assessments.append(CandidateAssessment(
            provider_id=item.provider_id, model_id=item.model_id,
            eligible=(reason == "eligible"), reason=reason,
        ))
        if reason == "eligible":
            eligible.append(item)

    if not eligible:
        return RouteDecision(
            DecisionStatus.BLOCKED, None, None, None, None,
            "no_provider_satisfies_capability_policy", tuple(assessments),
        )

    def rank(item):
        return (
            -float(item.quality_score),
            item.price.estimated_cost,
            item.latency_ms if item.latency_ms is not None else 2**31,
            item.provider_id,
            item.model_id,
        )

    eligible.sort(key=rank)
    authorized = [item for item in eligible if _authorized(item, request, grant, instant)]
    selected = authorized[0] if authorized else eligible[0]
    quote = selected.price
    assert quote is not None

    if not authorized:
        return RouteDecision(
            DecisionStatus.NEEDS_APPROVAL, selected.provider_id, selected.model_id,
            quote.estimated_cost, quote.currency,
            "explicit_scoped_authorization_required", tuple(assessments),
        )

    return RouteDecision(
        DecisionStatus.PASS, selected.provider_id, selected.model_id,
        quote.estimated_cost, quote.currency,
        "authorized_route_selected", tuple(assessments),
    )


__all__ = ["decide_route"]
