"""Offline Ed25519 reviewer key and decision-envelope tooling.

This utility never enrolls a key, edits the trust store, applies a decision, or
contacts a provider. Private keys are encrypted at rest with a user passphrase.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import json
import os
import secrets
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

import rfc8785
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from .reviewer_proof import DOMAIN, PAYLOAD_SCHEMA, ReviewerProofError, validate_trust_store, verify_decision_envelope


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _write_exclusive(path: Path, data: bytes, *, force: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not force:
        raise FileExistsError(f"refusing to overwrite existing file: {path}")
    temp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        fd = os.open(temp, flags, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists() and not force:
            raise FileExistsError(f"refusing to overwrite existing file: {path}")
        os.replace(temp, path)
        if os.name != "nt":
            os.chmod(path, 0o600 if path.suffix.lower() in {".pem", ".key"} else 0o644)
    finally:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass


def create_keypair(
    private_path: Path,
    public_path: Path,
    *,
    key_id: str,
    subject: str,
    role: str = "multimodal-reviewer",
    passphrase: str,
) -> dict[str, str]:
    """Create an encrypted PKCS8 private key and a public-key metadata file.

    The public metadata is not a trust-store enrollment. An administrator must
    independently review and add scopes/lifecycle metadata to the trust store.
    """
    if not key_id.strip() or not subject.strip() or not role.strip():
        raise ValueError("key_id, subject and role must be non-empty")
    if len(passphrase) < 12:
        raise ValueError("passphrase must contain at least 12 characters")
    if private_path.resolve() == public_path.resolve():
        raise ValueError("private and public outputs must be different files")
    if private_path.exists() or public_path.exists():
        raise FileExistsError("refusing to overwrite existing key material")

    private_key = Ed25519PrivateKey.generate()
    encrypted_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(passphrase.encode("utf-8")),
    )
    public_raw = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    public_record = {
        "key_id": key_id,
        "subject": subject,
        "role": role,
        "public_key": _b64(public_raw),
        "note": "PUBLIC KEY ONLY; not enrolled. Administrator must add reviewed scopes and lifecycle metadata.",
    }
    # Write private material first; never print it or return it.
    _write_exclusive(private_path, encrypted_pem)
    try:
        _write_exclusive(
            public_path,
            (json.dumps(public_record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        )
    except Exception:
        # Avoid leaving a private key without its matching public metadata.
        private_path.unlink(missing_ok=True)
        raise
    return {"key_id": key_id, "subject": subject, "role": role,
            "private_key_file": str(private_path), "public_metadata_file": str(public_path),
            "public_key_sha256": hashlib.sha256(public_raw).hexdigest()}


def sign_decision(
    request_snapshot: Mapping[str, Any],
    *,
    private_key_path: Path,
    key_id: str,
    subject: str,
    role: str,
    decision: str,
    reason: str | None,
    passphrase: str,
    lifetime_seconds: int = 300,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Create a detached decision envelope bound to an immutable request snapshot."""
    if decision not in {"APPROVE", "REJECT"}:
        raise ValueError("decision must be APPROVE or REJECT")
    if decision == "REJECT" and (not isinstance(reason, str) or not reason.strip()):
        raise ValueError("REJECT requires a non-empty reason")
    if reason is not None and (not isinstance(reason, str) or len(reason) > 2000):
        raise ValueError("reason must be null or a string up to 2000 characters")
    if not key_id.strip() or not subject.strip() or not role.strip():
        raise ValueError("key_id, subject and role must be non-empty")
    if subject == request_snapshot.get("requested_by"):
        raise ValueError("requester cannot sign their own decision")
    if not 1 <= lifetime_seconds <= 900:
        raise ValueError("proof lifetime must be between 1 and 900 seconds")
    required = {
        "request_id", "provider_id", "model_id", "capability", "operation",
        "max_cost", "currency", "max_calls", "requested_by", "requested_at",
        "expires_at", "editorial_profile_id",
    }
    if set(request_snapshot) != required:
        raise ValueError("request snapshot must contain exactly the persisted immutable request fields")
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("signing clock must be timezone-aware")
    instant = instant.astimezone(timezone.utc)
    issued = instant.isoformat(timespec="seconds").replace("+00:00", "Z")
    expires = (instant + timedelta(seconds=lifetime_seconds)).isoformat(timespec="seconds").replace("+00:00", "Z")
    try:
        encrypted = private_key_path.read_bytes()
        private_key = serialization.load_pem_private_key(encrypted, password=passphrase.encode("utf-8"))
    except (OSError, ValueError, TypeError) as exc:
        raise ValueError("cannot load encrypted Ed25519 private key (wrong passphrase or invalid file)") from exc
    if not isinstance(private_key, Ed25519PrivateKey):
        raise ValueError("private key must be Ed25519")
    payload = {
        "schema": PAYLOAD_SCHEMA,
        "decision_id": str(uuid.uuid4()),
        "request_id": request_snapshot["request_id"],
        "request_sha256": hashlib.sha256(rfc8785.dumps(dict(request_snapshot))).hexdigest(),
        "decision": decision,
        "reviewer_subject": subject,
        "key_id": key_id,
        "reviewer_role": role,
        "issued_at": issued,
        "expires_at": expires,
        "nonce": _b64(secrets.token_bytes(32)),
        "reason": reason,
    }
    signature = private_key.sign(DOMAIN + rfc8785.dumps(payload))
    return {"payload": payload, "signature": _b64(signature)}


def _passphrase(confirm: bool = False) -> str:
    value = getpass.getpass("Private-key passphrase: ")
    if confirm:
        second = getpass.getpass("Repeat passphrase: ")
        if value != second:
            raise ValueError("passphrases do not match")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vbp-reviewer", description="Offline Ed25519 reviewer tooling")
    commands = parser.add_subparsers(dest="command", required=True)

    keygen = commands.add_parser("keygen", help="creates an encrypted private key and public metadata; does not enroll it")
    keygen.add_argument("--private-key", type=Path, required=True)
    keygen.add_argument("--public-metadata", type=Path, required=True)
    keygen.add_argument("--key-id", required=True)
    keygen.add_argument("--subject", required=True)
    keygen.add_argument("--role", default="multimodal-reviewer")

    sign = commands.add_parser("sign", help="signs an offline request snapshot; does not apply the decision")
    sign.add_argument("--request-snapshot", type=Path, required=True)
    sign.add_argument("--private-key", type=Path, required=True)
    sign.add_argument("--key-id", required=True)
    sign.add_argument("--subject", required=True)
    sign.add_argument("--role", default="multimodal-reviewer")
    sign.add_argument("--decision", choices=("APPROVE", "REJECT"), required=True)
    sign.add_argument("--reason")
    sign.add_argument("--lifetime-seconds", type=int, default=300)
    sign.add_argument("--output", type=Path, required=True)
    sign.add_argument("--force", action="store_true")

    trust_check = commands.add_parser("trust-check", help="validates the full admin trust store without changing it")
    trust_check.add_argument("--trust-store", type=Path, required=True)

    verify = commands.add_parser("verify", help="offline proof verification against an admin trust store")
    verify.add_argument("--request-snapshot", type=Path, required=True)
    verify.add_argument("--trust-store", type=Path, required=True)
    verify.add_argument("--envelope", type=Path, required=True)

    args = parser.parse_args(argv)
    try:
        if args.command == "keygen":
            result = create_keypair(
                args.private_key, args.public_metadata, key_id=args.key_id,
                subject=args.subject, role=args.role, passphrase=_passphrase(confirm=True),
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            print("NOT ENROLLED: public metadata requires separate administrator review.")
            return 0
        if args.command == "trust-check":
            result = validate_trust_store(args.trust_store.read_bytes())
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.command == "sign":
            snapshot = json.loads(args.request_snapshot.read_text(encoding="utf-8"))
            envelope = sign_decision(
                snapshot, private_key_path=args.private_key, key_id=args.key_id,
                subject=args.subject, role=args.role, decision=args.decision,
                reason=args.reason, passphrase=_passphrase(),
                lifetime_seconds=args.lifetime_seconds,
            )
            _write_exclusive(
                args.output, (json.dumps(envelope, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
                force=args.force,
            )
            print(json.dumps({"status": "SIGNED_OFFLINE_NOT_APPLIED", "output": str(args.output),
                              "decision_id": envelope["payload"]["decision_id"]}, indent=2))
            return 0
        snapshot = json.loads(args.request_snapshot.read_text(encoding="utf-8"))
        result = verify_decision_envelope(
            args.envelope.read_bytes(), args.trust_store.read_bytes(), snapshot,
        )
        print(json.dumps({"status": "VALID_PROOF_NOT_APPLIED", "decision_id": result.decision_id,
                          "request_id": result.request_id, "decision": result.decision,
                          "reviewer_subject": result.reviewer_subject, "key_id": result.key_id}, indent=2))
        return 0
    except (OSError, ValueError, json.JSONDecodeError, ReviewerProofError) as exc:
        print(f"reviewer tool: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
