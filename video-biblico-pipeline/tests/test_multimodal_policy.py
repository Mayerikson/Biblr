from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from vbp.multimodal import (
    AuthorizationGrant, CapabilityRequest, DecisionStatus, PriceQuote,
    ProviderCapability, ProviderRegistry, RouteMode, decide_route,
)


NOW = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)


def quote(cost="0.10", *, valid=True, currency="USD"):
    return PriceQuote(
        estimated_cost=Decimal(cost), currency=currency, unit="1k_tokens",
        source="official test fixture", verified_at=NOW - timedelta(hours=1),
        valid_until=NOW + timedelta(days=1) if valid else NOW - timedelta(minutes=1),
    )


def provider(name, model, cost="0.10", quality=0.9, *, enabled=True, valid=True,
             capabilities=("text",), operations=("complete",), privacy=("remote_allowed",),
             commercial=True, terms_valid=True):
    return ProviderCapability(
        provider_id=name, model_id=model, capabilities=frozenset(capabilities),
        operations=frozenset(operations), price=quote(cost, valid=valid),
        quality_score=quality, latency_ms=100, enabled=enabled,
        privacy_classes=frozenset(privacy), commercial_use=commercial,
        commercial_terms_source="official provider terms fixture" if commercial else None,
        commercial_terms_verified_at=NOW - timedelta(hours=1) if commercial else None,
        commercial_terms_valid_until=(NOW + timedelta(days=1) if terms_valid else NOW - timedelta(minutes=1))
        if commercial else None,
    )


def request(*, mode=RouteMode.AUTOMATIC, provider_id=None, model_id=None,
            allow_zero=False, min_quality=0.0, privacy="remote_allowed", key="job-1"):
    return CapabilityRequest(
        task_id="task-1", capability="text", operation="complete",
        editorial_profile_id="biblr-biblical", mode=mode, idempotency_key=key,
        requested_provider=provider_id, requested_model=model_id,
        allow_verified_zero_cost=allow_zero, min_quality=min_quality,
        privacy_class=privacy,
    )


def grant(*, provider_id="router", model_id="reasoner", max_cost="1.00",
          capability="text", operation="complete", profile="biblr-biblical",
          expires=NOW + timedelta(days=1), max_calls=2):
    return AuthorizationGrant(
        grant_id="grant-1", provider_id=provider_id, model_id=model_id,
        capability=capability, operation=operation, max_cost=Decimal(max_cost),
        currency="USD", approved_by="owner", approved_at=NOW - timedelta(hours=1),
        expires_at=expires, max_calls=max_calls, editorial_profile_id=profile,
    )


def test_automatic_route_is_deterministic_quality_then_cost():
    registry = ProviderRegistry([
        provider("router", "fast", "0.02", quality=0.80),
        provider("router", "reasoner", "0.10", quality=0.95),
        provider("direct", "strong", "0.20", quality=0.95),
    ])
    decision = decide_route(request(), registry, grant=grant(), now=NOW)
    assert decision.status is DecisionStatus.PASS
    assert (decision.provider_id, decision.model_id) == ("router", "reasoner")


def test_automatic_route_prefers_an_authorized_candidate_over_paid_unapproved_option():
    registry = ProviderRegistry([
        provider("router", "premium", "0.30", quality=0.99),
        provider("local", "small", "0.00", quality=0.90),
    ])
    decision = decide_route(request(allow_zero=True), registry, now=NOW)
    assert decision.status is DecisionStatus.PASS
    assert (decision.provider_id, decision.model_id) == ("local", "small")


def test_manual_route_never_falls_back_to_another_model():
    registry = ProviderRegistry([
        provider("router", "selected", "0.10"),
        provider("direct", "fallback", "0.00", quality=1.0),
    ])
    pinned = request(mode=RouteMode.MANUAL, provider_id="router", model_id="selected")
    decision = decide_route(pinned, registry, grant=grant(model_id="selected"), now=NOW)
    assert decision.status is DecisionStatus.PASS
    assert (decision.provider_id, decision.model_id) == ("router", "selected")
    assert all(item.reason == "not_the_manually_selected_model"
               for item in decision.considered if item.provider_id == "direct")


def test_paid_route_requires_exact_scoped_grant():
    registry = ProviderRegistry([provider("router", "reasoner")])
    decision = decide_route(request(), registry, now=NOW)
    assert decision.status is DecisionStatus.NEEDS_APPROVAL
    assert decision.provider_id == "router"
    wrong = grant(model_id="other")
    assert decide_route(request(), registry, grant=wrong, now=NOW).status is DecisionStatus.NEEDS_APPROVAL
    assert decide_route(request(), registry, grant=grant(), now=NOW).status is DecisionStatus.PASS


def test_stale_price_and_unknown_capability_are_blocked():
    stale = ProviderRegistry([provider("router", "old", valid=False)])
    assert decide_route(request(), stale, grant=grant(model_id="old"), now=NOW).status is DecisionStatus.BLOCKED
    unsupported = ProviderRegistry([provider("router", "vision", capabilities=("image_understanding",),
                                               operations=("inspect",))])
    assert decide_route(request(), unsupported, now=NOW).status is DecisionStatus.BLOCKED


def test_zero_cost_requires_explicit_no_charge_policy():
    registry = ProviderRegistry([provider("local", "small", "0.00")])
    assert decide_route(request(), registry, now=NOW).status is DecisionStatus.NEEDS_APPROVAL
    allowed = decide_route(request(allow_zero=True), registry, now=NOW)
    assert allowed.status is DecisionStatus.PASS


def test_disabled_privacy_quality_and_commercial_constraints_are_enforced():
    disabled = ProviderRegistry([provider("router", "reasoner", enabled=False)])
    assert decide_route(request(), disabled, grant=grant(), now=NOW).status is DecisionStatus.BLOCKED
    local_only = ProviderRegistry([provider("router", "reasoner", privacy=("local_only",))])
    assert decide_route(request(privacy="remote_allowed"), local_only, grant=grant(), now=NOW).status is DecisionStatus.BLOCKED
    low_quality = ProviderRegistry([provider("router", "reasoner", quality=0.5)])
    assert decide_route(request(min_quality=0.8), low_quality, grant=grant(), now=NOW).status is DecisionStatus.BLOCKED
    no_commercial_rights = ProviderRegistry([provider("router", "reasoner", commercial=False)])
    assert decide_route(request(), no_commercial_rights, grant=grant(), now=NOW).status is DecisionStatus.BLOCKED
    expired_terms = ProviderRegistry([provider("router", "reasoner", terms_valid=False)])
    assert decide_route(request(), expired_terms, grant=grant(), now=NOW).status is DecisionStatus.BLOCKED


def test_manual_mode_requires_a_pinned_model():
    with pytest.raises(ValueError, match="manual routing requires"):
        request(mode=RouteMode.MANUAL)



def test_compute_deadline_selection():
    registry = ProviderRegistry([provider("local", "slow", "0", quality=0.99), provider("cloud", "fast", "0", quality=0.90)])
    decision = decide_route(request(allow_zero=True), registry, now=NOW, workload_seconds={("local", "slow"): 120, ("cloud", "fast"): 30}, deadline_seconds=60)
    assert decision.status is DecisionStatus.PASS
    assert decision.provider_id == "cloud"
    assert any(x.reason == "delivery_deadline_exceeded" for x in decision.considered)


@pytest.mark.parametrize("estimate", [None, 0, -1, True, float("nan"), float("inf"), 61])
def test_compute_invalid_or_excessive_estimate(estimate):
    registry = ProviderRegistry([provider("local", "small", "0")])
    result = decide_route(request(allow_zero=True), registry, now=NOW, workload_seconds={("local", "small"): estimate}, deadline_seconds=60)
    assert result.status is DecisionStatus.BLOCKED


@pytest.mark.parametrize("deadline", [0, -1, True, float("nan"), float("inf")])
def test_invalid_compute_deadline(deadline):
    with pytest.raises(ValueError):
        decide_route(request(), ProviderRegistry(), now=NOW, deadline_seconds=deadline)


def test_compute_deadline_preserves_manual_selection():
    registry = ProviderRegistry([provider("local", "slow", "0"), provider("cloud", "fast", "0")])
    pinned = request(mode=RouteMode.MANUAL, provider_id="local", model_id="slow", allow_zero=True)
    result = decide_route(pinned, registry, now=NOW, workload_seconds={("local", "slow"): 120, ("cloud", "fast"): 30}, deadline_seconds=60)
    assert result.status is DecisionStatus.BLOCKED



def test_renderer_workload_drives_route():
    from vbp.renderers.base import estimate_frame_workload
    registry = ProviderRegistry([provider("local", "slow", "0"), provider("cloud", "fast", "0")])
    estimates = {("local", "slow"): estimate_frame_workload(90, 25, 3.24)["estimated_seconds"], ("cloud", "fast"): estimate_frame_workload(90, 25, 0.1)["estimated_seconds"]}
    result = decide_route(request(allow_zero=True), registry, now=NOW, workload_seconds=estimates, deadline_seconds=600)
    assert result.status is DecisionStatus.PASS
    assert result.provider_id == "cloud"
