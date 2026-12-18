import base64
import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import rfc8785
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from vbp.multimodal.reviewer_proof import (
    DOMAIN,
    PAYLOAD_SCHEMA,
    TRUST_SCHEMA,
    ReviewerProofError,
    verify_decision_envelope,
)


NOW = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _fixture(*, decision="APPROVE", subject="reviewer-2"):
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    request = {
        "request_id": "request-001",
        "provider_id": "cloudflare",
        "model_id": "flux-test",
        "capability": "image_generation",
        "operation": "generate",
        "max_cost": "0.25",
        "currency": "USD",
        "max_calls": 2,
        "requested_by": "producer-1",
        "requested_at": "2026-12-18T11:00:00Z",
        "expires_at": "2026-12-19T11:00:00Z",
        "editorial_profile_id": "biblr-biblical",
    }
    payload = {
        "schema": PAYLOAD_SCHEMA,
        "decision_id": str(uuid.uuid4()),
        "request_id": request["request_id"],
        "request_sha256": hashlib.sha256(rfc8785.dumps(request)).hexdigest(),
        "decision": decision,
        "reviewer_subject": subject,
        "key_id": "reviewer-key-1",
        "reviewer_role": "multimodal-reviewer",
        "issued_at": NOW.isoformat().replace("+00:00", "Z"),
        "expires_at": (NOW + timedelta(minutes=5)).isoformat().replace("+00:00", "Z"),
        "nonce": _b64(b"n" * 32),
        "reason": "policy review complete" if decision == "REJECT" else None,
    }
    signature = private.sign(DOMAIN + rfc8785.dumps(payload))
    envelope = json.dumps({"payload": payload, "signature": _b64(signature)})
    trust = {
        "schema": TRUST_SCHEMA,
        "keys": [{
            "key_id": "reviewer-key-1",
            "subject": subject,
            "role": "multimodal-reviewer",
            "public_key": _b64(public),
            "scopes": [{
                "provider_id": "cloudflare",
                "model_id": "flux-test",
                "capability": "image_generation",
                "operation": "generate",
                "currency": "USD",
                "max_cost": "1.00",
                "max_calls": 5,
            }],
            "not_before": (NOW - timedelta(days=1)).isoformat().replace("+00:00", "Z"),
            "expires_at": (NOW + timedelta(days=30)).isoformat().replace("+00:00", "Z"),
            "revoked": False,
        }],
    }
    return envelope, json.dumps(trust), request, payload, private


def test_verifies_valid_approval_proof_without_mutating_ledger():
    envelope, trust, request, payload, _ = _fixture()
    verified = verify_decision_envelope(envelope, trust, request, now=NOW)
    assert verified.decision == "APPROVE"
    assert verified.request_id == request["request_id"]
    assert verified.reviewer_subject == "reviewer-2"
    assert verified.decision_id == payload["decision_id"]


def test_verifies_valid_rejection_with_signed_reason():
    envelope, trust, request, _, _ = _fixture(decision="REJECT")
    verified = verify_decision_envelope(envelope, trust, request, now=NOW)
    assert verified.decision == "REJECT"


def test_rejects_modified_request_snapshot():
    envelope, trust, request, _, _ = _fixture()
    request["max_cost"] = "0.26"
    with pytest.raises(ReviewerProofError, match="digest mismatch"):
        verify_decision_envelope(envelope, trust, request, now=NOW)


def test_rejects_forged_signature():
    envelope, trust, request, _, _ = _fixture()
    data = json.loads(envelope)
    data["signature"] = _b64(b"x" * 64)
    with pytest.raises(ReviewerProofError, match="signature verification failed"):
        verify_decision_envelope(json.dumps(data), trust, request, now=NOW)


def test_rejects_requester_self_approval():
    envelope, trust, request, _, _ = _fixture(subject="producer-1")
    with pytest.raises(ReviewerProofError, match="requester cannot"):
        verify_decision_envelope(envelope, trust, request, now=NOW)


def test_rejects_duplicate_json_keys():
    envelope, trust, request, _, _ = _fixture()
    duplicate = envelope.replace('"signature":', '"payload": {}, "signature":')
    with pytest.raises(ReviewerProofError, match="duplicate JSON"):
        verify_decision_envelope(duplicate, trust, request, now=NOW)


def test_rejects_unknown_or_revoked_key():
    envelope, trust, request, _, _ = _fixture()
    data = json.loads(trust)
    data["keys"][0]["revoked"] = True
    with pytest.raises(ReviewerProofError, match="revoked"):
        verify_decision_envelope(envelope, json.dumps(data), request, now=NOW)


def test_rejects_scope_exceeding_trusted_budget():
    envelope, trust, request, _, _ = _fixture()
    data = json.loads(trust)
    data["keys"][0]["scopes"][0]["max_cost"] = "0.10"
    with pytest.raises(ReviewerProofError, match="no matching authority scope"):
        verify_decision_envelope(envelope, json.dumps(data), request, now=NOW)


def test_rejects_expired_proof():
    envelope, trust, request, _, _ = _fixture()
    with pytest.raises(ReviewerProofError, match="expired"):
        verify_decision_envelope(envelope, trust, request, now=NOW + timedelta(minutes=6))


def test_rejects_unsigned_or_empty_rejection_reason():
    envelope, trust, request, payload, private = _fixture(decision="REJECT")
    payload["reason"] = " "
    signature = private.sign(DOMAIN + rfc8785.dumps(payload))
    data = {"payload": payload, "signature": _b64(signature)}
    with pytest.raises(ReviewerProofError, match="rejection requires"):
        verify_decision_envelope(json.dumps(data), trust, request, now=NOW)
