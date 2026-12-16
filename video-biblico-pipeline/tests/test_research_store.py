
import hashlib

import pytest

from vbp.state import State
from vbp.research_store import ResearchStore, ResearchStoreError


def make_bundle():
    excerpt = "A preservação histórica exige documentação das fontes."

    source = {
        "schema_version": "biblr.source.v1",
        "source_id": "src-test-001",
        "title": "Documento histórico",
        "source_type": "OFFICIAL_DOCUMENT",
        "accessed_at": "2026-12-02T10:00:00+00:00",
        "verification_status": "VERIFIED",
        "author": "Instituição de teste",
        "notes": "Fonte criada exclusivamente para testes.",
    }

    evidence = {
        "schema_version": "biblr.evidence.v1",
        "evidence_id": "ev-test-001",
        "source_id": "src-test-001",
        "locator": {
            "type": "PAGE",
            "value": "12",
        },
        "excerpt": excerpt,
        "excerpt_sha256": hashlib.sha256(
            excerpt.encode("utf-8")
        ).hexdigest(),
        "captured_at": "2026-12-02T10:00:00+00:00",
    }

    claim = {
        "schema_version": "biblr.claim.v1",
        "claim_id": "claim-test-001",
        "text": "A documentação preserva a memória histórica.",
        "claim_type": "FACT",
        "notes": "Afirmação de teste.",
    }

    citation = {
        "schema_version": "biblr.citation.v1",
        "citation_id": "citation-test-001",
        "claim_id": "claim-test-001",
        "evidence_id": "ev-test-001",
        "source_id": "src-test-001",
    }

    return [source], [evidence], [claim], [citation]


def make_store(tmp_path):
    state = State(tmp_path / "research.sqlite3")
    return ResearchStore(state)


def test_save_and_count_records(tmp_path):
    store = make_store(tmp_path)
    bundle = make_bundle()

    result = store.save_bundle(*bundle)

    assert result == {
        "sources": 1,
        "evidences": 1,
        "claims": 1,
        "citations": 1,
    }

    assert store.counts() == result


def test_save_bundle_is_idempotent(tmp_path):
    store = make_store(tmp_path)
    bundle = make_bundle()

    store.save_bundle(*bundle)
    store.save_bundle(*bundle)

    assert store.counts() == {
        "sources": 1,
        "evidences": 1,
        "claims": 1,
        "citations": 1,
    }


def test_records_survive_database_reopening(tmp_path):
    db_path = tmp_path / "research.sqlite3"

    first = ResearchStore(State(db_path))
    bundle = make_bundle()
    first.save_bundle(*bundle)

    second = ResearchStore(State(db_path))

    assert second.get_source("src-test-001") == bundle[0][0]
    assert second.get_evidence("ev-test-001") == bundle[1][0]
    assert second.get_claim("claim-test-001") == bundle[2][0]
    assert second.get_citation("citation-test-001") == bundle[3][0]




def test_fts5_search_returns_original_evidence(tmp_path):
    store = make_store(tmp_path)
    store.save_bundle(*make_bundle())

    results = store.search("preservação histórica")

    assert len(results) == 1
    assert results[0]["evidence_id"] == "ev-test-001"
    assert results[0]["source_id"] == "src-test-001"
    assert results[0]["locator_type"] == "PAGE"
    assert results[0]["locator_value"] == "12"
    assert "documentação" in results[0]["excerpt"]


def test_fts5_index_updates_when_evidence_changes(tmp_path):
    store = make_store(tmp_path)
    bundle = make_bundle()

    sources, evidences, claims, citations = bundle

    # Este teste verifica somente a atualização do índice FTS5.
    # Não deve criar citações, pois evidências citadas são imutáveis.
    store.save_bundle(
        sources,
        evidences,
        claims,
        [],
    )

    new_excerpt = "A documentação científica exige revisão independente."

    updated_evidence = {
        **evidences[0],
        "excerpt": new_excerpt,
        "excerpt_sha256": hashlib.sha256(
            new_excerpt.encode("utf-8")
        ).hexdigest(),
    }

    store.save_bundle(
        sources,
        [updated_evidence],
        claims,
        [],
    )

    assert store.search("preservação histórica") == []

    results = store.search("documentação científica")

    assert len(results) == 1
    assert results[0]["excerpt"] == new_excerpt


def test_search_can_filter_by_source(tmp_path):
    store = make_store(tmp_path)
    store.save_bundle(*make_bundle())

    assert len(
        store.search("documentação", source_id="src-test-001")
    ) == 1

    assert store.search(
        "documentação",
        source_id="src-inexistente",
    ) == []


def test_invalid_bundle_does_not_write_records(tmp_path):
    store = make_store(tmp_path)
    sources, evidences, claims, citations = make_bundle()

    citations[0]["source_id"] = "src-inexistente"

    with pytest.raises(ValueError):
        store.save_bundle(
            sources,
            evidences,
            claims,
            citations,
        )

    assert store.counts() == {
        "sources": 0,
        "evidences": 0,
        "claims": 0,
        "citations": 0,
    }


@pytest.mark.parametrize(
    "query",
    ["", "   ", "!!!"],
)
def test_search_rejects_empty_or_invalid_queries(tmp_path, query):
    store = make_store(tmp_path)

    with pytest.raises(ResearchStoreError):
        store.search(query)


def test_search_rejects_invalid_limit(tmp_path):
    store = make_store(tmp_path)

    with pytest.raises(ResearchStoreError):
        store.search("documentação", limit=101)


def test_foreign_keys_are_enabled_for_research_store(tmp_path):
    store = make_store(tmp_path)

    with store.state.conn() as conn:
        assert conn.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0] == 1


def test_failed_bundle_rolls_back_all_records(tmp_path):
    store = make_store(tmp_path)
    bundle = make_bundle()

    with store.state.conn() as conn:
        conn.execute("""
            CREATE TRIGGER reject_research_evidence
            BEFORE INSERT ON research_evidences
            BEGIN
                SELECT RAISE(ABORT, 'simulated storage failure');
            END
        """)

    with pytest.raises(Exception, match="simulated storage failure"):
        store.save_bundle(*bundle)

    assert store.counts() == {
        "sources": 0,
        "evidences": 0,
        "claims": 0,
        "citations": 0,
    }


def test_foreign_key_rejects_orphan_evidence(tmp_path):
    store = make_store(tmp_path)

    with pytest.raises(Exception):
        with store.state.conn() as conn:
            conn.execute(
                """
                INSERT INTO research_evidences(
                    evidence_id, schema_version, source_id,
                    locator_type, locator_value, excerpt,
                    excerpt_sha256, captured_at, record_json,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "ev-orphan",
                    "biblr.evidence.v1",
                    "src-missing",
                    "PAGE",
                    "1",
                    "Texto de teste",
                    "0" * 64,
                    None,
                    "{}",
                    "2026-12-02T00:00:00+00:00",
                    "2026-12-02T00:00:00+00:00",
                ),
            )

    assert store.counts()["evidences"] == 0



def test_fts5_index_removes_deleted_evidence(tmp_path):
    store = make_store(tmp_path)
    store.save_bundle(*make_bundle())

    with store.state.conn() as conn:
        # Primeiro remove a referência à evidência.
        conn.execute(
            "DELETE FROM research_citations WHERE citation_id = ?",
            ("citation-test-001",),
        )

        # Depois remove a evidência.
        conn.execute(
            "DELETE FROM research_evidences WHERE evidence_id = ?",
            ("ev-test-001",),
        )

    assert store.search("preservação histórica") == []
    assert store.counts()["evidences"] == 0
    assert store.counts()["citations"] == 0


def test_save_bundle_cannot_modify_cited_claim(tmp_path):
    store = make_store(tmp_path)
    sources, evidences, claims, citations = make_bundle()
    store.save_bundle(sources, evidences, claims, citations)

    changed_claim = {
        **claims[0],
        "text": "Afirmação histórica modificada."
    }

    with pytest.raises(ResearchStoreError):
        store.save_bundle(
            sources, evidences, [changed_claim], citations
        )

    assert store.get_claim(claims[0]["claim_id"]) == claims[0]


def test_save_bundle_cannot_modify_cited_evidence(tmp_path):
    store = make_store(tmp_path)
    sources, evidences, claims, citations = make_bundle()
    store.save_bundle(sources, evidences, claims, citations)

    new_excerpt = "Trecho documental completamente alterado."

    changed_evidence = {
        **evidences[0],
        "excerpt": new_excerpt,
        "excerpt_sha256": hashlib.sha256(
            new_excerpt.encode("utf-8")
        ).hexdigest(),
    }

    with pytest.raises(ResearchStoreError):
        store.save_bundle(
            sources, [changed_evidence], claims, citations
        )

    assert store.get_evidence(
        evidences[0]["evidence_id"]
    ) == evidences[0]


def test_save_bundle_cannot_replace_existing_citation(tmp_path):
    store = make_store(tmp_path)
    sources, evidences, claims, citations = make_bundle()
    store.save_bundle(sources, evidences, claims, citations)

    second_claim = {
        "schema_version": "biblr.claim.v1",
        "claim_id": "claim-test-002",
        "text": "Outra afirmação histórica.",
        "claim_type": "FACT",
    }

    changed_citation = {
        **citations[0],
        "claim_id": second_claim["claim_id"],
    }

    with pytest.raises(ResearchStoreError):
        store.save_bundle(
            sources,
            evidences,
            [*claims, second_claim],
            [changed_citation],
        )

    assert store.get_citation(
        citations[0]["citation_id"]
    ) == citations[0]


def test_search_is_scoped_by_editorial_profile(tmp_path):
    store = make_store(tmp_path)
    biblical = make_bundle()
    history = make_bundle()

    history[0][0]["source_id"] = "src-history-001"
    history[0][0]["editorial_profile_id"] = "biblr-history"
    history[1][0]["source_id"] = "src-history-001"
    history[1][0]["evidence_id"] = "ev-history-001"
    history[2][0]["claim_id"] = "claim-history-001"
    history[3][0]["citation_id"] = "citation-history-001"
    history[3][0]["claim_id"] = "claim-history-001"
    history[3][0]["evidence_id"] = "ev-history-001"
    history[3][0]["source_id"] = "src-history-001"

    store.save_bundle(*biblical)
    store.save_bundle(*history)

    assert len(store.search(
        "preservação histórica",
        editorial_profile_id="biblr-biblical",
    )) == 1
    assert len(store.search(
        "preservação histórica",
        editorial_profile_id="biblr-history",
    )) == 1
    assert len(store.search("preservação histórica")) == 2


def test_source_cannot_be_reassigned_to_another_editorial_profile(tmp_path):
    store = make_store(tmp_path)
    bundle = make_bundle()
    store.save_bundle(*bundle)

    reassigned = make_bundle()
    reassigned[0][0]["editorial_profile_id"] = "biblr-history"
    with pytest.raises(ResearchStoreError, match="não pode migrar"):
        store.save_bundle(*reassigned)

    assert store.get_source("src-test-001").get("editorial_profile_id") is None
    assert len(store.search(
        "preservação histórica",
        editorial_profile_id="biblr-biblical",
    )) == 1
