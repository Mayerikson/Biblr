"""Persistent authorization and spend-reservation ledger for multimodal actions.

The ledger is deliberately separate from provider adapters. It records grants and
reservations before dispatch; it never initiates a provider request.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import hashlib
import json
import sqlite3
import uuid

import rfc8785

from .reviewer_proof import ReviewerProofError, verify_decision_envelope

from .contracts import (
    AuthorizationGrant, CapabilityRequest, ContractError, PriceQuote,
    ReservationStatus, decimal_amount,
)


class AuthorizationError(PermissionError):
    """A grant does not cover an operation or its approved budget is exhausted."""


class ReservationConflict(RuntimeError):
    """An idempotency key was reused with a different operation."""


class AuthorizationLedger:
    def __init__(self, path: str | Path, *, trust_store_path: str | Path | None = None):
        self.path = Path(path)
        self.trust_store_path = Path(trust_store_path) if trust_store_path is not None else None
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        conn = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 15000")
        return conn

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS multimodal_grants (
                    grant_id TEXT PRIMARY KEY,
                    provider_id TEXT NOT NULL,
                    model_id TEXT NOT NULL,
                    capability TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    max_cost TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    approved_by TEXT NOT NULL,
                    approved_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    max_calls INTEGER NOT NULL CHECK(max_calls >= 1),
                    editorial_profile_id TEXT,
                    revoked_at TEXT
                );
                CREATE TABLE IF NOT EXISTS multimodal_reservations (
                    reservation_id TEXT PRIMARY KEY,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    grant_id TEXT REFERENCES multimodal_grants(grant_id),
                    provider_id TEXT NOT NULL,
                    model_id TEXT NOT NULL,
                    capability TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    editorial_profile_id TEXT NOT NULL,
                    estimated_cost TEXT NOT NULL,
                    actual_cost TEXT,
                    currency TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN
                        ('RESERVED','STARTED','UNKNOWN','SETTLED','SETTLED_ESTIMATED','RELEASED','OVERRUN')),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_multimodal_reservations_grant
                    ON multimodal_reservations(grant_id, status);
                CREATE TABLE IF NOT EXISTS multimodal_grant_requests (
                    request_id TEXT PRIMARY KEY,
                    provider_id TEXT NOT NULL,
                    model_id TEXT NOT NULL,
                    capability TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    max_cost TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    requested_by TEXT NOT NULL,
                    requested_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    max_calls INTEGER NOT NULL CHECK(max_calls >= 1),
                    editorial_profile_id TEXT,
                    status TEXT NOT NULL CHECK(status IN ('PENDING','APPROVED','REJECTED','EXPIRED')),
                    decided_by TEXT,
                    decided_at TEXT,
                    grant_id TEXT UNIQUE REFERENCES multimodal_grants(grant_id),
                    decision_reason TEXT
                );
                CREATE TABLE IF NOT EXISTS multimodal_reviewer_decisions (
                    decision_id TEXT PRIMARY KEY,
                    request_id TEXT NOT NULL UNIQUE REFERENCES multimodal_grant_requests(request_id),
                    nonce_sha256 TEXT NOT NULL UNIQUE,
                    payload_sha256 TEXT NOT NULL,
                    signature_sha256 TEXT NOT NULL,
                    request_sha256 TEXT NOT NULL,
                    reviewer_subject TEXT NOT NULL,
                    reviewer_role TEXT NOT NULL,
                    key_id TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('APPROVE','REJECT')),
                    reason TEXT,
                    grant_id TEXT UNIQUE REFERENCES multimodal_grants(grant_id),
                    verified_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_multimodal_decisions_reviewer
                    ON multimodal_reviewer_decisions(reviewer_subject, verified_at);
                CREATE TRIGGER IF NOT EXISTS trg_multimodal_reviewer_decisions_no_update
                BEFORE UPDATE ON multimodal_reviewer_decisions
                BEGIN
                    SELECT RAISE(ABORT, 'reviewer decision audit is append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS trg_multimodal_reviewer_decisions_no_delete
                BEFORE DELETE ON multimodal_reviewer_decisions
                BEGIN
                    SELECT RAISE(ABORT, 'reviewer decision audit is append-only');
                END;
            """)

            request_columns = {
                row["name"] for row in conn.execute(
                    "PRAGMA table_info(multimodal_grant_requests)"
                ).fetchall()
            }
            if "decision_reason" not in request_columns:
                conn.execute(
                    "ALTER TABLE multimodal_grant_requests ADD COLUMN decision_reason TEXT"
                )


    @staticmethod
    def _now(now: datetime | None = None) -> datetime:
        instant = now or datetime.now(timezone.utc)
        if instant.tzinfo is None or instant.utcoffset() is None:
            raise ContractError("ledger timestamps must be timezone-aware")
        return instant.astimezone(timezone.utc)


    def request_grant(
        self, *, provider_id: str, model_id: str, capability: str, operation: str,
        max_cost: Decimal, currency: str, requested_by: str, expires_at: datetime,
        max_calls: int = 1, editorial_profile_id: str | None = None,
        now: datetime | None = None,
    ) -> str:
        """Create a pending grant request. This does not authorize any dispatch."""
        from .contracts import _currency

        instant = self._now(now)
        expiry = self._now(expires_at)
        for name, value in (
            ("provider_id", provider_id), ("model_id", model_id),
            ("capability", capability), ("operation", operation),
            ("requested_by", requested_by),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ContractError(f"{name} is required")
        # A zero ceiling authorizes no spend, not an unbounded or unpriced call.
        # Reservation still requires a current quote and the exact signed scope.
        amount = decimal_amount(max_cost, field_name="max_cost")
        normalized_currency = _currency(currency, field_name="currency")
        if expiry <= instant:
            raise ContractError("requested grant expiry must be in the future")
        if isinstance(max_calls, bool) or not isinstance(max_calls, int) or not 1 <= max_calls <= 1000:
            raise ContractError("max_calls must be an integer between 1 and 1000")
        if editorial_profile_id is not None and not editorial_profile_id.strip():
            raise ContractError("editorial_profile_id must be non-empty when provided")
        request_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO multimodal_grant_requests
                (request_id, provider_id, model_id, capability, operation, max_cost,
                 currency, requested_by, requested_at, expires_at, max_calls,
                 editorial_profile_id, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING')""",
                (request_id, provider_id.strip(), model_id.strip(), capability.strip(),
                 operation.strip(), str(amount), normalized_currency, requested_by.strip(),
                 instant.isoformat(), expiry.isoformat(), max_calls, editorial_profile_id),
            )
        return request_id

    def list_grant_requests(self, *, limit: int = 100, status: str | None = None) -> list[dict]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        if status is not None and status not in {"PENDING", "APPROVED", "REJECTED", "EXPIRED"}:
            raise ValueError("invalid grant request status")
        query = "SELECT * FROM multimodal_grant_requests"
        values = []
        if status is not None:
            query += " WHERE status = ?"
            values.append(status)
        query += " ORDER BY requested_at DESC, request_id LIMIT ?"
        values.append(limit)
        with self._connect() as conn:
            return [dict(row) for row in conn.execute(query, values).fetchall()]



    def grant_request_snapshot(self, request_id: str) -> dict:
        """Return only immutable fields covered by a signed reviewer decision."""
        fields = ("request_id", "provider_id", "model_id", "capability", "operation",
                  "max_cost", "currency", "max_calls", "requested_by", "requested_at",
                  "expires_at", "editorial_profile_id")
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM multimodal_grant_requests WHERE request_id = ?",
                               (request_id,)).fetchone()
        if row is None:
            raise KeyError(request_id)
        return {field: row[field] for field in fields}

    def apply_signed_decision(self, request_id: str, *, envelope_json: str | bytes,
                              now: datetime | None = None) -> dict:
        """Verify against the externally provisioned trust store and atomically decide.

        The trust store is configured by the host process, not supplied with the
        decision envelope. This prevents a caller from self-enrolling a signing key.
        """
        instant = self._now(now)
        if self.trust_store_path is None:
            raise AuthorizationError("reviewer trust store is not configured by the host")
        try:
            trust_store_json = self.trust_store_path.read_bytes()
        except OSError as exc:
            raise AuthorizationError("configured reviewer trust store is unavailable") from exc
        try:
            envelope = json.loads(envelope_json.decode("utf-8") if isinstance(envelope_json, bytes) else envelope_json)
            payload = envelope["payload"]
            if payload["request_id"] != request_id:
                raise AuthorizationError("signed decision targets a different request")
            with self._connect() as conn:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute("SELECT * FROM multimodal_grant_requests WHERE request_id = ?",
                                   (request_id,)).fetchone()
                if row is None:
                    raise AuthorizationError("grant request not found")
                if row["status"] != "PENDING":
                    raise AuthorizationError(f"grant request is not pending (current status: {row['status']})")
                request_expiry = datetime.fromisoformat(row["expires_at"])
                if request_expiry <= instant:
                    raise AuthorizationError("grant request has expired")
                fields = ("request_id", "provider_id", "model_id", "capability", "operation",
                          "max_cost", "currency", "max_calls", "requested_by", "requested_at",
                          "expires_at", "editorial_profile_id")
                snapshot = {field: row[field] for field in fields}
                verified = verify_decision_envelope(envelope_json, trust_store_json, snapshot, now=instant)
                nonce_sha256 = hashlib.sha256(payload["nonce"].encode("ascii")).hexdigest()
                payload_sha256 = hashlib.sha256(rfc8785.dumps(payload)).hexdigest()
                duplicate = conn.execute(
                    """SELECT decision_id FROM multimodal_reviewer_decisions
                       WHERE decision_id = ? OR nonce_sha256 = ? OR request_id = ?""",
                    (verified.decision_id, nonce_sha256, request_id)).fetchone()
                if duplicate is not None:
                    raise AuthorizationError("signed decision, nonce, or request has already been consumed")

                grant_id = None
                reason = payload["reason"]
                if verified.decision == "APPROVE":
                    grant_id = str(uuid.uuid4())
                    grant = AuthorizationGrant(
                        grant_id=grant_id, provider_id=row["provider_id"], model_id=row["model_id"],
                        capability=row["capability"], operation=row["operation"],
                        max_cost=Decimal(row["max_cost"]), currency=row["currency"],
                        approved_by=verified.reviewer_subject, approved_at=instant,
                        expires_at=request_expiry, max_calls=row["max_calls"],
                        editorial_profile_id=row["editorial_profile_id"])
                    conn.execute(
                        """INSERT INTO multimodal_grants
                           (grant_id, provider_id, model_id, capability, operation, max_cost,
                            currency, approved_by, approved_at, expires_at, max_calls,
                            editorial_profile_id, revoked_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)""",
                        (grant.grant_id, grant.provider_id, grant.model_id, grant.capability,
                         grant.operation, str(grant.max_cost), grant.currency, grant.approved_by,
                         grant.approved_at.isoformat(), grant.expires_at.isoformat(),
                         grant.max_calls, grant.editorial_profile_id))
                    new_status = "APPROVED"
                else:
                    new_status = "REJECTED"

                conn.execute(
                    """INSERT INTO multimodal_reviewer_decisions
                       (decision_id, request_id, nonce_sha256, payload_sha256, signature_sha256,
                        request_sha256, reviewer_subject, reviewer_role, key_id, decision,
                        reason, grant_id, verified_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (verified.decision_id, request_id, nonce_sha256, payload_sha256,
                     verified.signature_sha256, verified.request_sha256, verified.reviewer_subject,
                     verified.reviewer_role, verified.key_id, verified.decision, reason,
                     grant_id, instant.isoformat()))
                updated = conn.execute(
                    """UPDATE multimodal_grant_requests
                       SET status = ?, decided_by = ?, decided_at = ?, grant_id = ?, decision_reason = ?
                       WHERE request_id = ? AND status = 'PENDING'""",
                    (new_status, verified.reviewer_subject, instant.isoformat(), grant_id, reason, request_id))
                if updated.rowcount != 1:
                    raise AuthorizationError("grant request state changed during decision")
                return {"decision_id": verified.decision_id, "request_id": request_id,
                        "decision": verified.decision, "status": new_status,
                        "reviewer_subject": verified.reviewer_subject, "grant_id": grant_id,
                        "verified_at": instant.isoformat()}
        except ReviewerProofError as exc:
            raise AuthorizationError(f"signed reviewer proof rejected: {exc}") from exc
        except sqlite3.IntegrityError as exc:
            raise AuthorizationError("signed decision, nonce, or grant uniqueness constraint was violated") from exc
        except (KeyError, TypeError, ValueError, UnicodeDecodeError) as exc:
            raise AuthorizationError("signed reviewer envelope is malformed") from exc

    def list_reviewer_decisions(self, *, limit: int = 100) -> list[dict]:
        """List immutable decision metadata without exposing signed payloads or secrets."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT decision_id, request_id, nonce_sha256, payload_sha256, signature_sha256,
                          request_sha256, reviewer_subject, reviewer_role, key_id, decision,
                          reason, grant_id, verified_at
                   FROM multimodal_reviewer_decisions ORDER BY verified_at DESC, decision_id LIMIT ?""",
                (limit,)).fetchall()
        return [dict(row) for row in rows]

    def reject_grant_request(
        self, request_id: str, *, rejected_by: str, reason: str,
        now: datetime | None = None,
    ) -> bool:
        """Fail closed until reviewer identity and decision proof are authenticated.

        Rejection does not issue a grant, but it is still a privileged state
        transition and must not record a caller-supplied name as an authenticated
        reviewer. Keep the request pending until signed decision evidence exists.
        """
        if not isinstance(rejected_by, str) or not rejected_by.strip():
            raise ContractError("rejected_by is required")
        if not isinstance(reason, str) or not reason.strip():
            raise ContractError("rejection reason is required")
        raise AuthorizationError(
            "grant-request rejection is disabled: authenticated reviewer proof is not implemented"
        )

    def expire_pending_grant_requests(self, *, now: datetime | None = None) -> int:
        """Mark all expired pending requests; never issues or revokes a grant."""
        instant = self._now(now).isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                """UPDATE multimodal_grant_requests
                SET status='EXPIRED', decided_at=?
                WHERE status='PENDING' AND expires_at <= ?""",
                (instant, instant),
            )
            return cursor.rowcount

    def approve_grant_request(
        self, request_id: str, *, approved_by: str, now: datetime | None = None,
    ) -> AuthorizationGrant:
        """Fail closed until an authenticated reviewer proof is implemented.

        A caller-supplied name is metadata, not identity evidence. Comparing it
        with requested_by does not establish that a second person approved.
        This method intentionally issues no grants until a separately
        authenticated, auditable reviewer-verification mechanism is available.
        """
        if not isinstance(approved_by, str) or not approved_by.strip():
            raise ContractError("approved_by is required")
        raise AuthorizationError(
            "grant issuance is disabled: authenticated reviewer proof is not implemented; "
            "a different --approved-by name is not sufficient"
        )

    def add_grant(self, grant: AuthorizationGrant) -> None:
        """Public grant creation is disabled until authenticated approval exists."""
        raise AuthorizationError(
            "grant issuance is disabled: authenticated approval is required; use the owner-approval workflow "
            "once implemented; direct add_grant is not an authorization path"
        )

    def _persist_grant(self, grant: AuthorizationGrant) -> None:
        """Internal persistence primitive; callers must enforce an authenticated approval gate."""
        if not isinstance(grant, AuthorizationGrant):
            raise ContractError("grant must be an AuthorizationGrant")
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO multimodal_grants
                (grant_id, provider_id, model_id, capability, operation, max_cost, currency,
                 approved_by, approved_at, expires_at, max_calls, editorial_profile_id, revoked_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (grant.grant_id, grant.provider_id, grant.model_id, grant.capability, grant.operation,
                 str(grant.max_cost), grant.currency, grant.approved_by, grant.approved_at.isoformat(),
                 grant.expires_at.isoformat(), grant.max_calls, grant.editorial_profile_id,
                 grant.revoked_at.isoformat() if grant.revoked_at else None),
            )

    def get_signed_grant(self, grant_id: str) -> AuthorizationGrant | None:
        """Resolve only a grant emitted by a verified, persisted reviewer decision."""
        with self._connect() as conn:
            row = conn.execute(
                """SELECT d.grant_id FROM multimodal_reviewer_decisions d
                   JOIN multimodal_grant_requests r ON r.request_id = d.request_id
                   WHERE d.grant_id = ? AND d.decision = 'APPROVE'
                     AND r.status = 'APPROVED' AND r.grant_id = d.grant_id""",
                (grant_id,),
            ).fetchone()
        return self.get_grant(grant_id) if row is not None else None

    def get_grant(self, grant_id: str) -> AuthorizationGrant | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM multimodal_grants WHERE grant_id = ?", (grant_id,)).fetchone()
        if row is None:
            return None
        return AuthorizationGrant(
            grant_id=row["grant_id"], provider_id=row["provider_id"], model_id=row["model_id"],
            capability=row["capability"], operation=row["operation"], max_cost=Decimal(row["max_cost"]),
            currency=row["currency"], approved_by=row["approved_by"],
            approved_at=datetime.fromisoformat(row["approved_at"]),
            expires_at=datetime.fromisoformat(row["expires_at"]), max_calls=row["max_calls"],
            editorial_profile_id=row["editorial_profile_id"],
            revoked_at=datetime.fromisoformat(row["revoked_at"]) if row["revoked_at"] else None,
        )

    def revoke_grant(self, grant_id: str, *, now: datetime | None = None) -> bool:
        instant = self._now(now).isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                "UPDATE multimodal_grants SET revoked_at = ? WHERE grant_id = ? AND revoked_at IS NULL",
                (instant, grant_id),
            )
            return cursor.rowcount == 1


    def list_grants(self, *, limit: int = 100, include_revoked: bool = True) -> list[dict]:
        """Return grant metadata for audit; never exposes provider credentials."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        query = "SELECT * FROM multimodal_grants"
        if not include_revoked:
            query += " WHERE revoked_at IS NULL"
        query += " ORDER BY approved_at DESC, grant_id LIMIT ?"
        with self._connect() as conn:
            rows = conn.execute(query, (limit,)).fetchall()
        return [dict(row) for row in rows]

    def list_reservations(
        self, *, limit: int = 100, grant_id: str | None = None,
        status: str | None = None,
    ) -> list[dict]:
        """Return reservation metadata for audit; bounded and newest-first."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        allowed = {item.value for item in ReservationStatus}
        if status is not None and status not in allowed:
            raise ValueError("invalid reservation status")
        clauses, values = [], []
        if grant_id is not None:
            clauses.append("grant_id = ?")
            values.append(grant_id)
        if status is not None:
            clauses.append("status = ?")
            values.append(status)
        query = "SELECT * FROM multimodal_reservations"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY created_at DESC, reservation_id LIMIT ?"
        values.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, values).fetchall()
        return [dict(row) for row in rows]

    def audit_summary(self) -> dict:
        """Aggregate grant/reservation states without returning prompts or secrets."""
        with self._connect() as conn:
            grant_rows = conn.execute(
                "SELECT COUNT(*) AS total, SUM(CASE WHEN revoked_at IS NOT NULL THEN 1 ELSE 0 END) AS revoked FROM multimodal_grants"
            ).fetchone()
            reservation_rows = conn.execute(
                "SELECT status, COUNT(*) AS total FROM multimodal_reservations GROUP BY status ORDER BY status"
            ).fetchall()
            request_rows = conn.execute(
                "SELECT status, COUNT(*) AS total FROM multimodal_grant_requests GROUP BY status ORDER BY status"
            ).fetchall()
        return {
            "grants_total": int(grant_rows["total"] or 0),
            "grants_revoked": int(grant_rows["revoked"] or 0),
            "grant_requests_by_status": {row["status"]: int(row["total"]) for row in request_rows},
            "reservations_by_status": {row["status"]: int(row["total"]) for row in reservation_rows},
        }

    @staticmethod
    def _scope_matches(grant: AuthorizationGrant, request: CapabilityRequest,
                       provider_id: str, model_id: str, quote: PriceQuote, now: datetime) -> bool:
        return grant.permits(
            provider_id=provider_id, model_id=model_id, capability=request.capability,
            operation=request.operation, cost=quote.estimated_cost, currency=quote.currency,
            editorial_profile_id=request.editorial_profile_id, now=now,
        )

    def reserve(self, *, grant_id: str | None, request: CapabilityRequest, provider_id: str,
                model_id: str, quote: PriceQuote, now: datetime | None = None) -> dict:
        """Reserve budget atomically before dispatch; repeated idempotency keys are safe."""
        instant = self._now(now)
        if not isinstance(quote, PriceQuote) or not quote.is_current(instant):
            raise AuthorizationError("a current, verified price quote is required")
        if quote.currency != request.currency:
            raise AuthorizationError("quote currency does not match the request")
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            grant = None
            if grant_id is None:
                if quote.estimated_cost != Decimal("0") or not request.allow_verified_zero_cost:
                    raise AuthorizationError("a scoped owner grant is required for this operation")
            else:
                grant_row = conn.execute(
                    "SELECT * FROM multimodal_grants WHERE grant_id = ?", (grant_id,)
                ).fetchone()
                if grant_row is None:
                    raise AuthorizationError("authorization grant not found")
                grant = AuthorizationGrant(
                    grant_id=grant_row["grant_id"], provider_id=grant_row["provider_id"],
                    model_id=grant_row["model_id"], capability=grant_row["capability"],
                    operation=grant_row["operation"], max_cost=Decimal(grant_row["max_cost"]),
                    currency=grant_row["currency"], approved_by=grant_row["approved_by"],
                    approved_at=datetime.fromisoformat(grant_row["approved_at"]),
                    expires_at=datetime.fromisoformat(grant_row["expires_at"]),
                    max_calls=grant_row["max_calls"], editorial_profile_id=grant_row["editorial_profile_id"],
                    revoked_at=datetime.fromisoformat(grant_row["revoked_at"]) if grant_row["revoked_at"] else None,
                )
                if not self._scope_matches(grant, request, provider_id, model_id, quote, instant):
                    raise AuthorizationError("grant scope, expiry, currency, or cost ceiling does not permit this action")

            existing = conn.execute(
                "SELECT * FROM multimodal_reservations WHERE idempotency_key = ?",
                (request.idempotency_key,),
            ).fetchone()
            if existing is not None:
                expected = (
                    grant_id, provider_id, model_id, request.capability, request.operation,
                    request.editorial_profile_id, str(quote.estimated_cost), quote.currency,
                )
                actual = (
                    existing["grant_id"], existing["provider_id"], existing["model_id"],
                    existing["capability"], existing["operation"], existing["editorial_profile_id"],
                    existing["estimated_cost"], existing["currency"],
                )
                if actual != expected:
                    raise ReservationConflict("idempotency key already belongs to a different operation")
                return dict(existing)

            if request.operation == "generate_internal_preview":
                if (grant is None or provider_id != "cloudflare"
                        or model_id != "@cf/black-forest-labs/flux-2-klein-4b"
                        or request.editorial_profile_id != "dss001-internal-preview"
                        or request.task_id not in {f"DSS001:cena_{i:03d}" for i in range(1, 5)}
                        or quote.estimated_cost != 0 or grant.max_cost != 0 or grant.max_calls > 4):
                    raise AuthorizationError("invalid internal preview scope")
                signed = conn.execute(
                    """SELECT 1 FROM multimodal_reviewer_decisions d
                       JOIN multimodal_grant_requests r ON r.request_id=d.request_id
                       WHERE d.grant_id=? AND d.decision='APPROVE'
                         AND r.status='APPROVED' AND r.grant_id=d.grant_id""",
                    (grant_id,),
                ).fetchone()
                if not signed:
                    raise AuthorizationError("internal preview requires a persisted signed owner decision")
                daily = conn.execute(
                    """SELECT COUNT(*) FROM multimodal_reservations
                       WHERE provider_id='cloudflare' AND status!='RELEASED' AND created_at>=?""",
                    (instant.replace(hour=0, minute=0, second=0, microsecond=0).isoformat(),),
                ).fetchone()[0]
                total = conn.execute(
                    """SELECT COUNT(*) FROM multimodal_reservations
                       WHERE operation='generate_internal_preview'
                         AND editorial_profile_id='dss001-internal-preview' AND status!='RELEASED'"""
                ).fetchone()[0]
                if daily >= 3 or total >= 4:
                    raise AuthorizationError("DSS001 internal preview daily or total call limit exhausted")

            rows = conn.execute(
                "SELECT estimated_cost, actual_cost, status FROM multimodal_reservations WHERE grant_id IS ?",
                (grant_id,),
            ).fetchall()
            used = Decimal("0")
            calls = 0
            for row in rows:
                if row["status"] == ReservationStatus.RELEASED.value:
                    continue
                calls += 1
                if row["status"] in (ReservationStatus.SETTLED.value, ReservationStatus.OVERRUN.value):
                    used += Decimal(row["actual_cost"] or row["estimated_cost"])
                else:
                    used += Decimal(row["estimated_cost"])
            if grant is not None:
                if calls >= grant.max_calls:
                    raise AuthorizationError("authorization call limit exhausted")
                if used + quote.estimated_cost > grant.max_cost:
                    raise AuthorizationError("authorization spend ceiling exhausted")

            reservation_id = str(uuid.uuid4())
            timestamp = instant.isoformat()
            conn.execute(
                """INSERT INTO multimodal_reservations
                (reservation_id, idempotency_key, grant_id, provider_id, model_id, capability,
                 operation, editorial_profile_id, estimated_cost, actual_cost, currency, status,
                 created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?)""",
                (reservation_id, request.idempotency_key, grant_id, provider_id, model_id,
                 request.capability, request.operation, request.editorial_profile_id,
                 str(quote.estimated_cost), quote.currency, ReservationStatus.RESERVED.value,
                 timestamp, timestamp),
            )
            row = conn.execute(
                "SELECT * FROM multimodal_reservations WHERE reservation_id = ?", (reservation_id,)
            ).fetchone()
            return dict(row)

    def _transition(self, reservation_id: str, allowed: set[str], target: str, *,
                    actual_cost: Decimal | None = None, now: datetime | None = None) -> dict:
        instant = self._now(now)
        normalized_actual = (
            decimal_amount(actual_cost, field_name="actual_cost") if actual_cost is not None else None
        )
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT * FROM multimodal_reservations WHERE reservation_id = ?",
                (reservation_id,),
            ).fetchone()
            if row is None:
                raise KeyError(reservation_id)
            if row["status"] in (ReservationStatus.SETTLED.value, ReservationStatus.OVERRUN.value):
                if normalized_actual is not None and Decimal(row["actual_cost"]) == normalized_actual:
                    return dict(row)
                raise ReservationConflict("settlement already recorded or reservation is terminal")
            if row["status"] == target:
                return dict(row)
            if row["status"] not in allowed:
                raise ReservationConflict(f"cannot transition {row['status']} to {target}")
            if normalized_actual is not None:
                grant_row = None
                spent = []
                if row["grant_id"] is not None:
                    grant_row = conn.execute(
                        "SELECT max_cost FROM multimodal_grants WHERE grant_id = ?", (row["grant_id"],)
                    ).fetchone()
                    spent = conn.execute(
                        """SELECT actual_cost, estimated_cost, status FROM multimodal_reservations
                        WHERE grant_id = ? AND reservation_id != ?""",
                        (row["grant_id"], reservation_id),
                    ).fetchall()
                total = normalized_actual
                for item in spent:
                    if item["status"] == ReservationStatus.RELEASED.value:
                        continue
                    if item["status"] in (ReservationStatus.SETTLED.value, ReservationStatus.OVERRUN.value):
                        total += Decimal(item["actual_cost"] or item["estimated_cost"])
                    else:
                        total += Decimal(item["estimated_cost"])
                if (
                    normalized_actual > Decimal(row["estimated_cost"])
                    or (grant_row is not None and total > Decimal(grant_row["max_cost"]))
                    or (grant_row is None and normalized_actual > Decimal("0"))
                ):
                    target = ReservationStatus.OVERRUN.value
                conn.execute(
                    "UPDATE multimodal_reservations SET actual_cost = ?, status = ?, updated_at = ? WHERE reservation_id = ?",
                    (str(normalized_actual), target, instant.isoformat(), reservation_id),
                )
            else:
                conn.execute(
                    "UPDATE multimodal_reservations SET status = ?, updated_at = ? WHERE reservation_id = ?",
                    (target, instant.isoformat(), reservation_id),
                )
            updated = conn.execute(
                "SELECT * FROM multimodal_reservations WHERE reservation_id = ?", (reservation_id,)
            ).fetchone()
            return dict(updated)

    def mark_started(self, reservation_id: str, *, now: datetime | None = None) -> dict:
        """Atomically revalidate revocation and expiry at the external-effect boundary."""
        instant = self._now(now)
        timestamp = instant.isoformat()
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT * FROM multimodal_reservations WHERE reservation_id = ?",
                (reservation_id,),
            ).fetchone()
            if row is None:
                raise KeyError(reservation_id)
            if row["status"] != ReservationStatus.RESERVED.value:
                raise ReservationConflict(
                    f"cannot start reservation in {row['status']} state"
                )
            if row["grant_id"] is not None:
                grant = conn.execute(
                    "SELECT revoked_at, expires_at FROM multimodal_grants WHERE grant_id = ?",
                    (row["grant_id"],),
                ).fetchone()
                if grant is None:
                    raise AuthorizationError("authorization grant not found at dispatch boundary")
                expiry = datetime.fromisoformat(grant["expires_at"])
                if grant["revoked_at"] is not None:
                    raise AuthorizationError("authorization grant was revoked before dispatch")
                if expiry <= instant:
                    raise AuthorizationError("authorization grant expired before dispatch")
            conn.execute(
                """UPDATE multimodal_reservations
                SET status = ?, updated_at = ?
                WHERE reservation_id = ? AND status = ?""",
                (ReservationStatus.STARTED.value, timestamp, reservation_id,
                 ReservationStatus.RESERVED.value),
            )
            updated = conn.execute(
                "SELECT * FROM multimodal_reservations WHERE reservation_id = ?",
                (reservation_id,),
            ).fetchone()
            if updated["status"] != ReservationStatus.STARTED.value:
                raise ReservationConflict("reservation could not enter STARTED state")
            return dict(updated)

    def mark_unknown(self, reservation_id: str, *, now: datetime | None = None) -> dict:
        return self._transition(
            reservation_id, {ReservationStatus.RESERVED.value, ReservationStatus.STARTED.value},
            ReservationStatus.UNKNOWN.value, now=now,
        )

    def settle_estimated(self, reservation_id: str, *, now: datetime | None = None) -> dict:
        """Close a successful operation at its reserved estimate pending reconciliation."""
        return self._transition(
            reservation_id, {ReservationStatus.STARTED.value, ReservationStatus.UNKNOWN.value},
            ReservationStatus.SETTLED_ESTIMATED.value, now=now,
        )

    def settle(self, reservation_id: str, actual_cost: Decimal, *, now: datetime | None = None) -> dict:
        """Record actual provider usage; may reconcile a prior estimated settlement."""
        return self._transition(
            reservation_id, {
                ReservationStatus.STARTED.value,
                ReservationStatus.UNKNOWN.value,
                ReservationStatus.SETTLED_ESTIMATED.value,
            },
            ReservationStatus.SETTLED.value, actual_cost=actual_cost, now=now,
        )

    def reconcile(self, reservation_id: str, actual_cost: Decimal, *, now: datetime | None = None) -> dict:
        return self.settle(reservation_id, actual_cost, now=now)

    def release(self, reservation_id: str, *, now: datetime | None = None) -> dict:
        """Release only a reservation proven not to have been dispatched."""
        return self._transition(reservation_id, {ReservationStatus.RESERVED.value},
                                ReservationStatus.RELEASED.value, now=now)


__all__ = ["AuthorizationLedger", "AuthorizationError", "ReservationConflict"]

