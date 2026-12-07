"""Payload-bound, one-time authorization records for external actions.

This module is a persistence/domain core, not an authentication provider.
Only a trusted adapter may construct HumanPrincipal after authenticating a
human through an approved identity provider. A string typed into the CLI is
not proof of identity.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
import uuid
from typing import Any, Mapping

from .state import State

_SAFE_ID = re.compile(r"^[A-Za-z0-9_.:@/-]{1,160}$")
_TERMINAL = {"CONSUMED", "REVOKED", "EXPIRED"}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        raise ValueError("timestamp precisa conter fuso")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def canonical_payload(payload: Mapping[str, Any]) -> str:
    """Serialize JSON-compatible action parameters deterministically."""
    if not isinstance(payload, Mapping) or not payload:
        raise ValueError("payload da ação deve ser um objeto não vazio")
    try:
        return json.dumps(payload, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("payload deve conter somente valores JSON finitos") from exc


def action_digest(tool_id: str, target: str, payload: Mapping[str, Any]) -> str:
    for name, value in (("tool_id", tool_id), ("target", target)):
        if not isinstance(value, str) or not _SAFE_ID.fullmatch(value):
            raise ValueError(f"{name} inválido")
    canonical = canonical_payload(payload)
    raw = json.dumps({"tool_id": tool_id, "target": target, "payload": canonical},
                     ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class HumanPrincipal:
    """Identity assertion supplied by a trusted authentication adapter."""
    subject: str
    authn_method: str
    authenticated_at: datetime

    def __post_init__(self) -> None:
        if not _SAFE_ID.fullmatch(self.subject):
            raise ValueError("subject humano inválido")
        if not self.authn_method or not _SAFE_ID.fullmatch(self.authn_method):
            raise ValueError("método de autenticação inválido")
        if self.authenticated_at.tzinfo is None:
            raise ValueError("authenticated_at precisa conter fuso")


@dataclass(frozen=True)
class ActionAuthorization:
    authorization_id: str
    episode_id: str
    tool_id: str
    target: str
    action_digest: str
    approver_subject: str
    authn_method: str
    status: str
    expires_at: str
    created_at: str
    consumed_at: str | None = None


class ActionAuthorizationStore:
    """SQLite-backed authorization lifecycle with atomic one-time consume."""

    def __init__(self, state: State):
        self.state = state
        with self.state.conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS action_authorizations (
                    authorization_id TEXT PRIMARY KEY,
                    episode_id TEXT NOT NULL,
                    tool_id TEXT NOT NULL,
                    target TEXT NOT NULL,
                    action_digest TEXT NOT NULL,
                    approver_subject TEXT NOT NULL,
                    authn_method TEXT NOT NULL,
                    authenticated_at TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN
                        ('APPROVED','CONSUMED','REVOKED','EXPIRED')),
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    consumed_at TEXT,
                    revoked_at TEXT,
                    revoke_reason TEXT
                )
            """)
            conn.execute("""CREATE INDEX IF NOT EXISTS idx_action_auth_episode
                            ON action_authorizations(episode_id, created_at)""")

    def issue(self, *, episode_id: str, tool_id: str, target: str,
              payload: Mapping[str, Any], principal: HumanPrincipal,
              ttl: timedelta = timedelta(minutes=10)) -> ActionAuthorization:
        if not _SAFE_ID.fullmatch(episode_id):
            raise ValueError("episode_id inválido")
        if not isinstance(principal, HumanPrincipal):
            raise ValueError("principal humano autenticado obrigatório")
        if ttl <= timedelta(0) or ttl > timedelta(hours=24):
            raise ValueError("validade deve ser maior que zero e no máximo 24 horas")
        now = _utc_now()
        expires = now + ttl
        auth_id = str(uuid.uuid4())
        digest = action_digest(tool_id, target, payload)
        with self.state.conn() as conn:
            conn.execute("""
                INSERT INTO action_authorizations (
                    authorization_id, episode_id, tool_id, target, action_digest,
                    approver_subject, authn_method, authenticated_at, status,
                    created_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'APPROVED', ?, ?)
            """, (auth_id, episode_id, tool_id, target, digest, principal.subject,
                  principal.authn_method, _iso(principal.authenticated_at),
                  _iso(now), _iso(expires)))
        return self.get(auth_id)

    def get(self, authorization_id: str) -> ActionAuthorization:
        with self.state.conn() as conn:
            row = conn.execute(
                "SELECT * FROM action_authorizations WHERE authorization_id = ?",
                (authorization_id,),
            ).fetchone()
        if row is None:
            raise KeyError("autorização não encontrada")
        return ActionAuthorization(
            authorization_id=row["authorization_id"], episode_id=row["episode_id"],
            tool_id=row["tool_id"], target=row["target"], action_digest=row["action_digest"],
            approver_subject=row["approver_subject"], authn_method=row["authn_method"],
            status=row["status"], expires_at=row["expires_at"], created_at=row["created_at"],
            consumed_at=row["consumed_at"],
        )

    def revoke(self, authorization_id: str, *, principal: HumanPrincipal,
               reason: str) -> bool:
        if not isinstance(principal, HumanPrincipal) or not reason.strip():
            raise ValueError("principal autenticado e motivo são obrigatórios")
        now = _iso(_utc_now())
        with self.state.conn() as conn:
            cur = conn.execute("""
                UPDATE action_authorizations
                   SET status='REVOKED', revoked_at=?, revoke_reason=?
                 WHERE authorization_id=? AND status='APPROVED' AND expires_at>?
            """, (now, reason.strip()[:500], authorization_id, now))
            return cur.rowcount == 1

    def consume(self, authorization_id: str, *, episode_id: str, tool_id: str,
                target: str, payload: Mapping[str, Any]) -> ActionAuthorization:
        digest = action_digest(tool_id, target, payload)
        now = _iso(_utc_now())
        rejected = False
        with self.state.conn() as conn:
            cur = conn.execute("""
                UPDATE action_authorizations
                   SET status='CONSUMED', consumed_at=?
                 WHERE authorization_id=? AND episode_id=? AND tool_id=?
                   AND target=? AND action_digest=? AND status='APPROVED'
                   AND expires_at>?
            """, (now, authorization_id, episode_id, tool_id, target, digest, now))
            if cur.rowcount != 1:
                rejected = True
                current = conn.execute(
                    "SELECT status, expires_at FROM action_authorizations WHERE authorization_id=?",
                    (authorization_id,),
                ).fetchone()
                if current and current["status"] == "APPROVED" and current["expires_at"] <= now:
                    conn.execute("""UPDATE action_authorizations SET status='EXPIRED'
                                    WHERE authorization_id=? AND status='APPROVED'""",
                                 (authorization_id,))
            else:
                row = conn.execute(
                    "SELECT * FROM action_authorizations WHERE authorization_id=?",
                    (authorization_id,),
                ).fetchone()
        # Raise only after State.conn commits. Raising inside the context would
        # roll back the EXPIRED transition along with the failed consume.
        if rejected:
            raise PermissionError("autorização inválida, expirada, revogada, consumida ou incompatível com a ação")
        return ActionAuthorization(
            authorization_id=row["authorization_id"], episode_id=row["episode_id"],
            tool_id=row["tool_id"], target=row["target"], action_digest=row["action_digest"],
            approver_subject=row["approver_subject"], authn_method=row["authn_method"],
            status=row["status"], expires_at=row["expires_at"], created_at=row["created_at"],
            consumed_at=row["consumed_at"],
        )
