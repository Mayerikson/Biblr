"""Append-only human editorial review for evidence-backed claims."""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone

from .research_store import ResearchStore

DECISIONS = {"APPROVED", "REJECTED", "REVISION_REQUIRED"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS research_claim_reviews (
    review_id TEXT PRIMARY KEY,
    claim_id TEXT NOT NULL,
    editorial_profile_id TEXT NOT NULL,
    claim_evidence_sha256 TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (
        decision IN ('APPROVED','REJECTED','REVISION_REQUIRED')
    ),
    rationale TEXT NOT NULL,
    reviewed_at TEXT NOT NULL,
    record_json TEXT NOT NULL,
    FOREIGN KEY (claim_id)
        REFERENCES research_claims(claim_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_claim_reviews_latest
ON research_claim_reviews(claim_id, reviewed_at DESC, review_id DESC);
CREATE TRIGGER IF NOT EXISTS claim_reviews_no_update
BEFORE UPDATE ON research_claim_reviews
BEGIN
    SELECT RAISE(ABORT, 'claim reviews are append-only');
END;
CREATE TRIGGER IF NOT EXISTS claim_reviews_no_delete
BEFORE DELETE ON research_claim_reviews
BEGIN
    SELECT RAISE(ABORT, 'claim reviews are append-only');
END;
"""


class ClaimReviewError(ValueError):
    """Invalid or impossible human claim-review operation."""


def _ensure_schema(store: ResearchStore) -> None:
    if not isinstance(store, ResearchStore):
        raise TypeError("store deve ser uma instância de ResearchStore")
    with store.state.conn() as conn:
        conn.executescript(SCHEMA)


def _claim_evidence_fingerprint(store: ResearchStore, claim_id: str) -> tuple[str, str]:
    claim = store.get_claim(claim_id)
    if claim is None:
        raise ClaimReviewError("afirmação inexistente")
    with store.state.conn() as conn:
        assessment_table_exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='research_claim_assessments'"
        ).fetchone() is not None
        assessment_select = (
            "assessment.record_json AS assessment_json"
            if assessment_table_exists else "NULL AS assessment_json"
        )
        assessment_join = (
            "LEFT JOIN research_claim_assessments AS assessment "
            "ON assessment.claim_id = cit.claim_id "
            "AND assessment.evidence_id = cit.evidence_id"
            if assessment_table_exists else ""
        )
        rows = conn.execute(
            f"""
            SELECT cit.record_json AS citation_json,
                   evidence.record_json AS evidence_json,
                   source.record_json AS source_json,
                   scope.editorial_profile_id AS source_profile_id,
                   {assessment_select}
            FROM research_citations AS cit
            JOIN research_evidences AS evidence
              ON evidence.evidence_id = cit.evidence_id
             AND evidence.source_id = cit.source_id
            JOIN research_sources AS source ON source.source_id = cit.source_id
            JOIN research_source_scopes AS scope ON scope.source_id = source.source_id
            {assessment_join}
            WHERE cit.claim_id = ?
            ORDER BY cit.citation_id
            """,
            (claim_id,),
        ).fetchall()
    if not rows:
        raise ClaimReviewError("afirmação sem evidências e fontes vinculadas")
    material = {
        "claim": claim,
        "citations": [
            {
                "citation": json.loads(row["citation_json"]),
                "evidence": json.loads(row["evidence_json"]),
                "source": json.loads(row["source_json"]),
                "source_profile_id": row["source_profile_id"],
                "assessment": (
                    json.loads(row["assessment_json"])
                    if row["assessment_json"] else None
                ),
            }
            for row in rows
        ],
    }
    profile_id = claim.get("editorial_profile_id")
    evidence_profiles = {
        row["source_profile_id"]
        for row in rows
        if isinstance(row["source_profile_id"], str) and row["source_profile_id"]
    }
    if not isinstance(profile_id, str) or not profile_id:
        if len(evidence_profiles) != 1:
            raise ClaimReviewError(
                "afirmação legada sem perfil editorial único nas fontes vinculadas"
            )
        profile_id = next(iter(evidence_profiles))
    elif evidence_profiles and evidence_profiles != {profile_id}:
        raise ClaimReviewError(
            "perfil editorial da afirmação diverge do perfil das fontes vinculadas"
        )
    canonical = json.dumps(material, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return profile_id, hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def record_claim_review(
    store: ResearchStore,
    claim_id: str,
    *,
    reviewer: str,
    decision: str,
    rationale: str,
) -> dict:
    """Append a decision tied to the exact claim, citations, evidence and source content."""
    _ensure_schema(store)
    if not isinstance(claim_id, str) or not claim_id.strip():
        raise ClaimReviewError("claim_id inválido")
    if not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer) > 200:
        raise ClaimReviewError("reviewer deve identificar o revisor")
    if not isinstance(decision, str) or decision not in DECISIONS:
        raise ClaimReviewError("decisão de revisão da afirmação inválida")
    if not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 4000:
        raise ClaimReviewError("rationale deve justificar a decisão (até 4000 caracteres)")
    profile_id, fingerprint = _claim_evidence_fingerprint(store, claim_id)
    record = {
        "schema_version": "biblr.claim_review.v1",
        "review_id": "cr-" + uuid.uuid4().hex,
        "claim_id": claim_id,
        "editorial_profile_id": profile_id,
        "claim_evidence_sha256": fingerprint,
        "reviewer": reviewer.strip(),
        "decision": decision,
        "rationale": rationale.strip(),
        "reviewed_at": datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z"),
    }
    payload = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    with store.state.conn() as conn:
        conn.execute(
            """
            INSERT INTO research_claim_reviews(
                review_id, claim_id, editorial_profile_id, claim_evidence_sha256,
                reviewer, decision, rationale, reviewed_at, record_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["review_id"], claim_id, profile_id, fingerprint,
                record["reviewer"], decision, record["rationale"],
                record["reviewed_at"], payload,
            ),
        )
    return record


def latest_claim_reviews(store: ResearchStore, claim_ids: list[str]) -> dict[str, dict]:
    _ensure_schema(store)
    ids = list(dict.fromkeys(claim_ids))
    if not ids:
        return {}
    if any(not isinstance(item, str) or not item.strip() for item in ids):
        raise ClaimReviewError("claim_ids contém identificador inválido")
    placeholders = ",".join("?" for _ in ids)
    with store.state.conn() as conn:
        rows = conn.execute(
            f"""
            SELECT review.claim_id, review.record_json
            FROM research_claim_reviews AS review
            JOIN (
                SELECT claim_id, MAX(reviewed_at) AS latest_at
                FROM research_claim_reviews
                WHERE claim_id IN ({placeholders})
                GROUP BY claim_id
            ) AS latest
              ON latest.claim_id = review.claim_id
             AND latest.latest_at = review.reviewed_at
            WHERE review.claim_id IN ({placeholders})
            ORDER BY review.claim_id, review.review_id
            """,
            [*ids, *ids],
        ).fetchall()
    current_fingerprints = {}
    result = {}
    for row in rows:
        claim_id = row["claim_id"]
        if claim_id not in current_fingerprints:
            try:
                current_fingerprints[claim_id] = _claim_evidence_fingerprint(store, claim_id)[1]
            except ClaimReviewError:
                current_fingerprints[claim_id] = None
        record = json.loads(row["record_json"])
        if record.get("claim_evidence_sha256") != current_fingerprints[claim_id]:
            record = {
                **record,
                "reviewed_decision": record["decision"],
                "decision": "STALE_REVIEW",
            }
        result[claim_id] = record
    return result


def claim_review_status(store: ResearchStore, claim_id: str) -> dict:
    profile_id, fingerprint = _claim_evidence_fingerprint(store, claim_id)
    latest = latest_claim_reviews(store, [claim_id]).get(claim_id)
    return {
        "claim_id": claim_id,
        "editorial_profile_id": profile_id,
        "claim_evidence_sha256": fingerprint,
        "review": latest,
        "review_status": latest["decision"] if latest else "UNREVIEWED",
    }
