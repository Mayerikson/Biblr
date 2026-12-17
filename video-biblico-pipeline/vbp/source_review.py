"""Append-only human review ledger for editorial research sources.

A textual support assessment is not a source-authority decision. This ledger
stores explicit reviewer decisions separately from immutable ingestion data.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from .research_store import ResearchStore

DECISIONS = {"VERIFIED", "REJECTED", "REVIEW_REQUIRED", "INACCESSIBLE"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS research_source_reviews (
    review_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    editorial_profile_id TEXT NOT NULL,
    content_sha256 TEXT,
    reviewer TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (
        decision IN ('VERIFIED','REJECTED','REVIEW_REQUIRED','INACCESSIBLE')
    ),
    rationale TEXT NOT NULL,
    reviewed_at TEXT NOT NULL,
    record_json TEXT NOT NULL,
    FOREIGN KEY (source_id)
        REFERENCES research_sources(source_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_source_reviews_latest
ON research_source_reviews(source_id, reviewed_at DESC, review_id DESC);
CREATE TRIGGER IF NOT EXISTS source_reviews_no_update
BEFORE UPDATE ON research_source_reviews
BEGIN
    SELECT RAISE(ABORT, 'source reviews are append-only');
END;
CREATE TRIGGER IF NOT EXISTS source_reviews_no_delete
BEFORE DELETE ON research_source_reviews
BEGIN
    SELECT RAISE(ABORT, 'source reviews are append-only');
END;
"""


class SourceReviewError(ValueError):
    """Raised when a human source-review decision is invalid."""


def _ensure_schema(store: ResearchStore) -> None:
    if not isinstance(store, ResearchStore):
        raise TypeError("store deve ser uma instância de ResearchStore")
    with store.state.conn() as conn:
        conn.executescript(SCHEMA)


def record_source_review(
    store: ResearchStore,
    source_id: str,
    *,
    reviewer: str,
    decision: str,
    rationale: str,
) -> dict:
    """Append a human attestation bound to the exact source content hash."""
    _ensure_schema(store)
    if not isinstance(source_id, str) or not source_id.strip():
        raise SourceReviewError("source_id inválido")
    if not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer) > 200:
        raise SourceReviewError("reviewer deve identificar o revisor")
    if not isinstance(decision, str) or decision not in DECISIONS:
        raise SourceReviewError("decisão de revisão inválida")
    if not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 4000:
        raise SourceReviewError("rationale deve justificar a decisão (até 4000 caracteres)")

    reviewed_at = datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
    review_id = "sr-" + uuid.uuid4().hex
    with store.state.conn() as conn:
        source_row = conn.execute(
            """
            SELECT s.record_json, scope.editorial_profile_id
            FROM research_sources AS s
            JOIN research_source_scopes AS scope ON scope.source_id = s.source_id
            WHERE s.source_id = ?
            """,
            (source_id,),
        ).fetchone()
        if source_row is None:
            raise SourceReviewError("fonte inexistente ou sem namespace editorial")
        source = json.loads(source_row["record_json"])
        content_sha256 = source.get("content_sha256")
        if not isinstance(content_sha256, str) or len(content_sha256) != 64:
            raise SourceReviewError(
                "fonte sem SHA-256 válido; não é possível registrar revisão vinculada ao conteúdo"
            )
        record = {
            "schema_version": "biblr.source_review.v1",
            "review_id": review_id,
            "source_id": source_id,
            "editorial_profile_id": source_row["editorial_profile_id"],
            "content_sha256": content_sha256,
            "reviewer": reviewer.strip(),
            "decision": decision,
            "rationale": rationale.strip(),
            "reviewed_at": reviewed_at,
        }
        payload = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        conn.execute(
            """
            INSERT INTO research_source_reviews(
                review_id, source_id, editorial_profile_id, content_sha256,
                reviewer, decision, rationale, reviewed_at, record_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                review_id, source_id, record["editorial_profile_id"],
                record["content_sha256"], record["reviewer"], decision,
                record["rationale"], reviewed_at, payload,
            ),
        )
    return record


def latest_source_reviews(
    store: ResearchStore,
    source_ids: list[str],
) -> dict[str, dict]:
    """Return the latest human decision per source, without changing source data."""
    _ensure_schema(store)
    ids = list(dict.fromkeys(source_ids))
    if not ids:
        return {}
    if any(not isinstance(item, str) or not item.strip() for item in ids):
        raise SourceReviewError("source_ids contém identificador inválido")
    placeholders = ",".join("?" for _ in ids)
    with store.state.conn() as conn:
        rows = conn.execute(
            f"""
            SELECT r.source_id, r.record_json, s.record_json AS source_json
            FROM research_source_reviews AS r
            JOIN research_sources AS s ON s.source_id = r.source_id
            JOIN (
                SELECT source_id, MAX(reviewed_at) AS latest_at
                FROM research_source_reviews
                WHERE source_id IN ({placeholders})
                GROUP BY source_id
            ) AS latest
              ON latest.source_id = r.source_id
             AND latest.latest_at = r.reviewed_at
            WHERE r.source_id IN ({placeholders})
            ORDER BY r.source_id, r.review_id
            """,
            [*ids, *ids],
        ).fetchall()
    result: dict[str, dict] = {}
    for row in rows:
        record = json.loads(row["record_json"])
        source = json.loads(row["source_json"])
        # A human decision is valid only for the exact content reviewed.
        if record.get("content_sha256") != source.get("content_sha256"):
            record = {
                **record,
                "reviewed_decision": record["decision"],
                "decision": "STALE_REVIEW",
            }
        # Multiple decisions can share a timestamp; deterministic last row wins.
        result[row["source_id"]] = record
    return result



def source_review_status(store: ResearchStore, source_id: str) -> dict:
    """Return source identity and its latest valid human review, if any."""
    _ensure_schema(store)
    if not isinstance(source_id, str) or not source_id.strip():
        raise SourceReviewError("source_id inválido")
    with store.state.conn() as conn:
        row = conn.execute(
            """
            SELECT source.record_json, scope.editorial_profile_id
            FROM research_sources AS source
            JOIN research_source_scopes AS scope ON scope.source_id = source.source_id
            WHERE source.source_id = ?
            """,
            (source_id,),
        ).fetchone()
    if row is None:
        raise SourceReviewError("fonte inexistente ou sem namespace editorial")
    source = json.loads(row["record_json"])
    latest = latest_source_reviews(store, [source_id]).get(source_id)
    return {
        "source_id": source_id,
        "title": source.get("title"),
        "editorial_profile_id": row["editorial_profile_id"],
        "content_sha256": source.get("content_sha256"),
        "review": latest,
        "review_status": latest["decision"] if latest else "UNREVIEWED",
    }
