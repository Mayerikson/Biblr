from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from vbp.multimodal import (
    AuthorizationGrant, AuthorizationLedger, CapabilityRequest,
    DispatchBlocked, DispatchOutcome, PriceQuote, ProviderCapability,
    ProviderRegistry, RouteMode, dispatch_authorized,
)


NOW = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)


def quote(cost="0.10"):
    return PriceQuote(
        estimated_cost=Decimal(cost), currency="USD", unit="operation",
        source="official test fixture", verified_at=NOW - timedelta(hours=1),
        valid_until=NOW + timedelta(days=1),
    )


def registry(cost="0.10"):
    return ProviderRegistry([ProviderCapability(
        provider_id="router", model_id="model-a",
        capabilities=frozenset({"text"}), operations=frozenset({"complete"}),
        price=quote(cost), quality_score=0.95, enabled=True,
        privacy_classes=frozenset({"remote_allowed"}), commercial_use=True,
        commercial_terms_source="official test terms",
        commercial_terms_verified_at=NOW - timedelta(hours=1),
        commercial_terms_valid_until=NOW + timedelta(days=1),
    )])


def request(*, allow_zero=False, key="dispatch-1"):
    return CapabilityRequest(
        task_id="task-1", capability="text", operation="complete",
        editorial_profile_id="biblr-biblical", mode=RouteMode.AUTOMATIC,
        idempotency_key=key, allow_verified_zero_cost=allow_zero,
    )


def grant(max_cost="1.00"):
    return AuthorizationGrant(
        grant_id="grant-1", provider_id="router", model_id="model-a",
        capability="text", operation="complete", max_cost=Decimal(max_cost),
        currency="USD", approved_by="owner", approved_at=NOW - timedelta(hours=1),
        expires_at=NOW + timedelta(days=1), max_calls=2,
        editorial_profile_id="biblr-biblical",
    )


def test_paid_dispatch_reserves_before_start_and_settles_actual_usage(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    ledger._persist_grant(grant())
    called = []

    def executor(start):
        start()
        called.append("called")
        return DispatchOutcome({"ok": True}, Decimal("0.08"))

    receipt = dispatch_authorized(
        request(), registry(), ledger, grant=grant(), executor=executor, now=NOW,
    )
    assert called == ["called"]
    assert receipt.reservation_status == "SETTLED"
    assert receipt.value == {"ok": True}


def test_paid_dispatch_without_matching_grant_never_calls_executor(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    called = []
    with pytest.raises(DispatchBlocked):
        dispatch_authorized(
            request(), registry(), ledger,
            executor=lambda start: called.append("called"), now=NOW,
        )
    assert called == []


def test_zero_cost_dispatch_uses_explicit_no_charge_policy(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    called = []

    def executor(start):
        start()
        called.append(True)
        return "local-result"

    receipt = dispatch_authorized(
        request(allow_zero=True), registry("0.00"), ledger,
        executor=executor, now=NOW,
    )
    assert called == [True]
    assert receipt.reservation_status == "SETTLED_ESTIMATED"
    assert receipt.value == "local-result"


def test_failure_after_external_start_is_retained_as_unknown(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    limited_grant = grant(max_cost="0.10")
    ledger._persist_grant(limited_grant)

    def executor(start):
        start()
        raise TimeoutError("response lost after dispatch")

    with pytest.raises(TimeoutError):
        dispatch_authorized(
            request(), registry(), ledger, grant=limited_grant, executor=executor, now=NOW,
        )
    with pytest.raises(PermissionError, match="spend ceiling"):
        ledger.reserve(
            grant_id="grant-1", request=request(key="second"), provider_id="router",
            model_id="model-a", quote=quote("0.10"), now=NOW,
        )


def test_preflight_failure_releases_reservation_without_dispatch(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    ledger._persist_grant(grant())

    def executor(start):
        raise ValueError("local validation failed before dispatch")

    with pytest.raises(ValueError):
        dispatch_authorized(
            request(), registry(), ledger, grant=grant(), executor=executor, now=NOW,
        )
    replay = ledger.reserve(
        grant_id="grant-1", request=request(), provider_id="router",
        model_id="model-a", quote=quote(), now=NOW,
    )
    assert replay["status"] == "RELEASED"


def test_cache_hit_or_local_result_releases_reservation(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    ledger._persist_grant(grant())
    receipt = dispatch_authorized(
        request(), registry(), ledger, grant=grant(),
        executor=lambda start: {"cache": True}, now=NOW,
    )
    assert receipt.reservation_status == "RELEASED"
    assert receipt.value == {"cache": True}


def test_actual_overrun_is_recorded(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    limited_grant = grant(max_cost="0.10")
    ledger._persist_grant(limited_grant)

    def executor(start):
        start()
        return DispatchOutcome("ok", Decimal("0.20"))

    receipt = dispatch_authorized(
        request(), registry(), ledger, grant=limited_grant,
        executor=executor, now=NOW,
    )
    assert receipt.reservation_status == "OVERRUN"


def test_estimated_settlement_can_be_reconciled_with_actual_usage(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    ledger._persist_grant(grant())
    receipt = dispatch_authorized(
        request(), registry(), ledger, grant=grant(),
        executor=lambda start: (start() or "ok"), now=NOW,
    )
    assert receipt.reservation_status == "SETTLED_ESTIMATED"
    reconciled = ledger.reconcile(receipt.reservation_id, Decimal("0.07"), now=NOW)
    assert reconciled["status"] == "SETTLED"
    assert Decimal(reconciled["actual_cost"]) == Decimal("0.07")


def test_dispatch_rejects_mismatched_grant_identifier(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    with pytest.raises(DispatchBlocked, match="grant_id_mismatch"):
        dispatch_authorized(
            request(), registry(), ledger, grant=grant(), grant_id="another",
            executor=lambda start: start(), now=NOW,
        )



def test_replayed_idempotency_key_never_executes_a_second_time(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    ledger._persist_grant(grant())
    calls = []

    def executor(start):
        start()
        calls.append("one")
        return DispatchOutcome("done", Decimal("0.08"))

    first = dispatch_authorized(
        request(), registry(), ledger, grant=grant(), executor=executor, now=NOW,
    )
    assert first.reservation_status == "SETTLED"
    with pytest.raises(DispatchBlocked, match="idempotency_key_already_used"):
        dispatch_authorized(
            request(), registry(), ledger, grant=grant(), executor=executor, now=NOW,
        )
    assert calls == ["one"]


def test_revoked_grant_is_rechecked_at_dispatch_boundary(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    approved = grant()
    ledger._persist_grant(approved)
    external_calls = []

    def executor(start):
        assert ledger.revoke_grant(approved.grant_id, now=NOW)
        start()
        external_calls.append("provider")

    with pytest.raises(PermissionError, match="revoked before dispatch"):
        dispatch_authorized(
            request(), registry(), ledger, grant=approved,
            executor=executor, now=NOW,
        )
    assert external_calls == []
    reservations = ledger.list_reservations(limit=10, grant_id=approved.grant_id)
    assert len(reservations) == 1
    assert reservations[0]["status"] == "RELEASED"


def test_executor_cannot_swallow_dispatch_boundary_authorization_failure(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    approved = grant()
    ledger._persist_grant(approved)
    external_calls = []

    def executor(start):
        assert ledger.revoke_grant(approved.grant_id, now=NOW)
        try:
            start()
        except PermissionError:
            return "executor swallowed the denial"
        external_calls.append("provider")
        return "incorrect success"

    with pytest.raises(PermissionError, match="revoked before dispatch"):
        dispatch_authorized(
            request(), registry(), ledger, grant=approved,
            executor=executor, now=NOW,
        )
    assert external_calls == []
    reservations = ledger.list_reservations(limit=10, grant_id=approved.grant_id)
    assert len(reservations) == 1
    assert reservations[0]["status"] == "RELEASED"


def test_settlement_failure_after_provider_success_is_marked_unknown(tmp_path, monkeypatch):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    ledger._persist_grant(grant())
    original_settle = ledger.settle

    def fail_settlement(*args, **kwargs):
        raise RuntimeError("ledger write unavailable")

    monkeypatch.setattr(ledger, "settle", fail_settlement)

    def executor(start):
        start()
        return DispatchOutcome("provider completed", Decimal("0.08"))

    with pytest.raises(RuntimeError, match="ledger write unavailable"):
        dispatch_authorized(
            request(), registry(), ledger, grant=grant(),
            executor=executor, now=NOW,
        )

    reservations = ledger.list_reservations(limit=10, grant_id="grant-1")
    assert len(reservations) == 1
    assert reservations[0]["status"] == "UNKNOWN"
    monkeypatch.setattr(ledger, "settle", original_settle)
    reconciled = ledger.reconcile(
        reservations[0]["reservation_id"], Decimal("0.08"), now=NOW,
    )
    assert reconciled["status"] == "SETTLED"


def test_estimated_settlement_failure_after_provider_success_is_marked_unknown(tmp_path, monkeypatch):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    ledger._persist_grant(grant())
    original_settle_estimated = ledger.settle_estimated

    def fail_estimated_settlement(*args, **kwargs):
        raise RuntimeError("estimated ledger write unavailable")

    monkeypatch.setattr(ledger, "settle_estimated", fail_estimated_settlement)

    def executor(start):
        start()
        return "provider completed without usage receipt"

    with pytest.raises(RuntimeError, match="estimated ledger write unavailable"):
        dispatch_authorized(
            request(), registry(), ledger, grant=grant(),
            executor=executor, now=NOW,
        )

    reservations = ledger.list_reservations(limit=10, grant_id="grant-1")
    assert len(reservations) == 1
    assert reservations[0]["status"] == "UNKNOWN"
    monkeypatch.setattr(ledger, "settle_estimated", original_settle_estimated)
    reconciled = ledger.reconcile(
        reservations[0]["reservation_id"], Decimal("0.06"), now=NOW,
    )
    assert reconciled["status"] == "SETTLED"
