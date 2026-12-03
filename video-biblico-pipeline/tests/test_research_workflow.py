
from pathlib import Path

from vbp.state import State
from vbp.research_store import ResearchStore
from vbp.research_workflow import ingest_local_document


def make_workspace(tmp_path):
    root = tmp_path / "research-input"
    root.mkdir()

    document = root / "historia.txt"
    document.write_text(
        "A preservação da memória histórica exige documentação.\n\n"
        "As fontes documentais permitem verificar acontecimentos.\n\n"
        "A pesquisa histórica deve identificar suas evidências.",
        encoding="utf-8",
    )

    store = ResearchStore(
        State(tmp_path / "research.sqlite3")
    )

    return root, document, store


def test_workflow_ingests_and_persists_document(tmp_path):
    root, document, store = make_workspace(tmp_path)

    result = ingest_local_document(
        store,
        root,
        "historia.txt",
    )

    assert result["source_id"].startswith("src-")
    assert result["evidence_count"] >= 1
    assert result["already_ingested"] is False

    counts = store.counts()

    assert counts["sources"] == 1
    assert counts["evidences"] == result["evidence_count"]
    assert counts["claims"] == 0
    assert counts["citations"] == 0

    assert store.get_source(result["source_id"]) is not None

    for evidence_id in result["evidence_ids"]:
        assert store.get_evidence(evidence_id) is not None


def test_workflow_reprocessing_does_not_duplicate_records(tmp_path):
    root, document, store = make_workspace(tmp_path)

    first = ingest_local_document(
        store,
        root,
        "historia.txt",
        accessed_at="2026-12-02T10:00:00+00:00",
    )

    second = ingest_local_document(
        store,
        root,
        "historia.txt",
    )

    assert first["source_id"] == second["source_id"]
    assert first["evidence_ids"] == second["evidence_ids"]
    assert second["already_ingested"] is True

    assert store.counts() == {
        "sources": 1,
        "evidences": first["evidence_count"],
        "claims": 0,
        "citations": 0,
    }

    original = store.get_source(first["source_id"])

    assert original["accessed_at"] == "2026-12-02T10:00:00+00:00"


def test_workflow_changed_content_creates_new_source(tmp_path):
    root, document, store = make_workspace(tmp_path)

    first = ingest_local_document(
        store,
        root,
        "historia.txt",
    )

    document.write_text(
        "O conteúdo documental foi atualizado com novas informações.",
        encoding="utf-8",
    )

    second = ingest_local_document(
        store,
        root,
        "historia.txt",
    )

    assert first["source_id"] != second["source_id"]
    assert first["content_sha256"] != second["content_sha256"]

    assert store.get_source(first["source_id"]) is not None
    assert store.get_source(second["source_id"]) is not None

    assert store.counts()["sources"] == 2


def test_workflow_rejects_invalid_chunk_configuration(tmp_path):
    root, document, store = make_workspace(tmp_path)

    try:
        ingest_local_document(
            store,
            root,
            "historia.txt",
            max_chars=100,
            overlap_chars=100,
        )
    except ValueError:
        pass
    else:
        raise AssertionError("Configuração inválida deveria ser rejeitada")

    assert store.counts() == {
        "sources": 0,
        "evidences": 0,
        "claims": 0,
        "citations": 0,
    }


def test_workflow_rejects_document_outside_authorized_root(tmp_path):
    root, document, store = make_workspace(tmp_path)

    outside = tmp_path / "outside.txt"
    outside.write_text("Documento externo.", encoding="utf-8")

    try:
        ingest_local_document(
            store,
            root,
            str(outside),
        )
    except ValueError:
        pass
    else:
        raise AssertionError("Documento externo deveria ser rejeitado")

    assert store.counts()["sources"] == 0
    assert store.counts()["evidences"] == 0


def test_workflow_rechunking_does_not_leave_obsolete_evidence(tmp_path):
    root, document, store = make_workspace(tmp_path)

    first = ingest_local_document(
        store,
        root,
        "historia.txt",
        max_chars=1200,
        overlap_chars=120,
    )

    second = ingest_local_document(
        store,
        root,
        "historia.txt",
        max_chars=45,
        overlap_chars=5,
    )

    assert first["source_id"] == second["source_id"]

    with store.state.conn() as conn:
        persisted_ids = {
            row["evidence_id"]
            for row in conn.execute(
                """
                SELECT evidence_id
                FROM research_evidences
                WHERE source_id = ?
                """,
                (second["source_id"],),
            )
        }

    assert persisted_ids == set(second["evidence_ids"])
