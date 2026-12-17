"""CLI-facing orchestration for the editorial research subsystem.

This module deliberately reuses the existing State, ResearchStore and
KnowledgeBuilder. It does not create a second database or an alternate LLM
client.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from .knowledge_builder import KnowledgeBuilder, KnowledgeBuilderError
from .chunking import chunk_document
from .ingestion import ingest_web_document
from .research_store import ResearchStore
from .research_workflow import ingest_local_document
from .research_discovery import SafeWebFetcher, discover_web_sources
from .editorial_profiles import load_profile


def ingest(store: ResearchStore, root: Path, relative_path: str,
           *, editorial_profile_id: str = "biblr-biblical") -> dict:
    """Ingest one explicitly selected local document into one editorial namespace."""
    return ingest_local_document(
        store, root, relative_path, editorial_profile_id=editorial_profile_id
    )


def ingest_url(
    store: ResearchStore,
    url: str,
    title: str,
    *,
    editorial_profile_id: str = "biblr-biblical",
    author: str | None = None,
    organization: str | None = None,
    published_at: str | None = None,
    fetcher=None,
) -> dict:
    """Fetch one explicitly selected public URL and persist its evidence.

    Uses the same SSRF-safe, redirect-bounded fetcher as web discovery. The
    captured source remains UNVERIFIED; this operation does not call an LLM.
    Repeating the same URL and content is idempotent through deterministic IDs.
    """
    if not isinstance(store, ResearchStore):
        raise TypeError("store deve ser uma instância de ResearchStore")
    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL da fonte inválida")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("título da fonte obrigatório")

    fetched = (fetcher or SafeWebFetcher()).fetch(url.strip())
    document = ingest_web_document(
        fetched.url,
        title,
        fetched.data,
        fetched.content_type,
        editorial_profile_id=editorial_profile_id,
        author=author,
        organization=organization,
        published_at=published_at,
    )
    source = document["source"]
    evidences = chunk_document(
        source,
        document["text"],
        max_chars=4000,
        overlap_chars=400,
    )
    expected_ids = [item["evidence_id"] for item in evidences]
    existing_source = store.get_source(source["source_id"])
    already_ingested = (
        existing_source is not None
        and all(store.get_evidence(evidence_id) is not None for evidence_id in expected_ids)
    )
    if not already_ingested:
        store.save_bundle(
            sources=[source],
            evidences=evidences,
            claims=[],
            citations=[],
            replace_evidence_sources={source["source_id"]},
        )
    return {
        "status": "PASS",
        "editorial_profile_id": editorial_profile_id,
        "source_id": source["source_id"],
        "title": source["title"],
        "canonical_url": source["canonical_url"],
        "content_sha256": source["content_sha256"],
        "evidence_count": len(evidences),
        "evidence_ids": [item["evidence_id"] for item in evidences],
        "verification_status": "UNVERIFIED",
        "human_review_required": True,
        "llm_calls": 0,
        "bytes_captured": document["metadata"]["size_bytes"],
        "already_ingested": already_ingested,
    }



def ingest_manifest(
    store: ResearchStore,
    manifest_path: Path,
    *,
    fetcher=None,
    max_manifest_bytes: int = 256 * 1024,
    max_sources: int = 20,
) -> dict:
    """Capture a bounded, explicitly curated JSON source manifest.

    The complete manifest is validated before the first network request. Each
    URL is fetched independently; one failure does not discard successful
    captures. No LLM is called and every new source remains UNVERIFIED.
    """
    if not isinstance(store, ResearchStore):
        raise TypeError("store deve ser uma instância de ResearchStore")
    if (
        isinstance(max_manifest_bytes, bool)
        or not isinstance(max_manifest_bytes, int)
        or not 1 <= max_manifest_bytes <= 1024 * 1024
    ):
        raise ValueError("max_manifest_bytes deve estar entre 1 byte e 1 MiB")
    if (
        isinstance(max_sources, bool)
        or not isinstance(max_sources, int)
        or not 1 <= max_sources <= 20
    ):
        raise ValueError("max_sources deve estar entre 1 e 20")

    path = Path(manifest_path)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ValueError("não foi possível ler o manifesto de fontes") from exc
    if not raw or len(raw) > max_manifest_bytes:
        raise ValueError("manifesto vazio ou acima do limite de tamanho")
    try:
        manifest = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("manifesto deve ser JSON UTF-8 válido") from exc
    if not isinstance(manifest, dict) or set(manifest) != {
        "schema_version", "editorial_profile_id", "sources"
    }:
        raise ValueError("manifesto deve conter somente schema_version, editorial_profile_id e sources")
    if manifest["schema_version"] != 1 or isinstance(manifest["schema_version"], bool):
        raise ValueError("schema_version do manifesto deve ser 1")
    profile_id = manifest["editorial_profile_id"]
    if not isinstance(profile_id, str) or not profile_id.strip():
        raise ValueError("editorial_profile_id obrigatório no manifesto")
    load_profile(profile_id, require_active=True)

    entries = manifest["sources"]
    if (
        not isinstance(entries, list)
        or not 1 <= len(entries) <= max_sources
    ):
        raise ValueError(f"sources deve conter entre 1 e {max_sources} entradas")

    allowed_fields = {
        "source_key", "url", "title", "author", "organization", "published_at"
    }
    required_fields = {"source_key", "url", "title"}
    prepared = []
    seen_keys = set()
    seen_urls = set()
    for index, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict) or not required_fields.issubset(entry):
            raise ValueError(f"entrada {index} precisa de source_key, url e title")
        if set(entry) - allowed_fields:
            raise ValueError(f"entrada {index} contém campos não permitidos")
        key = entry["source_key"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Z0-9][A-Z0-9._-]{0,63}", key):
            raise ValueError(f"source_key inválida na entrada {index}")
        if key in seen_keys:
            raise ValueError(f"source_key duplicada: {key}")
        seen_keys.add(key)

        url = entry["url"]
        if not isinstance(url, str) or len(url) > 2048:
            raise ValueError(f"URL inválida na entrada {index}")
        parsed = urlsplit(url)
        if (
            parsed.scheme.lower() not in {"http", "https"}
            or not parsed.hostname
            or parsed.username
            or parsed.password
        ):
            raise ValueError(f"entrada {index} deve indicar URL HTTP(S) pública sem credenciais")
        normalized_url = url.split("#", 1)[0]
        if normalized_url in seen_urls:
            raise ValueError(f"URL duplicada no manifesto: {key}")
        seen_urls.add(normalized_url)

        title = entry["title"]
        if not isinstance(title, str) or not title.strip() or len(title) > 500:
            raise ValueError(f"title inválido na entrada {index}")
        metadata = {}
        for field, limit in (
            ("author", 300), ("organization", 300), ("published_at", 100)
        ):
            value = entry.get(field)
            if value is not None:
                if not isinstance(value, str) or len(value) > limit:
                    raise ValueError(f"{field} inválido na entrada {index}")
                metadata[field] = value
        prepared.append({
            "source_key": key,
            "url": url,
            "title": title,
            **metadata,
        })

    capture = fetcher or SafeWebFetcher()
    results = []
    failures = []
    for entry in prepared:
        try:
            result = ingest_url(
                store,
                entry["url"],
                entry["title"],
                editorial_profile_id=profile_id,
                author=entry.get("author"),
                organization=entry.get("organization"),
                published_at=entry.get("published_at"),
                fetcher=capture,
            )
            results.append({"source_key": entry["source_key"], **result})
        except Exception as exc:
            failures.append({
                "source_key": entry["source_key"],
                "url": entry["url"],
                "error_type": type(exc).__name__,
                "reason": (str(exc).strip() or type(exc).__name__)[:300],
                "stage": "fetch_or_ingest",
            })

    succeeded = len(results)
    failed = len(failures)
    status_value = (
        "PASS" if failed == 0 else ("PARTIAL" if succeeded else "BLOCKED")
    )
    return {
        "status": status_value,
        "editorial_profile_id": profile_id,
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "sources_attempted": len(prepared),
        "sources_ingested": succeeded,
        "sources_failed": failed,
        "results": results,
        "failures": failures,
        "llm_calls": 0,
        "human_review_required": True,
        "sources_remain_unverified": True,
    }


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
        result["source_reviews"] = conn.execute(
            "SELECT COUNT(*) FROM research_source_reviews"
        ).fetchone()[0] if _table_exists(conn, "research_source_reviews") else 0
        result["claim_reviews"] = conn.execute(
            "SELECT COUNT(*) FROM research_claim_reviews"
        ).fetchone()[0] if _table_exists(conn, "research_claim_reviews") else 0
        claim_ids = [
            row["claim_id"] for row in conn.execute(
                "SELECT claim_id FROM research_claims ORDER BY claim_id"
            ).fetchall()
        ]
        if _table_exists(conn, "research_claim_reviews"):
            from .claim_review import latest_claim_reviews
            latest_claims = latest_claim_reviews(store, claim_ids)
            result["claims_without_valid_human_review"] = sum(
                1 for claim_id in claim_ids
                if claim_id not in latest_claims
                or latest_claims[claim_id].get("decision") != "APPROVED"
            )
        else:
            result["claims_without_valid_human_review"] = len(claim_ids)
        result["sources_without_human_review"] = conn.execute(
            """
            SELECT COUNT(*)
            FROM research_source_scopes AS scope
            JOIN research_sources AS source ON source.source_id = scope.source_id
            WHERE NOT EXISTS (
                SELECT 1
                FROM research_source_reviews AS latest_review
                WHERE latest_review.source_id = scope.source_id
                  AND latest_review.reviewed_at = (
                      SELECT MAX(candidate.reviewed_at)
                      FROM research_source_reviews AS candidate
                      WHERE candidate.source_id = scope.source_id
                  )
                  AND latest_review.review_id = (
                      SELECT MAX(candidate.review_id)
                      FROM research_source_reviews AS candidate
                      WHERE candidate.source_id = scope.source_id
                        AND candidate.reviewed_at = latest_review.reviewed_at
                  )
                  AND latest_review.content_sha256 =
                      json_extract(source.record_json, '$.content_sha256')
            )
            """
        ).fetchone()[0] if _table_exists(conn, "research_source_reviews") else result.get("sources", 0)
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


def run_research(
    store: ResearchStore,
    llm,
    topic: str,
    *,
    editorial_profile_id: str = "biblr-biblical",
    max_queries: int = 6,
    results_per_query: int = 4,
    max_sources: int = 12,
    max_evidence_to_build: int = 12,
    max_claims: int = 24,
    max_assessments: int = 48,
    episode: str | None = None,
    search_provider=None,
    fetcher=None,
) -> dict:
    """Execute planning, web discovery, ingestion, extraction and assessment."""
    if isinstance(max_evidence_to_build, bool) or not isinstance(max_evidence_to_build, int) or not 1 <= max_evidence_to_build <= 100:
        raise ValueError("max_evidence_to_build deve estar entre 1 e 100")
    if isinstance(max_claims, bool) or not isinstance(max_claims, int) or not 1 <= max_claims <= 200:
        raise ValueError("max_claims deve estar entre 1 e 200")
    if isinstance(max_assessments, bool) or not isinstance(max_assessments, int) or not 1 <= max_assessments <= 500:
        raise ValueError("max_assessments deve estar entre 1 e 500")
    discovery = discover_web_sources(
        store,
        llm,
        topic,
        editorial_profile_id,
        max_queries=max_queries,
        results_per_query=results_per_query,
        max_sources=max_sources,
        episode=episode,
        search_provider=search_provider,
        fetcher=fetcher,
    )
    evidence_ids = discovery.get("evidence_ids", [])
    if not evidence_ids:
        return {
            "status": "BLOCKED",
            "execution_status": "BLOCKED",
            "editorial_release_status": "BLOCKED_NO_EVIDENCE",
            "release_eligible": False,
            "reason": "nenhuma evidência foi capturada; Knowledge Builder não executado",
            "discovery": discovery,
            "knowledge": None,
            "pending_human_review": True,
        }

    new_evidence_set = set(evidence_ids)
    ranked = store.search(
        topic,
        limit=min(100, max_evidence_to_build * 4),
        match="any",
        editorial_profile_id=editorial_profile_id,
    )
    ranked_new_ids = [
        item["evidence_id"] for item in ranked
        if item.get("evidence_id") in new_evidence_set
    ]
    selected_ids = list(dict.fromkeys(ranked_new_ids))[:max_evidence_to_build]
    selected_set = set(selected_ids)
    for evidence_id in evidence_ids:
        if len(selected_ids) >= max_evidence_to_build:
            break
        if evidence_id not in selected_set:
            selected_ids.append(evidence_id)
            selected_set.add(evidence_id)
    not_evaluated_ids = [item for item in evidence_ids if item not in selected_set]
    try:
        knowledge = KnowledgeBuilder(store, llm).extract_and_assess(
            selected_ids,
            episode=episode,
            editorial_profile_id=editorial_profile_id,
            max_claims=max_claims,
            max_assessments=max_assessments,
        )
    except KnowledgeBuilderError as exc:
        return {
            "status": "PARTIAL",
            "execution_status": "PARTIAL",
            "editorial_release_status": "BLOCKED_KNOWLEDGE_BUILD",
            "release_eligible": False,
            "reason": str(exc),
            "discovery": discovery,
            "evidence_ids_selected_for_build": selected_ids,
            "evidence_ids_not_evaluated": not_evaluated_ids,
            "knowledge": None,
            "pending_human_review": True,
        }

    direct_count = sum(
        1 for item in knowledge["assessments"]
        if item.get("support_status") == "DIRECT"
    )
    status = "PASS" if knowledge["claims"] and direct_count else "PARTIAL"
    if discovery.get("status") != "PASS" and status == "PASS":
        status = "PARTIAL"
    return {
        "status": status,
        "execution_status": status,
        "editorial_release_status": "BLOCKED_PENDING_HUMAN_REVIEW",
        "release_eligible": False,
        "reason": None if status == "PASS" else "pesquisa concluída parcialmente; revisar fontes, claims e avaliações",
        "editorial_profile_id": editorial_profile_id,
        "topic": topic,
        "discovery": discovery,
        "evidence_ids_selected_for_build": selected_ids,
        "evidence_ids_not_evaluated": not_evaluated_ids,
        "knowledge": {
            "claim_ids": [item["claim_id"] for item in knowledge["claims"]],
            "claims_created_or_reused": len(knowledge["claims"]),
            "citations_created_or_reused": len(knowledge["citations"]),
            "assessments_created_or_reused": len(knowledge["assessments"]),
            "direct_assessments": direct_count,
            "inserted": knowledge["inserted"],
        },
        "pending_human_review": True,
        "sources_remain_unverified": True,
    }

def review_queue(
    store: ResearchStore,
    *,
    editorial_profile_id: str = "biblr-biblical",
    limit: int = 100,
) -> dict:
    """Build a read-only human-review packet for unreviewed or stale records."""
    import json

    if not isinstance(editorial_profile_id, str) or not editorial_profile_id.strip():
        raise ValueError("editorial_profile_id inválido")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit deve estar entre 1 e 100")

    from .source_review import latest_source_reviews
    from .claim_review import latest_claim_reviews

    with store.state.conn() as conn:
        assessment_table_exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='research_claim_assessments'"
        ).fetchone() is not None
        source_rows = conn.execute(
            """
            SELECT source.source_id, source.record_json
            FROM research_sources AS source
            JOIN research_source_scopes AS scope ON scope.source_id = source.source_id
            WHERE scope.editorial_profile_id = ?
            ORDER BY source.source_id
            """,
            (editorial_profile_id,),
        ).fetchall()
        claim_rows = conn.execute(
            """
            SELECT claim_id, record_json FROM research_claims
            WHERE COALESCE(
                json_extract(record_json, '$.editorial_profile_id'),
                'biblr-biblical'
            ) = ?
            ORDER BY claim_id
            """,
            (editorial_profile_id,),
        ).fetchall()

    sources = [
        {"source_id": row["source_id"], **json.loads(row["record_json"])}
        for row in source_rows
    ]
    source_reviews = latest_source_reviews(store, [item["source_id"] for item in sources])
    source_items = []
    for source in sources:
        review = source_reviews.get(source["source_id"])
        decision = review.get("decision") if review else "UNREVIEWED"
        if decision == "VERIFIED":
            continue
        with store.state.conn() as conn:
            evidence_rows = conn.execute(
                """
                SELECT evidence_id, locator_type, locator_value, excerpt, excerpt_sha256
                FROM research_evidences WHERE source_id = ?
                ORDER BY evidence_id LIMIT 20
                """,
                (source["source_id"],),
            ).fetchall()
        source_items.append({
            "source_id": source["source_id"],
            "title": source.get("title"),
            "canonical_url": source.get("canonical_url"),
            "source_type": source.get("source_type"),
            "verification_status": source.get("verification_status"),
            "content_sha256": source.get("content_sha256"),
            "review_status": decision,
            "latest_review": review,
            "evidence_samples": [dict(item) for item in evidence_rows],
        })

    claims = [json.loads(row["record_json"]) for row in claim_rows]
    claim_reviews = latest_claim_reviews(store, [item["claim_id"] for item in claims])
    claim_items = []
    for claim in claims:
        review = claim_reviews.get(claim["claim_id"])
        decision = review.get("decision") if review else "UNREVIEWED"
        if decision == "APPROVED":
            continue
        with store.state.conn() as conn:
            assessment_select = (
                "assessment.record_json AS assessment_json"
                if assessment_table_exists else "NULL AS assessment_json"
            )
            assessment_join = (
                "LEFT JOIN research_claim_assessments AS assessment "
                "ON assessment.claim_id = citation.claim_id "
                "AND assessment.evidence_id = citation.evidence_id"
                if assessment_table_exists else ""
            )
            rows = conn.execute(
                f"""
                SELECT citation.record_json AS citation_json,
                       evidence.record_json AS evidence_json,
                       source.record_json AS source_json,
                       {assessment_select}
                FROM research_citations AS citation
                JOIN research_evidences AS evidence
                  ON evidence.evidence_id = citation.evidence_id
                 AND evidence.source_id = citation.source_id
                JOIN research_sources AS source ON source.source_id = citation.source_id
                JOIN research_source_scopes AS scope
                  ON scope.source_id = source.source_id
                 AND scope.editorial_profile_id = ?
                {assessment_join}
                WHERE citation.claim_id = ?
                ORDER BY citation.citation_id
                """,
                (editorial_profile_id, claim["claim_id"]),
            ).fetchall()
        support = []
        for row in rows:
            evidence = json.loads(row["evidence_json"])
            source = json.loads(row["source_json"])
            support.append({
                "citation": json.loads(row["citation_json"]),
                "evidence": evidence,
                "source": {
                    "source_id": source.get("source_id"),
                    "title": source.get("title"),
                    "canonical_url": source.get("canonical_url"),
                    "content_sha256": source.get("content_sha256"),
                },
                "assessment": json.loads(row["assessment_json"]) if row["assessment_json"] else None,
            })
        claim_items.append({
            "claim_id": claim["claim_id"],
            "text": claim.get("text"),
            "claim_type": claim.get("claim_type"),
            "review_status": decision,
            "latest_review": review,
            "supporting_records": support,
        })

    source_items = source_items[:limit]
    claim_items = claim_items[:limit]
    return {
        "editorial_profile_id": editorial_profile_id,
        "read_only": True,
        "source_review_queue": source_items,
        "claim_review_queue": claim_items,
        "counts": {
            "sources_pending_or_stale": len(source_items),
            "claims_pending_or_stale": len(claim_items),
        },
        "note": "Este pacote não aprova fontes ou afirmações. Decisões devem ser registradas separadamente nos ledgers append-only.",
    }
