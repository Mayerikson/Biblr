"""Orchestration for safe local editorial research ingestion."""
from __future__ import annotations

from pathlib import Path

from .chunking import chunk_document
from .ingestion import ingest_document
from .research_store import ResearchStore


def ingest_local_document(
    store: ResearchStore,
    root: Path,
    relative_path: str,
    *,
    max_bytes: int = 5 * 1024 * 1024,
    max_chars: int = 1200,
    overlap_chars: int = 120,
    accessed_at: str | None = None,
    editorial_profile_id: str = "biblr-biblical",
) -> dict:
    """Safely ingest a local document and persist its source and evidence.

    Reads only an authorized local document, creates deterministic evidence,
    and atomically reconciles the stored evidence set for that source.
    No network access, code execution or external file writes are performed.
    """

    if not isinstance(store, ResearchStore):
        raise TypeError("store deve ser uma instância de ResearchStore")

    if not isinstance(root, (str, Path)):
        raise ValueError("root deve ser um caminho válido")

    # Stage 1: authorized local ingestion.
    document = ingest_document(
        Path(root),
        relative_path,
        max_bytes=max_bytes,
        accessed_at=accessed_at,
        editorial_profile_id=editorial_profile_id,
    )

    source = document["source"]
    normalized_text = document["text"]

    # Stage 2: deterministic evidence generation.
    evidences = chunk_document(
        source,
        normalized_text,
        max_chars=max_chars,
        overlap_chars=overlap_chars,
    )

    source_id = source["source_id"]
    evidence_ids = [
        evidence["evidence_id"]
        for evidence in evidences
    ]
    expected_ids = set(evidence_ids)

    # Stage 3: detect whether this exact evidence set is already persisted.
    existing_source = store.get_source(source_id)

    if existing_source is not None:
        with store.state.conn() as conn:
            rows = conn.execute(
                """
                SELECT
                    e.evidence_id,
                    EXISTS (
                        SELECT 1
                        FROM research_citations AS c
                        WHERE c.evidence_id = e.evidence_id
                        LIMIT 1
                    ) AS is_cited
                FROM research_evidences AS e
                WHERE e.source_id = ?
                """,
                (source_id,),
            ).fetchall()

        persisted_ids = {row["evidence_id"] for row in rows}
        cited_obsolete_ids = {
            row["evidence_id"]
            for row in rows
            if row["is_cited"] and row["evidence_id"] not in expected_ids
        }

        expected_records_exist = all(
            store.get_evidence(evidence_id) is not None
            for evidence_id in evidence_ids
        )

        # Cited obsolete evidence is intentionally retained as historical
        # material. It must not force an otherwise complete ingestion to run
        # again on every invocation.
        if (
            expected_records_exist
            and expected_ids.issubset(persisted_ids)
            and persisted_ids - expected_ids == cited_obsolete_ids
        ):
            return {
                "source_id": source_id,
                "evidence_count": len(evidences),
                "evidence_ids": evidence_ids,
                "content_sha256": source["content_sha256"],
                "already_ingested": True,
                "retained_cited_evidence_ids": sorted(cited_obsolete_ids),
            }

    # Stage 4: atomic persistence and reconciliation.
    store.save_bundle(
        sources=[source],
        evidences=evidences,
        claims=[],
        citations=[],
        replace_evidence_sources={source_id},
    )

    # Stage 5: deterministic operation summary. The store has removed obsolete
    # uncited evidence; only obsolete evidence protected by citations may remain.
    with store.state.conn() as conn:
        retained_cited_ids = {
            row["evidence_id"]
            for row in conn.execute(
                """
                SELECT e.evidence_id
                FROM research_evidences AS e
                WHERE e.source_id = ?
                AND EXISTS (
                    SELECT 1
                    FROM research_citations AS c
                    WHERE c.evidence_id = e.evidence_id
                )
                """,
                (source_id,),
            )
            if row["evidence_id"] not in expected_ids
        }

    return {
        "source_id": source_id,
        "evidence_count": len(evidences),
        "evidence_ids": evidence_ids,
        "content_sha256": source["content_sha256"],
        "already_ingested": False,
        "retained_cited_evidence_ids": sorted(retained_cited_ids),
    }
