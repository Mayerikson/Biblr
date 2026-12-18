"""Offline Ed25519 verification for multimodal reviewer decisions.

This module verifies signed evidence only. It does not mutate the ledger, issue grants,
enroll keys, or enable a provider.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

import rfc8785
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


DOMAIN = b"BIBLR-MULTIMODAL-DECISION-V1\0"
PAYLOAD_SCHEMA = "biblr.multimodal.grant-decision.v1"
TRUST_SCHEMA = "biblr.multimodal.trust-store.v1"
PAYLOAD_FIELDS = {
    "schema", "decision_id", "request_id", "request_sha256", "decision",
    "reviewer_subject", "key_id", "reviewer_role", "issued_at", "expires_at",
    "nonce", "reason",
}
TRUST_FIELDS = {
    "key_id", "subject", "role", "public_key", "scopes",
    "not_before", "expires_at", "revoked",
}
SCOPE_FIELDS = {
    "provider_id", "model_id", "capability", "operation", "currency",
    "max_cost", "max_calls",
}
MAX_PROOF_LIFETIME = timedelta(minutes=15)
CLOCK_SKEW = timedelta(minutes=5)


class ReviewerProofError(ValueError):
    """A reviewer decision envelope or trust record is invalid."""


@dataclass(frozen=True)
class VerifiedDecision:
    decision_id: str
    request_id: str
    decision: str
    reviewer_subject: str
    reviewer_role: str
    key_id: str
    request_sha256: str
    signature_sha256: str
    issued_at: datetime
    expires_at: datetime


def _pairs_no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ReviewerProofError("duplicate JSON object key")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ReviewerProofError(f"non-finite JSON number is forbidden: {value}")


def _load_json(value: str | bytes, *, label: str) -> Any:
    try:
        if isinstance(value, bytes):
            value = value.decode("utf-8", errors="strict")
        return json.loads(
            value,
            object_pairs_hook=_pairs_no_duplicates,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ReviewerProofError(f"{label} must be valid UTF-8 JSON") from exc


def _b64url(value: Any, *, expected_bytes: int, label: str) -> bytes:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ReviewerProofError(f"{label} must be unpadded base64url")
    try:
        decoded = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except (ValueError, base64.binascii.Error) as exc:
        raise ReviewerProofError(f"{label} is invalid base64url") from exc
    if len(decoded) != expected_bytes:
        raise ReviewerProofError(f"{label} must decode to {expected_bytes} bytes")
    canonical = base64.urlsafe_b64encode(decoded).decode("ascii").rstrip("=")
    if canonical != value:
        raise ReviewerProofError(f"{label} must use canonical unpadded base64url")
    return decoded


def _timestamp(value: Any, *, label: str) -> datetime:
    if not isinstance(value, str):
        raise ReviewerProofError(f"{label} must be an RFC 3339 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ReviewerProofError(f"{label} must be an RFC 3339 string") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ReviewerProofError(f"{label} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _canonical(value: Any) -> bytes:
    try:
        return rfc8785.dumps(value)
    except (TypeError, ValueError) as exc:
        raise ReviewerProofError("payload cannot be canonicalized as RFC 8785 JSON") from exc


def _scope_allows(scope: Any, request: Mapping[str, Any]) -> bool:
    if not isinstance(scope, dict) or set(scope) != SCOPE_FIELDS:
        return False
    exact_fields = ("provider_id", "model_id", "capability", "operation", "currency")
    if any(scope[field] != request.get(field) for field in exact_fields):
        return False
    try:
        ceiling = Decimal(str(scope["max_cost"]))
        requested = Decimal(str(request["max_cost"]))
        max_calls = scope["max_calls"]
        requested_calls = request["max_calls"]
    except (KeyError, InvalidOperation, TypeError, ValueError):
        return False
    return (
        ceiling.is_finite()
        and requested.is_finite()
        and ceiling >= requested > 0
        and isinstance(max_calls, int)
        and not isinstance(max_calls, bool)
        and isinstance(requested_calls, int)
        and not isinstance(requested_calls, bool)
        and max_calls >= requested_calls >= 1
    )



def validate_trust_store(trust_store_json: str | bytes) -> dict[str, Any]:
    """Validate the complete administrator trust store without exposing key bytes."""
    validate_trust_store(trust_store_json)
    trust = _load_json(trust_store_json, label="trust store")
    if not isinstance(trust, dict) or set(trust) != {"schema", "keys"} or trust["schema"] != TRUST_SCHEMA:
        raise ReviewerProofError("unsupported trust-store schema")
    keys = trust["keys"]
    if not isinstance(keys, list) or len(keys) > 1000:
        raise ReviewerProofError("trust-store keys must be an array of at most 1000 records")
    seen_ids: set[str] = set()
    seen_public: set[str] = set()
    active = 0
    summaries = []
    for index, record in enumerate(keys):
        if not isinstance(record, dict) or set(record) != TRUST_FIELDS:
            raise ReviewerProofError(f"trust record {index} fields are invalid")
        for field in ("key_id", "subject", "role"):
            if not isinstance(record[field], str) or not record[field].strip():
                raise ReviewerProofError(f"trust record {index} {field} must be non-empty")
        if record["key_id"] in seen_ids:
            raise ReviewerProofError("trust-store key_id values must be unique")
        seen_ids.add(record["key_id"])
        if not isinstance(record["revoked"], bool):
            raise ReviewerProofError(f"trust record {index} revoked must be boolean")
        public_key = _b64url(record["public_key"], expected_bytes=32, label=f"trust record {index} public_key")
        public_digest = hashlib.sha256(public_key).hexdigest()
        if public_digest in seen_public:
            raise ReviewerProofError("trust store must not contain duplicate public keys")
        seen_public.add(public_digest)
        start = _timestamp(record["not_before"], label=f"trust record {index} not_before")
        end = _timestamp(record["expires_at"], label=f"trust record {index} expires_at")
        if start >= end:
            raise ReviewerProofError(f"trust record {index} validity interval is empty or reversed")
        scopes = record["scopes"]
        if not isinstance(scopes, list) or not 1 <= len(scopes) <= 100:
            raise ReviewerProofError(f"trust record {index} must contain 1–100 scopes")
        seen_scopes: set[bytes] = set()
        for scope_index, scope in enumerate(scopes):
            if not isinstance(scope, dict) or set(scope) != SCOPE_FIELDS:
                raise ReviewerProofError(f"trust record {index} scope {scope_index} fields are invalid")
            for field in ("provider_id", "model_id", "capability", "operation", "currency"):
                if not isinstance(scope[field], str) or not scope[field].strip():
                    raise ReviewerProofError(f"trust record {index} scope {scope_index} {field} must be non-empty")
            if scope["currency"] != scope["currency"].upper() or len(scope["currency"]) != 3:
                raise ReviewerProofError(f"trust record {index} scope {scope_index} currency must be a three-letter uppercase code")
            try:
                ceiling = Decimal(str(scope["max_cost"]))
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise ReviewerProofError(f"trust record {index} scope {scope_index} max_cost is invalid") from exc
            if not ceiling.is_finite() or ceiling <= 0:
                raise ReviewerProofError(f"trust record {index} scope {scope_index} max_cost must be finite and positive")
            calls = scope["max_calls"]
            if isinstance(calls, bool) or not isinstance(calls, int) or not 1 <= calls <= 1000:
                raise ReviewerProofError(f"trust record {index} scope {scope_index} max_calls must be between 1 and 1000")
            scope_digest = _canonical(scope)
            if scope_digest in seen_scopes:
                raise ReviewerProofError(f"trust record {index} contains duplicate scopes")
            seen_scopes.add(scope_digest)
        if not record["revoked"]:
            active += 1
        summaries.append({
            "key_id": record["key_id"], "subject": record["subject"],
            "role": record["role"], "public_key_sha256": public_digest,
            "scope_count": len(scopes), "revoked": record["revoked"],
            "not_before": start.isoformat(), "expires_at": end.isoformat(),
        })
    return {"valid": True, "key_count": len(keys), "non_revoked_key_count": active, "keys": summaries}


def verify_decision_envelope(
    envelope_json: str | bytes,
    trust_store_json: str | bytes,
    request_snapshot: Mapping[str, Any],
    *,
    now: datetime | None = None,
) -> VerifiedDecision:
    """Verify an Ed25519 decision proof against an external trust store and DB snapshot.

    The caller must still perform the ledger state transition and replay checks in a
    single SQLite transaction. This function is intentionally side-effect free.
    """
    envelope = _load_json(envelope_json, label="envelope")
    trust = _load_json(trust_store_json, label="trust store")
    if not isinstance(envelope, dict) or set(envelope) != {"payload", "signature"}:
        raise ReviewerProofError("envelope must contain exactly payload and signature")
    payload = envelope["payload"]
    if not isinstance(payload, dict) or set(payload) != PAYLOAD_FIELDS:
        raise ReviewerProofError("payload fields do not match the signed decision schema")
    if payload["schema"] != PAYLOAD_SCHEMA:
        raise ReviewerProofError("unsupported decision schema")
    if payload["decision"] not in {"APPROVE", "REJECT"}:
        raise ReviewerProofError("decision must be APPROVE or REJECT")
    if payload["decision"] == "REJECT" and (
        not isinstance(payload["reason"], str) or not payload["reason"].strip()
    ):
        raise ReviewerProofError("rejection requires a non-empty signed reason")
    if payload["reason"] is not None and (
        not isinstance(payload["reason"], str) or len(payload["reason"]) > 2000
    ):
        raise ReviewerProofError("reason must be null or a string up to 2000 characters")
    try:
        uuid.UUID(payload["decision_id"])
    except (ValueError, TypeError, AttributeError) as exc:
        raise ReviewerProofError("decision_id must be a UUID") from exc
    if not isinstance(payload["request_id"], str) or not payload["request_id"]:
        raise ReviewerProofError("request_id is required")
    if payload["request_id"] != request_snapshot.get("request_id"):
        raise ReviewerProofError("request_id does not match the persisted request")
    if not isinstance(payload["request_sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", payload["request_sha256"]):
        raise ReviewerProofError("request_sha256 must be a lowercase SHA-256 digest")
    request_digest = hashlib.sha256(_canonical(dict(request_snapshot))).hexdigest()
    if not hmac.compare_digest(payload["request_sha256"], request_digest):
        raise ReviewerProofError("request snapshot digest mismatch")
    if not isinstance(payload["reviewer_subject"], str) or not payload["reviewer_subject"]:
        raise ReviewerProofError("reviewer_subject is required")
    if payload["reviewer_subject"] == request_snapshot.get("requested_by"):
        raise ReviewerProofError("requester cannot approve or reject their own request")
    if not isinstance(payload["key_id"], str) or not payload["key_id"]:
        raise ReviewerProofError("key_id is required")
    if not isinstance(payload["reviewer_role"], str) or not payload["reviewer_role"]:
        raise ReviewerProofError("reviewer_role is required")

    issued = _timestamp(payload["issued_at"], label="issued_at")
    expires = _timestamp(payload["expires_at"], label="expires_at")
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ReviewerProofError("verification clock must be timezone-aware")
    instant = instant.astimezone(timezone.utc)
    if issued > instant + CLOCK_SKEW or issued < instant - MAX_PROOF_LIFETIME - CLOCK_SKEW:
        raise ReviewerProofError("decision proof issue time is outside the allowed window")
    if expires <= instant or expires <= issued or expires - issued > MAX_PROOF_LIFETIME:
        raise ReviewerProofError("decision proof is expired or has an excessive lifetime")
    nonce = _b64url(payload["nonce"], expected_bytes=32, label="nonce")

    if not isinstance(trust, dict) or set(trust) != {"schema", "keys"} or trust["schema"] != TRUST_SCHEMA:
        raise ReviewerProofError("unsupported trust-store schema")
    keys = trust["keys"]
    if not isinstance(keys, list):
        raise ReviewerProofError("trust-store keys must be an array")
    matches = [item for item in keys if isinstance(item, dict) and item.get("key_id") == payload["key_id"]]
    if len(matches) != 1:
        raise ReviewerProofError("reviewer key is unknown or duplicated")
    record = matches[0]
    if set(record) != TRUST_FIELDS:
        raise ReviewerProofError("trust record fields are invalid")
    if record["revoked"] is not False:
        raise ReviewerProofError("reviewer key is revoked or has invalid revocation state")
    if record["subject"] != payload["reviewer_subject"] or record["role"] != payload["reviewer_role"]:
        raise ReviewerProofError("signed reviewer identity does not match trusted key metadata")
    key_start = _timestamp(record["not_before"], label="key not_before")
    key_end = _timestamp(record["expires_at"], label="key expires_at")
    if not key_start <= instant < key_end:
        raise ReviewerProofError("reviewer key is not currently active")
    scopes = record["scopes"]
    if not isinstance(scopes, list) or not any(_scope_allows(item, request_snapshot) for item in scopes):
        raise ReviewerProofError("reviewer key has no matching authority scope")

    public_bytes = _b64url(record["public_key"], expected_bytes=32, label="public_key")
    signature = _b64url(envelope["signature"], expected_bytes=64, label="signature")
    try:
        Ed25519PublicKey.from_public_bytes(public_bytes).verify(
            signature, DOMAIN + _canonical(payload)
        )
    except (InvalidSignature, ValueError) as exc:
        raise ReviewerProofError("reviewer signature verification failed") from exc

    return VerifiedDecision(
        decision_id=payload["decision_id"],
        request_id=payload["request_id"],
        decision=payload["decision"],
        reviewer_subject=payload["reviewer_subject"],
        reviewer_role=payload["reviewer_role"],
        key_id=payload["key_id"],
        request_sha256=request_digest,
        signature_sha256=hashlib.sha256(signature).hexdigest(),
        issued_at=issued,
        expires_at=expires,
    )


__all__ = ["ReviewerProofError", "VerifiedDecision", "validate_trust_store", "verify_decision_envelope"]
