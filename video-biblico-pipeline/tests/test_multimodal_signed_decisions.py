import base64
import hashlib
import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier

import pytest
import rfc8785
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from vbp.multimodal import (AuthorizationError, AuthorizationLedger, CapabilityRequest,
                            PriceQuote, RouteMode)
from vbp.multimodal.reviewer_proof import DOMAIN, PAYLOAD_SCHEMA, TRUST_SCHEMA


NOW = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _signed_fixture(ledger, request_id, *, decision="APPROVE", nonce=None):
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    snapshot = ledger.grant_request_snapshot(request_id)
    payload = {
        "schema": PAYLOAD_SCHEMA,
        "decision_id": str(uuid.uuid4()),
        "request_id": request_id,
        "request_sha256": hashlib.sha256(rfc8785.dumps(snapshot)).hexdigest(),
        "decision": decision,
        "reviewer_subject": "reviewer-2",
        "key_id": f"reviewer-key-{uuid.uuid4()}",
        "reviewer_role": "multimodal-reviewer",
        "issued_at": NOW.isoformat().replace("+00:00", "Z"),
        "expires_at": (NOW + timedelta(minutes=5)).isoformat().replace("+00:00", "Z"),
        "nonce": nonce or _b64(uuid.uuid4().bytes + uuid.uuid4().bytes),
        "reason": "outside approved editorial scope" if decision == "REJECT" else None,
    }
    signature = private.sign(DOMAIN + rfc8785.dumps(payload))
    envelope = json.dumps({"payload": payload, "signature": _b64(signature)})
    trust = {
        "schema": TRUST_SCHEMA,
        "keys": [{
            "key_id": payload["key_id"],
            "subject": "reviewer-2",
            "role": "multimodal-reviewer",
            "public_key": _b64(public),
            "scopes": [{
                "provider_id": snapshot["provider_id"],
                "model_id": snapshot["model_id"],
                "capability": snapshot["capability"],
                "operation": snapshot["operation"],
                "currency": snapshot["currency"],
                "max_cost": "1.00",
                "max_calls": 10,
            }],
            "not_before": (NOW - timedelta(days=1)).isoformat().replace("+00:00", "Z"),
            "expires_at": (NOW + timedelta(days=30)).isoformat().replace("+00:00", "Z"),
            "revoked": False,
        }],
    }
    return envelope, json.dumps(trust), payload


def _request(ledger, *, expiry=NOW + timedelta(days=1), max_cost="0.25"):
    return ledger.request_grant(
        provider_id="cloudflare", model_id="flux-test",
        capability="image_generation", operation="generate",
        max_cost=max_cost, currency="USD", requested_by="producer-1",
        expires_at=expiry, max_calls=2, editorial_profile_id="biblr-biblical",
        now=NOW,
    )


def test_signed_approval_atomically_creates_grant_and_audit(tmp_path):
    trust_path = tmp_path / "reviewers.json"
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3", trust_store_path=trust_path)
    request_id = _request(ledger)
    envelope, trust, payload = _signed_fixture(ledger, request_id)
    trust_path.write_text(trust, encoding="utf-8")

    result = ledger.apply_signed_decision(
        request_id, envelope_json=envelope, now=NOW
    )

    assert result["decision"] == "APPROVE"
    assert result["status"] == "APPROVED"
    assert result["reviewer_subject"] == "reviewer-2"
    assert result["grant_id"]
    request = ledger.list_grant_requests(status="APPROVED")[0]
    grant = ledger.get_grant(result["grant_id"])
    audit = ledger.list_reviewer_decisions()

    assert request["decision_reason"] is None
    assert request["decided_by"] == "reviewer-2"
    assert grant is not None
    assert grant.approved_by == "reviewer-2"
    assert grant.max_cost == 0.25
    assert audit[0]["decision_id"] == payload["decision_id"]
    assert audit[0]["nonce_sha256"] == hashlib.sha256(payload["nonce"].encode("ascii")).hexdigest()


def test_signed_rejection_is_audited_without_creating_grant(tmp_path):
    trust_path = tmp_path / "reviewers.json"
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3", trust_store_path=trust_path)
    request_id = _request(ledger)
    envelope, trust, _ = _signed_fixture(ledger, request_id, decision="REJECT")
    trust_path.write_text(trust, encoding="utf-8")

    result = ledger.apply_signed_decision(
        request_id, envelope_json=envelope, now=NOW
    )

    assert result["status"] == "REJECTED"
    assert result["grant_id"] is None
    request = ledger.list_grant_requests(status="REJECTED")[0]
    assert request["decision_reason"] == "outside approved editorial scope"
    assert ledger.list_grants() == []
    assert ledger.list_reviewer_decisions()[0]["decision"] == "REJECT"


def test_signed_decision_cannot_be_replayed(tmp_path):
    trust_path = tmp_path / "reviewers.json"
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3", trust_store_path=trust_path)
    request_id = _request(ledger)
    envelope, trust, _ = _signed_fixture(ledger, request_id)
    trust_path.write_text(trust, encoding="utf-8")
    ledger.apply_signed_decision(request_id, envelope_json=envelope, now=NOW)

    with pytest.raises(AuthorizationError, match="not pending"):
        ledger.apply_signed_decision(request_id, envelope_json=envelope, now=NOW)

    assert len(ledger.list_reviewer_decisions()) == 1
    assert len(ledger.list_grants()) == 1


def test_invalid_signature_leaves_request_and_grants_unchanged(tmp_path):
    trust_path = tmp_path / "reviewers.json"
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3", trust_store_path=trust_path)
    request_id = _request(ledger)
    envelope, trust, _ = _signed_fixture(ledger, request_id)
    trust_path.write_text(trust, encoding="utf-8")
    data = json.loads(envelope)
    data["signature"] = _b64(b"x" * 64)

    with pytest.raises(AuthorizationError, match="signature verification failed"):
        ledger.apply_signed_decision(
            request_id, envelope_json=json.dumps(data), now=NOW
        )

    assert len(ledger.list_grant_requests(status="PENDING")) == 1
    assert ledger.list_grants() == []
    assert ledger.list_reviewer_decisions() == []


def test_expired_request_cannot_be_approved_even_with_valid_signature(tmp_path):
    trust_path = tmp_path / "reviewers.json"
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3", trust_store_path=trust_path)
    request_id = _request(ledger, expiry=NOW + timedelta(minutes=1))
    envelope, trust, _ = _signed_fixture(ledger, request_id)
    trust_path.write_text(trust, encoding="utf-8")

    with pytest.raises(AuthorizationError, match="request has expired"):
        ledger.apply_signed_decision(
            request_id, envelope_json=envelope,
            now=NOW + timedelta(minutes=2),
        )

    assert len(ledger.list_grant_requests(status="PENDING")) == 1
    assert ledger.list_grants() == []


def test_concurrent_duplicate_approvals_apply_exactly_once(tmp_path):
    path = tmp_path / "state.sqlite3"
    trust_path = tmp_path / "reviewers.json"
    ledger = AuthorizationLedger(path, trust_store_path=trust_path)
    request_id = _request(ledger)
    envelope, trust, _ = _signed_fixture(ledger, request_id)
    trust_path.write_text(trust, encoding="utf-8")
    barrier = Barrier(2)

    def worker():
        local = AuthorizationLedger(path, trust_store_path=trust_path)
        barrier.wait(timeout=5)
        try:
            local.apply_signed_decision(
                request_id, envelope_json=envelope, now=NOW
            )
            return "APPROVED"
        except AuthorizationError:
            return "BLOCKED"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: worker(), range(2)))

    assert sorted(outcomes) == ["APPROVED", "BLOCKED"]
    assert len(ledger.list_reviewer_decisions()) == 1
    assert len(ledger.list_grants()) == 1


def test_nonce_is_unique_across_different_requests(tmp_path):
    trust_path = tmp_path / "reviewers.json"
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3", trust_store_path=trust_path)
    first_request = _request(ledger)
    second_request = _request(ledger)
    shared_nonce = _b64(b"z" * 32)
    first_envelope, first_trust, _ = _signed_fixture(
        ledger, first_request, nonce=shared_nonce
    )
    second_envelope, second_trust, _ = _signed_fixture(
        ledger, second_request, nonce=shared_nonce
    )
    combined_trust = json.loads(first_trust)
    combined_trust["keys"].extend(json.loads(second_trust)["keys"])
    trust_path.write_text(json.dumps(combined_trust), encoding="utf-8")
    ledger.apply_signed_decision(
        first_request, envelope_json=first_envelope, now=NOW
    )

    with pytest.raises(AuthorizationError, match="already been consumed"):
        ledger.apply_signed_decision(
            second_request, envelope_json=second_envelope, now=NOW
        )

    assert len(ledger.list_reviewer_decisions()) == 1
    assert len(ledger.list_grants()) == 1
    assert len(ledger.list_grant_requests(status="PENDING")) == 1


def test_signed_decision_fails_closed_without_host_trust_store(tmp_path):
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3")
    request_id = _request(ledger)
    envelope, trust, _ = _signed_fixture(ledger, request_id)

    with pytest.raises(AuthorizationError, match="trust store is not configured"):
        ledger.apply_signed_decision(
            request_id, envelope_json=envelope, now=NOW
        )

    assert len(ledger.list_grant_requests(status="PENDING")) == 1
    assert ledger.list_grants() == []
    assert ledger.list_reviewer_decisions() == []


def test_reviewer_decision_audit_is_append_only(tmp_path):
    import sqlite3

    trust_path = tmp_path / "reviewers.json"
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3", trust_store_path=trust_path)
    request_id = _request(ledger)
    envelope, trust, _ = _signed_fixture(ledger, request_id)
    trust_path.write_text(trust, encoding="utf-8")
    ledger.apply_signed_decision(request_id, envelope_json=envelope, now=NOW)
    decision_id = ledger.list_reviewer_decisions()[0]["decision_id"]

    with ledger._connect() as conn:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute(
                "UPDATE multimodal_reviewer_decisions SET reason = 'tampered' WHERE decision_id = ?",
                (decision_id,),
            )
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute(
                "DELETE FROM multimodal_reviewer_decisions WHERE decision_id = ?",
                (decision_id,),
            )

    assert ledger.list_reviewer_decisions()[0]["reason"] is None


def test_signed_zero_ceiling_never_authorizes_positive_quote_or_more_spend(tmp_path):
    from decimal import Decimal

    trust_path = tmp_path / "reviewers.json"
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3", trust_store_path=trust_path)
    request_id = _request(ledger, max_cost="0")
    envelope, trust, _ = _signed_fixture(ledger, request_id)
    trust_data = json.loads(trust)
    trust_data["keys"][0]["scopes"][0]["max_cost"] = "0"
    trust_path.write_text(json.dumps(trust_data), encoding="utf-8")
    result = ledger.apply_signed_decision(request_id, envelope_json=envelope, now=NOW)
    grant = ledger.get_signed_grant(result["grant_id"])
    assert grant.max_cost == Decimal("0")

    def reserve(key, cost):
        return ledger.reserve(
            grant_id=grant.grant_id, provider_id="cloudflare", model_id="flux-test",
            request=CapabilityRequest(
                task_id="synthetic-task", capability="image_generation", operation="generate",
                editorial_profile_id="biblr-biblical", mode=RouteMode.MANUAL,
                requested_provider="cloudflare", requested_model="flux-test",
                idempotency_key=key,
            ),
            quote=PriceQuote(
                estimated_cost=Decimal(cost), currency="USD", unit="request",
                source="synthetic no-charge fixture only", verified_at=NOW - timedelta(minutes=1),
                valid_until=NOW + timedelta(hours=1),
            ), now=NOW,
        )

    with pytest.raises(AuthorizationError, match="cost ceiling"):
        reserve("synthetic-paid", "0.01")
    item = reserve("synthetic-free", "0")
    ledger.mark_started(item["reservation_id"], now=NOW)
    assert ledger.settle(item["reservation_id"], Decimal("0.01"), now=NOW)["status"] == "OVERRUN"
    with pytest.raises(AuthorizationError, match="spend ceiling"):
        reserve("synthetic-free-after-overrun", "0")


def test_zero_ceiling_reviewer_cannot_approve_positive_request(tmp_path):
    trust_path = tmp_path / "reviewers.json"
    ledger = AuthorizationLedger(tmp_path / "state.sqlite3", trust_store_path=trust_path)
    request_id = _request(ledger)
    envelope, trust, _ = _signed_fixture(ledger, request_id)
    trust_data = json.loads(trust)
    trust_data["keys"][0]["scopes"][0]["max_cost"] = "0"
    trust_path.write_text(json.dumps(trust_data), encoding="utf-8")
    with pytest.raises(AuthorizationError, match="authority scope"):
        ledger.apply_signed_decision(request_id, envelope_json=envelope, now=NOW)
    assert ledger.list_grants() == []
