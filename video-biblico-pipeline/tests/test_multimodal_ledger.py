from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from threading import Barrier

import pytest

from vbp.multimodal import (
    AuthorizationError, AuthorizationGrant, AuthorizationLedger, CapabilityRequest,
    PriceQuote, ReservationConflict, RouteMode,
)


NOW = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)


def grant(*, max_cost="1.00", max_calls=3, expires=NOW + timedelta(days=1)):
    return AuthorizationGrant(
        grant_id="grant-1", provider_id="router", model_id="reasoner",
        capability="text", operation="complete", max_cost=Decimal(max_cost),
        currency="USD", approved_by="owner", approved_at=NOW - timedelta(hours=1),
        expires_at=expires, max_calls=max_calls, editorial_profile_id="biblr-biblical",
    )


def request(key="idempotency-1"):
    return CapabilityRequest(
        task_id="task-1", capability="text", operation="complete",
        editorial_profile_id="biblr-biblical", mode=RouteMode.AUTOMATIC,
        idempotency_key=key,
    )


def quote(cost="0.40"):
    return PriceQuote(
        estimated_cost=Decimal(cost), currency="USD", unit="request",
        source="official test fixture", verified_at=NOW - timedelta(hours=1),
        valid_until=NOW + timedelta(days=1),
    )


def reserve(ledger, key="idempotency-1", cost="0.40"):
    return ledger.reserve(
        grant_id="grant-1", request=request(key), provider_id="router",
        model_id="reasoner", quote=quote(cost), now=NOW,
    )


def test_public_add_grant_fails_closed_without_authenticated_approval(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    with pytest.raises(AuthorizationError, match="authenticated approval"):
        ledger.add_grant(grant())
    assert ledger.list_grants() == []


def test_reservation_survives_reopening_and_settles(tmp_path):
    path = tmp_path / "multimodal.sqlite3"
    ledger = AuthorizationLedger(path)
    ledger._persist_grant(grant())
    created = reserve(ledger)
    assert created["status"] == "RESERVED"
    ledger.mark_started(created["reservation_id"], now=NOW)
    reopened = AuthorizationLedger(path)
    settled = reopened.settle(created["reservation_id"], Decimal("0.35"), now=NOW)
    assert settled["status"] == "SETTLED"
    assert Decimal(settled["actual_cost"]) == Decimal("0.35")
    assert reopened.settle(created["reservation_id"], Decimal("0.35"), now=NOW)["status"] == "SETTLED"


def test_idempotency_prevents_duplicate_reservation(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    ledger._persist_grant(grant())
    first = reserve(ledger)
    again = reserve(ledger)
    assert first["reservation_id"] == again["reservation_id"]
    with pytest.raises(ReservationConflict):
        reserve(ledger, cost="0.50")


def test_concurrent_reservations_cannot_exceed_grant_ceiling(tmp_path):
    path = tmp_path / "state.sqlite3"
    ledger = AuthorizationLedger(path)
    ledger._persist_grant(grant(max_cost="0.50", max_calls=5))
    barrier = Barrier(2)

    def worker(key):
        local = AuthorizationLedger(path)
        barrier.wait(timeout=5)
        try:
            local.reserve(
                grant_id="grant-1", request=request(key), provider_id="router",
                model_id="reasoner", quote=quote("0.40"), now=NOW,
            )
            return "RESERVED"
        except AuthorizationError:
            return "BLOCKED"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(worker, ("first", "second")))
    assert sorted(outcomes) == ["BLOCKED", "RESERVED"]


def test_unknown_outcome_keeps_reservation_and_cannot_be_released(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    ledger._persist_grant(grant(max_cost="0.50", max_calls=3))
    item = reserve(ledger, cost="0.40")
    ledger.mark_started(item["reservation_id"], now=NOW)
    unknown = ledger.mark_unknown(item["reservation_id"], now=NOW)
    assert unknown["status"] == "UNKNOWN"
    with pytest.raises(ReservationConflict):
        ledger.release(item["reservation_id"], now=NOW)
    with pytest.raises(AuthorizationError, match="spend ceiling"):
        reserve(ledger, key="second", cost="0.20")


def test_release_is_allowed_only_before_dispatch(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    ledger._persist_grant(grant())
    item = reserve(ledger)
    released = ledger.release(item["reservation_id"], now=NOW)
    assert released["status"] == "RELEASED"
    assert reserve(ledger, key="second", cost="0.90")["status"] == "RESERVED"


def test_overrun_is_recorded_and_settlement_is_idempotent(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    ledger._persist_grant(grant(max_cost="0.50"))
    item = reserve(ledger, cost="0.40")
    ledger.mark_started(item["reservation_id"], now=NOW)
    settled = ledger.settle(item["reservation_id"], Decimal("0.60"), now=NOW)
    assert settled["status"] == "OVERRUN"
    assert Decimal(settled["actual_cost"]) == Decimal("0.60")
    assert ledger.settle(item["reservation_id"], Decimal("0.60"), now=NOW)["status"] == "OVERRUN"
    with pytest.raises(ReservationConflict):
        ledger.settle(item["reservation_id"], Decimal("0.61"), now=NOW)


def test_revoked_or_expired_grants_cannot_reserve(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    ledger._persist_grant(grant())
    assert ledger.revoke_grant("grant-1", now=NOW)
    with pytest.raises(AuthorizationError):
        reserve(ledger)



def test_verified_zero_cost_policy_can_be_reserved_without_a_paid_grant(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "free.sqlite3")
    free_request = CapabilityRequest(
        task_id="free-task", capability="text", operation="complete",
        editorial_profile_id="biblr-biblical", mode=RouteMode.AUTOMATIC,
        idempotency_key="free-operation", allow_verified_zero_cost=True,
    )
    item = ledger.reserve(
        grant_id=None, request=free_request, provider_id="local", model_id="small",
        quote=quote("0.00"), now=NOW,
    )
    assert item["status"] == "RESERVED"
    ledger.mark_started(item["reservation_id"], now=NOW)
    settled = ledger.settle(item["reservation_id"], Decimal("0.00"), now=NOW)
    assert settled["status"] == "SETTLED"


def test_zero_cost_reservation_flags_any_unexpected_charge(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "free.sqlite3")
    free_request = CapabilityRequest(
        task_id="free-task", capability="text", operation="complete",
        editorial_profile_id="biblr-biblical", mode=RouteMode.AUTOMATIC,
        idempotency_key="free-operation", allow_verified_zero_cost=True,
    )
    item = ledger.reserve(
        grant_id=None, request=free_request, provider_id="local", model_id="small",
        quote=quote("0.00"), now=NOW,
    )
    ledger.mark_started(item["reservation_id"], now=NOW)
    settled = ledger.settle(item["reservation_id"], Decimal("0.01"), now=NOW)
    assert settled["status"] == "OVERRUN"


def test_zero_cost_without_explicit_policy_cannot_reserve_without_grant(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "free.sqlite3")
    with pytest.raises(AuthorizationError):
        ledger.reserve(
            grant_id=None, request=request(), provider_id="local", model_id="small",
            quote=quote("0.00"), now=NOW,
        )



def test_read_only_audit_lists_grants_and_reservations_without_secrets(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    ledger._persist_grant(grant())
    item = reserve(ledger)
    grants = ledger.list_grants()
    reservations = ledger.list_reservations(grant_id="grant-1")
    summary = ledger.audit_summary()

    assert len(grants) == 1
    assert grants[0]["grant_id"] == "grant-1"
    assert len(reservations) == 1
    assert reservations[0]["reservation_id"] == item["reservation_id"]
    assert summary == {
        "grants_total": 1,
        "grants_revoked": 0,
        "grant_requests_by_status": {},
        "reservations_by_status": {"RESERVED": 1},
    }


def test_audit_filters_and_revocation_are_idempotent(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    ledger._persist_grant(grant())
    item = reserve(ledger)
    assert ledger.list_grants(include_revoked=False)[0]["grant_id"] == "grant-1"
    assert ledger.list_reservations(status="RESERVED")[0]["reservation_id"] == item["reservation_id"]
    assert ledger.revoke_grant("grant-1", now=NOW) is True
    assert ledger.revoke_grant("grant-1", now=NOW) is False
    assert ledger.list_grants(include_revoked=False) == []
    assert ledger.audit_summary()["grants_revoked"] == 1


@pytest.mark.parametrize("limit", [0, -1, 1001, True])
def test_audit_rejects_unsafe_or_unbounded_limits(tmp_path, limit):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    with pytest.raises(ValueError):
        ledger.list_grants(limit=limit)
    with pytest.raises(ValueError):
        ledger.list_reservations(limit=limit)


def test_audit_rejects_unknown_reservation_status(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    with pytest.raises(ValueError, match="invalid reservation status"):
        ledger.list_reservations(status="MAGIC")



def _request_grant(ledger, *, requested_by="producer", expires=NOW + timedelta(days=2)):
    return ledger.request_grant(
        provider_id="cloudflare", model_id="flux-test",
        capability="image_generation", operation="generate",
        max_cost=Decimal("0.25"), currency="USD",
        requested_by=requested_by, expires_at=expires,
        max_calls=2, editorial_profile_id="biblr-biblical", now=NOW,
    )


def test_grant_request_is_pending_and_does_not_authorize_dispatch(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    request_id = _request_grant(ledger)
    assert ledger.get_grant(request_id) is None
    assert ledger.list_grants() == []
    requests = ledger.list_grant_requests(status="PENDING")
    assert len(requests) == 1
    assert requests[0]["request_id"] == request_id
    assert requests[0]["status"] == "PENDING"


def test_grant_approval_fails_closed_without_authenticated_reviewer_proof(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    request_id = _request_grant(ledger, requested_by="alice")

    # A different free-form name is not proof that a second person approved.
    with pytest.raises(AuthorizationError, match="authenticated reviewer proof"):
        ledger.approve_grant_request(request_id, approved_by="bob", now=NOW)

    assert ledger.list_grant_requests(status="PENDING")[0]["request_id"] == request_id
    assert ledger.list_grants() == []
    assert ledger.list_grant_requests(status="APPROVED") == []


def test_expired_grant_request_is_marked_expired_and_never_issued(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    request_id = _request_grant(ledger, expires=NOW + timedelta(minutes=1))
    with pytest.raises(AuthorizationError, match="expired"):
        ledger.approve_grant_request(
            request_id, approved_by="reviewer", now=NOW + timedelta(minutes=2)
        )
    assert ledger.list_grant_requests(status="EXPIRED")[0]["request_id"] == request_id
    assert ledger.list_grants() == []


def test_grant_request_rejects_naive_expiry_and_invalid_limits(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    with pytest.raises(Exception):
        ledger.request_grant(
            provider_id="cloudflare", model_id="flux-test",
            capability="image_generation", operation="generate",
            max_cost="0.25", currency="USD", requested_by="producer",
            expires_at=datetime(2026, 12, 19), now=NOW,
        )
    with pytest.raises(Exception):
        ledger.request_grant(
            provider_id="cloudflare", model_id="flux-test",
            capability="image_generation", operation="generate",
            max_cost="0.25", currency="USD", requested_by="producer",
            expires_at=NOW + timedelta(days=1), max_calls=True, now=NOW,
        )



def test_audit_summary_reports_pending_grant_requests(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    _request_grant(ledger)
    summary = ledger.audit_summary()
    assert summary["grant_requests_by_status"] == {"PENDING": 1}
    assert summary["grants_total"] == 0
    assert summary["reservations_by_status"] == {}



def test_grant_request_rejection_requires_independent_reviewer_and_reason(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    request_id = _request_grant(ledger, requested_by="alice")
    with pytest.raises(AuthorizationError, match="different people"):
        ledger.reject_grant_request(request_id, rejected_by="Alice", reason="policy", now=NOW)
    with pytest.raises(Exception, match="reason"):
        ledger.reject_grant_request(request_id, rejected_by="bob", reason=" ", now=NOW)
    assert ledger.reject_grant_request(
        request_id, rejected_by="bob", reason="budget not approved", now=NOW
    )
    row = ledger.list_grant_requests(status="REJECTED")[0]
    assert row["request_id"] == request_id
    assert row["decided_by"] == "bob"
    assert row["decision_reason"] == "budget not approved"
    assert ledger.list_grants() == []


def test_expiry_sweep_marks_only_elapsed_pending_requests(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    expired = _request_grant(ledger, expires=NOW + timedelta(minutes=1))
    current = _request_grant(ledger, expires=NOW + timedelta(days=1))
    assert ledger.expire_pending_grant_requests(now=NOW) == 0
    assert ledger.expire_pending_grant_requests(now=NOW + timedelta(minutes=2)) == 1
    assert ledger.list_grant_requests(status="EXPIRED")[0]["request_id"] == expired
    assert ledger.list_grant_requests(status="PENDING")[0]["request_id"] == current
    assert ledger.expire_pending_grant_requests(now=NOW + timedelta(days=2)) == 1
    assert ledger.list_grant_requests(status="PENDING") == []
    assert ledger.list_grants() == []



def test_existing_request_table_is_migrated_with_rejection_reason_column(tmp_path):
    import sqlite3

    path = tmp_path / "legacy.sqlite3"
    conn = sqlite3.connect(path)
    conn.executescript("""
        CREATE TABLE multimodal_grants (
            grant_id TEXT PRIMARY KEY, provider_id TEXT NOT NULL, model_id TEXT NOT NULL,
            capability TEXT NOT NULL, operation TEXT NOT NULL, max_cost TEXT NOT NULL,
            currency TEXT NOT NULL, approved_by TEXT NOT NULL, approved_at TEXT NOT NULL,
            expires_at TEXT NOT NULL, max_calls INTEGER NOT NULL,
            editorial_profile_id TEXT, revoked_at TEXT
        );
        CREATE TABLE multimodal_reservations (
            reservation_id TEXT PRIMARY KEY, idempotency_key TEXT NOT NULL UNIQUE,
            grant_id TEXT, provider_id TEXT NOT NULL, model_id TEXT NOT NULL,
            capability TEXT NOT NULL, operation TEXT NOT NULL,
            editorial_profile_id TEXT NOT NULL, estimated_cost TEXT NOT NULL,
            actual_cost TEXT, currency TEXT NOT NULL, status TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE multimodal_grant_requests (
            request_id TEXT PRIMARY KEY, provider_id TEXT NOT NULL, model_id TEXT NOT NULL,
            capability TEXT NOT NULL, operation TEXT NOT NULL, max_cost TEXT NOT NULL,
            currency TEXT NOT NULL, requested_by TEXT NOT NULL, requested_at TEXT NOT NULL,
            expires_at TEXT NOT NULL, max_calls INTEGER NOT NULL,
            editorial_profile_id TEXT, status TEXT NOT NULL, decided_by TEXT,
            decided_at TEXT, grant_id TEXT UNIQUE
        );
    """)
    conn.close()

    ledger = AuthorizationLedger(path)
    with ledger._connect() as migrated:
        columns = {row["name"] for row in migrated.execute(
            "PRAGMA table_info(multimodal_grant_requests)"
        ).fetchall()}
    assert "decision_reason" in columns



@pytest.mark.parametrize("amount", ["0", "-0.01"])
def test_grant_request_rejects_zero_or_negative_budget(tmp_path, amount):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    with pytest.raises(Exception, match="greater than zero"):
        ledger.request_grant(
            provider_id="cloudflare", model_id="flux-test",
            capability="image_generation", operation="generate",
            max_cost=amount, currency="USD", requested_by="producer",
            expires_at=NOW + timedelta(days=1), now=NOW,
        )


@pytest.mark.parametrize("calls", [0, -1, 1001, True])
def test_grant_request_rejects_unbounded_call_count(tmp_path, calls):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    with pytest.raises(Exception, match="between 1 and 1000"):
        ledger.request_grant(
            provider_id="cloudflare", model_id="flux-test",
            capability="image_generation", operation="generate",
            max_cost="0.25", currency="USD", requested_by="producer",
            expires_at=NOW + timedelta(days=1), max_calls=calls, now=NOW,
        )
