"""CLI-facing orchestration for the editorial research subsystem.

This module deliberately reuses the existing State, ResearchStore and
KnowledgeBuilder. It does not create a second database or an alternate LLM
client.
"""
from __future__ import annotations

from pathlib import Path

from .knowledge_builder import KnowledgeBuilder
from .research_store import ResearchStore
from .research_workflow import ingest_local_document
from .research_discovery import discover_web_sources


def ingest(store: ResearchStore, root: Path, relative_path: str,
           *, editorial_profile_id: str = "biblr-biblical") -> dict:
    """Ingest one explicitly selected local document into one editorial namespace."""
    return ingest_local_document(
        store, root, relative_path, editorial_profile_id=editorial_profile_id
    )


def search(store: ResearchStore, query: str, *, limit: int = 10,
           source_id: str | None = None, match: str = "all",
           expand: bool = False,
           editorial_profile_id: str | None = None) -> list[dict]:
    """Retrieve evidence, optionally using controlled lexical expansion."""
    if expand:
        from .research_query_expansion import search_expanded
        return search_expanded(
            store, query, limit=limit, source_id=source_id, match=match,
            editorial_profile_id=editorial_profile_id,
        )
    return store.search(
        query, limit=limit, source_id=source_id, match=match,
        editorial_profile_id=editorial_profile_id,
    )


def build(store: ResearchStore, llm, evidence_ids: list[str], *,
          episode: str | None = None, temperature: float = 0.0,
          editorial_profile_id: str | None = None) -> dict:
    """Extract claims and assess their evidence using the shared LLM client."""
    builder = KnowledgeBuilder(store, llm)
    return builder.extract_and_assess(
        evidence_ids,
        episode=episode,
        temperature=temperature,
        editorial_profile_id=editorial_profile_id,
    )


def status(store: ResearchStore) -> dict:
    """Return persisted research counts, including append-only assessments."""
    result = store.counts()
    with store.state.conn() as conn:
        result["assessments"] = conn.execute(
            "SELECT COUNT(*) FROM research_claim_assessments"
        ).fetchone()[0] if _table_exists(conn, "research_claim_assessments") else 0
    return result


def _table_exists(conn, table: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    return row is not None


def discover(
    store: ResearchStore,
    llm,
    topic: str,
    *,
    editorial_profile_id: str = "biblr-biblical",
    max_queries: int = 6,
    results_per_query: int = 4,
    max_sources: int = 12,
    episode: str | None = None,
) -> dict:
    """Run bounded web discovery and persist source evidence in one profile."""
    return discover_web_sources(
        store,
        llm,
        topic,
        editorial_profile_id,
        max_queries=max_queries,
        results_per_query=results_per_query,
        max_sources=max_sources,
        episode=episode,
    )
