"""One-shot, durable quota guard. No transport or provider enablement."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from .source_pilot import GDELT, MAX_PER_SOURCE, MAX_TOTAL, WIKI
from .state import State

ALLOWED_SOURCES = frozenset({WIKI, GDELT, "crossref.works"})
OUTCOMES = frozenset({"ok", "forbidden", "rate_limited", "billing", "invalid", "unknown"})
SHA = re.compile(r"[0-9a-f]{64}")


class QuotaDenied(ValueError):
    """A reservation or its settlement could not safely proceed."""


@dataclass(frozen=True, slots=True)
class SourceGrant:
    source_id: str
    evidence_sha256: str
    verified_at: datetime
    valid_until: datetime
    attempts: int
    min_spacing_seconds: int
    cost_micros_brl: int
    authorized: bool


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"),
    ).encode("ascii")).hexdigest()


def _is_sha(value: object) -> bool:
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def _utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise QuotaDenied("explicit UTC-aware time required")
    return value.astimezone(timezone.utc)


def _schema(conn) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS source_pilot_round (
            singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
            plan_sha256 TEXT NOT NULL,
            review_sha256 TEXT NOT NULL,
            started_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TRIGGER IF NOT EXISTS source_pilot_round_no_update
        BEFORE UPDATE ON source_pilot_round
        BEGIN SELECT RAISE(ABORT, 'source pilot round is immutable'); END
    """)
    conn.execute("""
        CREATE TRIGGER IF NOT EXISTS source_pilot_round_no_delete
        BEFORE DELETE ON source_pilot_round
        BEGIN SELECT RAISE(ABORT, 'source pilot round is immutable'); END
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS source_pilot_attempts (
            id INTEGER PRIMARY KEY,
            plan_sha256 TEXT NOT NULL,
            source_id TEXT NOT NULL,
            request_sha256 TEXT NOT NULL UNIQUE,
            evidence_sha256 TEXT NOT NULL,
            reserved_at TEXT NOT NULL,
            min_spacing_seconds INTEGER NOT NULL,
            source_attempt_limit INTEGER NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS source_pilot_outcomes (
            attempt_id INTEGER PRIMARY KEY REFERENCES source_pilot_attempts(id),
            result TEXT NOT NULL,
            finished_at TEXT NOT NULL
        )
    """)
    # Guard accidental updates/deletes as well as application-level no-retry.
    for table in ("source_pilot_attempts", "source_pilot_outcomes"):
        for operation in ("UPDATE", "DELETE"):
            conn.execute(f"""
                CREATE TRIGGER IF NOT EXISTS {table}_no_{operation.lower()}
                BEFORE {operation} ON {table}
                BEGIN SELECT RAISE(ABORT, 'source pilot ledger is immutable'); END
            """)


class PilotQuota:
    """Use a single shared State for the pilot; reservations are never refunded.

    The caller must verify the source grant and plan against external policy.
    This component does not establish authorization or make any HTTP requests.
    """

    def __init__(self, state: State, requests: dict[str, tuple[str, ...]]) -> None:
        if len(requests) != 2 or not set(requests) <= ALLOWED_SOURCES:
            raise QuotaDenied("pilot requires two supported sources")
        if any(
            not isinstance(items, tuple) or not 1 <= len(items) <= MAX_PER_SOURCE
            or not all(_is_sha(item) for item in items)
            for items in requests.values()
        ):
            raise QuotaDenied("invalid or oversized request plan")
        ids = [item for items in requests.values() for item in items]
        if len(ids) != len(set(ids)) or len(ids) > MAX_TOTAL:
            raise QuotaDenied("duplicate or oversized request plan")
        self._state = state
        self._requests = {source: tuple(sorted(items)) for source, items in requests.items()}
        self._plan_sha = _digest(self._requests)

    def begin_reviewed_round(self, review_sha256: str, *, now: datetime) -> None:
        """Consume the single operator round before any request or artifact IO.

        No reset, resume or automatic round renewal. The State must be the same
        shared operational State for the prior pilot and this round.
        """
        ts = _utc(now)
        if not _is_sha(review_sha256):
            raise QuotaDenied("missing externally pinned review")
        with self._state.conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            _schema(conn)
            if (conn.execute("SELECT 1 FROM source_pilot_round").fetchone()
                    or conn.execute("SELECT 1 FROM source_pilot_attempts LIMIT 1").fetchone()):
                raise QuotaDenied("one-shot round already started or pilot previously attempted")
            conn.execute("INSERT INTO source_pilot_round VALUES (1, ?, ?, ?)",
                         (self._plan_sha, review_sha256, ts.isoformat()))

    def reserve(self, source_id: str, request_sha256: str, grant: SourceGrant | None,
                *, now: datetime) -> int:
        ts = _utc(now)
        if request_sha256 not in self._requests.get(source_id, ()):
            raise QuotaDenied("request not in pinned pilot plan")
        if (not isinstance(grant, SourceGrant) or grant.authorized is not True
                or grant.source_id != source_id or not _is_sha(grant.evidence_sha256)
                or type(grant.cost_micros_brl) is not int or grant.cost_micros_brl != 0
                or type(grant.attempts) is not int or not 1 <= grant.attempts <= MAX_PER_SOURCE
                or type(grant.min_spacing_seconds) is not int
                or not 1 <= grant.min_spacing_seconds <= 86400):
            raise QuotaDenied("missing valid zero-cost source grant")
        verified, expires = _utc(grant.verified_at), _utc(grant.valid_until)
        if not verified <= ts < expires or expires - verified > timedelta(days=30):
            raise QuotaDenied("source grant is not current")

        with self._state.conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            _schema(conn)
            # At most four rows by construction; a single atomic transaction pins
            # the date-specific plan, checks limits and commits before dispatch.
            rows = conn.execute("""
                SELECT a.*, o.result, o.finished_at FROM source_pilot_attempts a
                LEFT JOIN source_pilot_outcomes o ON o.attempt_id = a.id ORDER BY a.id
            """).fetchall()
            round_row = conn.execute("SELECT * FROM source_pilot_round").fetchone()
            if round_row is not None:
                if (round_row["plan_sha256"] != self._plan_sha
                        or round_row["review_sha256"] != grant.evidence_sha256):
                    raise QuotaDenied("round is pinned to another plan or review")
                if ts < datetime.fromisoformat(round_row["started_at"]):
                    raise QuotaDenied("clock precedes round start")
                if any(row["result"] is not None and row["result"] != "ok" for row in rows):
                    raise QuotaDenied("reviewed round stopped after unsuccessful attempt")
            if rows and rows[0]["plan_sha256"] != self._plan_sha:
                raise QuotaDenied("another plan is already pinned to the one-shot pilot")
            if any(row["result"] == "billing" for row in rows):
                raise QuotaDenied("pilot stopped after a billing signal")
            if any(row["result"] is None for row in rows):
                raise QuotaDenied("unsettled attempt; no automatic restart")
            if any(row["request_sha256"] == request_sha256 for row in rows):
                raise QuotaDenied("request already reserved; no retry")
            if len(rows) >= MAX_TOTAL:
                raise QuotaDenied("pilot attempt limit reached")
            attempts = [row for row in rows if row["source_id"] == source_id]
            if any(row["result"] != "ok" for row in attempts):
                raise QuotaDenied("source stopped after an unsuccessful attempt")
            limit = min(grant.attempts, *(row["source_attempt_limit"] for row in attempts), MAX_PER_SOURCE)
            if len(attempts) >= limit:
                raise QuotaDenied("source attempt limit reached")
            if rows and ts < datetime.fromisoformat(rows[-1]["finished_at"]):
                raise QuotaDenied("clock precedes previous outcome")
            if attempts:
                previous = attempts[-1]
                spacing = max(previous["min_spacing_seconds"], grant.min_spacing_seconds)
                if ts - datetime.fromisoformat(previous["finished_at"]) < timedelta(seconds=spacing):
                    raise QuotaDenied("source spacing not elapsed")
            result = conn.execute("""
                INSERT INTO source_pilot_attempts
                    (plan_sha256, source_id, request_sha256, evidence_sha256,
                     reserved_at, min_spacing_seconds, source_attempt_limit)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (self._plan_sha, source_id, request_sha256, grant.evidence_sha256,
                  ts.isoformat(), grant.min_spacing_seconds, limit))
            return int(result.lastrowid)

    def record_outcome(self, attempt_id: int, outcome: str, *, now: datetime) -> None:
        ts = _utc(now)
        if type(attempt_id) is not int or attempt_id < 1 or not isinstance(outcome, str) or outcome not in OUTCOMES:
            raise QuotaDenied("invalid outcome")
        with self._state.conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            _schema(conn)
            attempt = conn.execute("""
                SELECT a.plan_sha256, a.reserved_at, o.result
                FROM source_pilot_attempts a
                LEFT JOIN source_pilot_outcomes o ON o.attempt_id = a.id
                WHERE a.id = ?
            """, (attempt_id,)).fetchone()
            if not attempt or attempt["plan_sha256"] != self._plan_sha:
                raise QuotaDenied("reservation missing or not from this pilot")
            if attempt["result"] is not None:
                raise QuotaDenied("outcome already recorded")
            if ts < datetime.fromisoformat(attempt["reserved_at"]):
                raise QuotaDenied("outcome precedes reservation")
            conn.execute("INSERT INTO source_pilot_outcomes VALUES (?, ?, ?)",
                         (attempt_id, outcome, ts.isoformat()))
