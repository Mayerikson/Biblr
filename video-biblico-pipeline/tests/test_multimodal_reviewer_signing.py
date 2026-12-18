import base64
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from vbp.multimodal.reviewer_proof import TRUST_SCHEMA, ReviewerProofError, validate_trust_store, verify_decision_envelope
from vbp.multimodal.reviewer_signing import create_keypair, sign_decision


NOW = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
PASSPHRASE = "local-test-passphrase-2026"


def _snapshot():
    return {
        "request_id": "request-sign-001",
        "provider_id": "cloudflare",
        "model_id": "flux-test",
        "capability": "image_generation",
        "operation": "generate",
        "max_cost": "0.25",
        "currency": "USD",
        "max_calls": 2,
        "requested_by": "producer-1",
        "requested_at": "2026-12-18T11:00:00+00:00",
        "expires_at": "2026-12-19T11:00:00+00:00",
        "editorial_profile_id": "biblr-biblical",
    }


def _keypair(tmp_path):
    private = tmp_path / "reviewer-private.pem"
    public = tmp_path / "reviewer-public.json"
    result = create_keypair(
        private, public, key_id="reviewer-key-test",
        subject="reviewer-2", passphrase=PASSPHRASE,
    )
    return private, json.loads(public.read_text(encoding="utf-8")), result


def _trust(public):
    return {
        "schema": TRUST_SCHEMA,
        "keys": [{
            **{key: public[key] for key in ("key_id", "subject", "role", "public_key")},
            "scopes": [{
                "provider_id": "cloudflare", "model_id": "flux-test",
                "capability": "image_generation", "operation": "generate",
                "currency": "USD", "max_cost": "1.00", "max_calls": 10,
            }],
            "not_before": (NOW - timedelta(days=1)).isoformat(),
            "expires_at": (NOW + timedelta(days=30)).isoformat(),
            "revoked": False,
        }],
    }


def test_keygen_creates_encrypted_private_key_and_public_only_metadata(tmp_path):
    private, public, result = _keypair(tmp_path)
    pem = private.read_bytes()
    assert b"ENCRYPTED" in pem
    assert "public_key" in public
    assert "private_key" not in public
    assert public["key_id"] == "reviewer-key-test"
    assert result["public_key_sha256"]
    if os.name != "nt":
        assert private.stat().st_mode & 0o077 == 0


def test_keygen_refuses_to_overwrite_existing_key_material(tmp_path):
    private, public, _ = _keypair(tmp_path)
    public_path = tmp_path / "reviewer-public.json"
    original = private.read_bytes()
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        create_keypair(
            private, public_path, key_id="replacement", subject="reviewer-3",
            passphrase=PASSPHRASE,
        )
    assert private.read_bytes() == original


def test_signed_approval_verifies_against_admin_trust_store(tmp_path):
    private, public, _ = _keypair(tmp_path)
    snapshot = _snapshot()
    envelope = sign_decision(
        snapshot, private_key_path=private, key_id=public["key_id"],
        subject=public["subject"], role=public["role"],
        decision="APPROVE", reason=None, passphrase=PASSPHRASE, now=NOW,
    )
    verified = verify_decision_envelope(
        json.dumps(envelope), json.dumps(_trust(public)), snapshot, now=NOW,
    )
    assert verified.decision == "APPROVE"
    assert verified.reviewer_subject == "reviewer-2"
    assert verified.request_id == snapshot["request_id"]


def test_signed_rejection_requires_reason_and_is_verifiable(tmp_path):
    private, public, _ = _keypair(tmp_path)
    snapshot = _snapshot()
    envelope = sign_decision(
        snapshot, private_key_path=private, key_id=public["key_id"],
        subject=public["subject"], role=public["role"],
        decision="REJECT", reason="Insufficient rights evidence",
        passphrase=PASSPHRASE, now=NOW,
    )
    verified = verify_decision_envelope(
        json.dumps(envelope), json.dumps(_trust(public)), snapshot, now=NOW,
    )
    assert verified.decision == "REJECT"


def test_signer_refuses_requester_self_approval(tmp_path):
    private, public, _ = _keypair(tmp_path)
    with pytest.raises(ValueError, match="requester cannot"):
        sign_decision(
            _snapshot(), private_key_path=private, key_id=public["key_id"],
            subject="producer-1", role=public["role"],
            decision="APPROVE", reason=None, passphrase=PASSPHRASE, now=NOW,
        )


def test_signer_refuses_excessive_proof_lifetime(tmp_path):
    private, public, _ = _keypair(tmp_path)
    with pytest.raises(ValueError, match="between 1 and 900"):
        sign_decision(
            _snapshot(), private_key_path=private, key_id=public["key_id"],
            subject=public["subject"], role=public["role"],
            decision="APPROVE", reason=None, passphrase=PASSPHRASE,
            lifetime_seconds=901, now=NOW,
        )


def test_signer_refuses_modified_snapshot_shape(tmp_path):
    private, public, _ = _keypair(tmp_path)
    snapshot = _snapshot()
    snapshot["untrusted_extra"] = "field"
    with pytest.raises(ValueError, match="exactly"):
        sign_decision(
            snapshot, private_key_path=private, key_id=public["key_id"],
            subject=public["subject"], role=public["role"],
            decision="APPROVE", reason=None, passphrase=PASSPHRASE, now=NOW,
        )


def test_signer_rejects_wrong_private_key_passphrase(tmp_path):
    private, public, _ = _keypair(tmp_path)
    with pytest.raises(ValueError, match="wrong passphrase"):
        sign_decision(
            _snapshot(), private_key_path=private, key_id=public["key_id"],
            subject=public["subject"], role=public["role"],
            decision="APPROVE", reason=None, passphrase="wrong-passphrase",
            now=NOW,
        )


def test_signed_proof_cannot_be_replayed_after_snapshot_changes(tmp_path):
    private, public, _ = _keypair(tmp_path)
    snapshot = _snapshot()
    envelope = sign_decision(
        snapshot, private_key_path=private, key_id=public["key_id"],
        subject=public["subject"], role=public["role"],
        decision="APPROVE", reason=None, passphrase=PASSPHRASE, now=NOW,
    )
    changed = dict(snapshot, max_cost="0.26")
    with pytest.raises(ReviewerProofError, match="digest mismatch"):
        verify_decision_envelope(
            json.dumps(envelope), json.dumps(_trust(public)), changed, now=NOW,
        )


def test_trust_store_validator_returns_metadata_without_public_key_material(tmp_path):
    _, public, _ = _keypair(tmp_path)
    report = validate_trust_store(json.dumps(_trust(public)))
    assert report["valid"] is True
    assert report["key_count"] == 1
    assert report["non_revoked_key_count"] == 1
    assert report["keys"][0]["key_id"] == public["key_id"]
    assert "public_key" not in report["keys"][0]


def test_trust_store_validator_rejects_duplicate_key_ids(tmp_path):
    _, public, _ = _keypair(tmp_path)
    trust = _trust(public)
    trust["keys"].append(dict(trust["keys"][0]))
    with pytest.raises(ReviewerProofError, match="key_id values must be unique"):
        validate_trust_store(json.dumps(trust))


def test_trust_store_validator_rejects_duplicate_public_keys_under_different_ids(tmp_path):
    _, public, _ = _keypair(tmp_path)
    trust = _trust(public)
    duplicate = dict(trust["keys"][0], key_id="reviewer-key-duplicate")
    trust["keys"].append(duplicate)
    with pytest.raises(ReviewerProofError, match="duplicate public keys"):
        validate_trust_store(json.dumps(trust))


def test_trust_store_validator_rejects_unbounded_scope(tmp_path):
    _, public, _ = _keypair(tmp_path)
    trust = _trust(public)
    trust["keys"][0]["scopes"][0]["max_calls"] = 1001
    with pytest.raises(ReviewerProofError, match="max_calls"):
        validate_trust_store(json.dumps(trust))


def test_trust_store_validator_rejects_duplicate_scopes(tmp_path):
    _, public, _ = _keypair(tmp_path)
    trust = _trust(public)
    trust["keys"][0]["scopes"].append(dict(trust["keys"][0]["scopes"][0]))
    with pytest.raises(ReviewerProofError, match="duplicate scopes"):
        validate_trust_store(json.dumps(trust))

def test_trust_store_validator_rejects_non_iso_currency_code(tmp_path):
    _, public, _ = _keypair(tmp_path)
    trust = _trust(public)
    trust["keys"][0]["scopes"][0]["currency"] = "US$"
    with pytest.raises(ReviewerProofError, match="currency"):
        validate_trust_store(json.dumps(trust))

