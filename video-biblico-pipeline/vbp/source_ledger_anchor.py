"""Portable continuity witness for the existing one-shot pilot ledger.

An anchor is a private hash-only record, not a grant or a reservation service.
A caller must pin a trusted initial fingerprint, retain the canonical latest
anchor in an independent compare-and-swap store, and verify that store's
identity, durability and permissions. This module never writes a database,
contacts a provider, creates a remote repository, or grants live permission.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

from .source_pilot_diagnostics import (_check_fingerprint, _ledger, _ledger_fingerprint_rows,
                                       _ledger_timestamp)
from .source_pilot_quota import ALLOWED_SOURCES, SHA, OUTCOMES
from .source_pilot import MAX_TOTAL

# A consumed round supports at most one reservation and one outcome per attempt.
MAX_REVISION = 2 * MAX_TOTAL
MAX_ANCHOR_BYTES = 512


def _sha(value: object) -> bool:
    return isinstance(value, str) and SHA.fullmatch(value) is not None


@dataclass(frozen=True, slots=True)
class LedgerAnchor:
    revision: int
    ledger_sha256: str
    previous_anchor_sha256: str | None = None

    def __post_init__(self) -> None:
        if (type(self.revision) is not int or not 0 <= self.revision <= MAX_REVISION
                or not _sha(self.ledger_sha256)
                or (self.revision == 0 and self.previous_anchor_sha256 is not None)
                or (self.revision > 0 and not _sha(self.previous_anchor_sha256))):
            raise ValueError("invalid continuity anchor")

    def encode(self) -> bytes:
        return json.dumps({"schema_version": 1, "revision": self.revision,
                           "ledger_sha256": self.ledger_sha256,
                           "previous_anchor_sha256": self.previous_anchor_sha256},
                          separators=(",", ":"), sort_keys=True).encode("ascii")

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.encode()).hexdigest()

    @classmethod
    def decode(cls, data: bytes) -> LedgerAnchor:
        if not isinstance(data, bytes) or not 0 < len(data) <= MAX_ANCHOR_BYTES:
            raise ValueError("invalid anchor bytes")
        try:
            doc = json.loads(data.decode("ascii"))
            if (not isinstance(doc, dict)
                    or set(doc) != {"schema_version", "revision", "ledger_sha256",
                                    "previous_anchor_sha256"}
                    or type(doc["schema_version"]) is not int or doc["schema_version"] != 1):
                raise ValueError("unknown anchor schema")
            anchor = cls(doc["revision"], doc["ledger_sha256"], doc["previous_anchor_sha256"])
            # Exact canonical serialization rejects duplicates, whitespace, extra fields.
            if data != anchor.encode():
                raise ValueError("noncanonical anchor")
            return anchor
        except (UnicodeError, ValueError, TypeError, RecursionError) as exc:
            raise ValueError("invalid continuity anchor bytes") from exc


def pin_snapshot(db_path: Path, *, trusted_ledger_sha256: str) -> LedgerAnchor:
    """Bind an existing consumed round to an independently trusted digest.

    This is only a candidate root. Never bootstrap/reinitialize a missing
    operational anchor without an independently authenticated migration.
    """
    rounds, attempts = _ledger(db_path)
    digest = _ledger_fingerprint_rows(rounds, attempts)["sha256"]
    _check_fingerprint(trusted_ledger_sha256, digest)
    return LedgerAnchor(0, digest)


def verify_snapshot(anchor: LedgerAnchor, db_path: Path) -> dict:
    """Verify a snapshot against a caller-supplied trusted latest anchor."""
    if not isinstance(anchor, LedgerAnchor):
        raise ValueError("trusted latest anchor required")
    report = _ledger_fingerprint_rows(*_ledger(db_path))
    _check_fingerprint(anchor.ledger_sha256, report["sha256"])
    return report


def _reservation(row: dict) -> dict:
    return {key: value for key, value in row.items() if key not in ("result", "finished_at")}


def _check_transition(old: list[dict], new: list[dict]) -> None:
    """Accept exactly one append-only reservation OR settlement.

    This checks history continuity, not grant validity or factual outcomes.
    Existing PilotQuota remains the sole local reservation policy.
    """
    if len(new) == len(old) + 1 and new[:-1] == old:
        row = new[-1]
        if (all(item["result"] == "ok" for item in old)
                and row["result"] is None and row["finished_at"] is None
                and type(row["id"]) is int and row["id"] == len(new)
                and row["source_id"] in ALLOWED_SOURCES and _sha(row["request_sha256"])
                and (not old or _ledger_timestamp(row["reserved_at"]) >= _ledger_timestamp(old[-1]["finished_at"]))
                and row["request_sha256"] not in {item["request_sha256"] for item in old}):
            return
    elif old and len(new) == len(old) and new[:-1] == old[:-1]:
        before, after = old[-1], new[-1]
        if (before["result"] is None and before["finished_at"] is None
                and after["result"] in OUTCOMES
                and _reservation(before) == _reservation(after)
                and _ledger_timestamp(after["finished_at"]) >= _ledger_timestamp(before["reserved_at"])):
            return
    raise ValueError("ledger transition is not a single append-only event")


def advance_anchor(previous: LedgerAnchor, before_db: Path, after_db: Path) -> LedgerAnchor:
    """Propose one successor; the caller must atomically compare-and-swap it.

    Both inputs are isolated, stable snapshots, not a changing live database.
    No transport is authorized by proposing or storing this witness.
    """
    if not isinstance(previous, LedgerAnchor):
        raise ValueError("trusted prior anchor required")
    old_rounds, old_attempts = _ledger(before_db)
    new_rounds, new_attempts = _ledger(after_db)
    old = _ledger_fingerprint_rows(old_rounds, old_attempts)
    new = _ledger_fingerprint_rows(new_rounds, new_attempts)
    _check_fingerprint(previous.ledger_sha256, old["sha256"])
    if old_rounds != new_rounds:
        raise ValueError("round identity changed")
    _check_transition(old_attempts, new_attempts)
    # Match the consumed round identity, even if after_db was not created by
    # the normal quota writer. This does not attest the underlying grant.
    if any(item["plan_sha256"] != new_rounds[0]["plan_sha256"]
           or item["evidence_sha256"] != new_rounds[0]["review_sha256"]
           or _ledger_timestamp(item["reserved_at"]) < _ledger_timestamp(new_rounds[0]["started_at"])
           for item in new_attempts):
        raise ValueError("attempt outside anchored round")
    return LedgerAnchor(previous.revision + 1, new["sha256"], previous.sha256)
