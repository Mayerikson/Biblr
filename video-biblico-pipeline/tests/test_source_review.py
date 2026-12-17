import pytest

from vbp.research_store import ResearchStore
from vbp.source_review import (
    SourceReviewError,
    latest_source_reviews,
    record_source_review,
    source_review_status,
)
from vbp.state import State
from vbp.research_workflow import ingest_local_document


def make_store_with_source(tmp_path):
    root = tmp_path / "sources"
    root.mkdir()
    (root / "source.md").write_text(
        "Primary archive catalogue and preservation records.",
        encoding="utf-8",
    )
    store = ResearchStore(State(tmp_path / "source-review.sqlite3"))
    result = ingest_local_document(store, root, "source.md")
    return store, result["source_id"]


def test_source_review_is_explicit_and_bound_to_content_hash(tmp_path):
    store, source_id = make_store_with_source(tmp_path)

    review = record_source_review(
        store,
        source_id,
        reviewer="editor-01",
        decision="VERIFIED",
        rationale="Institutional catalogue checked against the original record.",
    )

    assert review["decision"] == "VERIFIED"
    assert review["reviewer"] == "editor-01"
    assert review["content_sha256"]
    assert review["editorial_profile_id"] == "biblr-biblical"
    assert latest_source_reviews(store, [source_id])[source_id] == review
    # The ingestion record remains unchanged; a review does not rewrite it.
    assert store.get_source(source_id)["verification_status"] == "UNVERIFIED"


def test_latest_source_review_wins_without_overwriting_history(tmp_path):
    store, source_id = make_store_with_source(tmp_path)
    first = record_source_review(
        store, source_id, reviewer="editor-01",
        decision="REVIEW_REQUIRED", rationale="Need independent corroboration.",
    )
    second = record_source_review(
        store, source_id, reviewer="editor-02",
        decision="VERIFIED", rationale="Independent primary record corroborated.",
    )

    latest = latest_source_reviews(store, [source_id])[source_id]
    assert latest["review_id"] == second["review_id"]
    assert latest["review_id"] != first["review_id"]
    with store.state.conn() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM research_source_reviews WHERE source_id = ?",
            (source_id,),
        ).fetchone()[0]
    assert count == 2


@pytest.mark.parametrize("decision", ["VERIFIED", "REJECTED", "REVIEW_REQUIRED", "INACCESSIBLE"])
def test_supported_source_review_decisions(tmp_path, decision):
    store, source_id = make_store_with_source(tmp_path)
    result = record_source_review(
        store, source_id, reviewer="reviewer",
        decision=decision, rationale="Decision grounded in manual inspection.",
    )
    assert result["decision"] == decision


def test_source_review_rejects_invalid_or_missing_attestation(tmp_path):
    store, source_id = make_store_with_source(tmp_path)
    with pytest.raises(SourceReviewError, match="revisor"):
        record_source_review(
            store, source_id, reviewer=" ", decision="VERIFIED",
            rationale="Inspected.",
        )
    with pytest.raises(SourceReviewError, match="decisão"):
        record_source_review(
            store, source_id, reviewer="reviewer", decision="AUTO_VERIFIED",
            rationale="Inspected.",
        )
    with pytest.raises(SourceReviewError, match="justificar"):
        record_source_review(
            store, source_id, reviewer="reviewer", decision="VERIFIED",
            rationale=" ",
        )
    with pytest.raises(SourceReviewError, match="inexistente"):
        record_source_review(
            store, "src-does-not-exist", reviewer="reviewer",
            decision="VERIFIED", rationale="Inspected.",
        )


def test_source_review_ledger_is_append_only(tmp_path):
    store, source_id = make_store_with_source(tmp_path)
    review = record_source_review(
        store, source_id, reviewer="reviewer",
        decision="VERIFIED", rationale="Primary source checked.",
    )
    with pytest.raises(Exception, match="append-only"):
        with store.state.conn() as conn:
            conn.execute(
                "UPDATE research_source_reviews SET rationale = ? WHERE review_id = ?",
                ("tampered", review["review_id"]),
            )
    with pytest.raises(Exception, match="append-only"):
        with store.state.conn() as conn:
            conn.execute(
                "DELETE FROM research_source_reviews WHERE review_id = ?",
                (review["review_id"],),
            )



def test_cli_records_source_review_without_network_or_llm(tmp_path, monkeypatch, capsys):
    from types import SimpleNamespace
    from vbp import cli

    root = tmp_path / "cli-sources"
    root.mkdir()
    (root / "source.md").write_text("Primary archive catalogue.", encoding="utf-8")
    store = ResearchStore(State(tmp_path / "estado.sqlite3"))
    source_id = ingest_local_document(store, root, "source.md")["source_id"]
    # Use the same SQLite workspace through the normal CLI state factory.
    monkeypatch.setattr(
        cli,
        "load_config",
        lambda _path: SimpleNamespace(workspace=tmp_path),
    )
    result = cli.main([
        "--config", str(tmp_path / "pipeline.toml"),
        "research", "review-source",
        "--source-id", source_id,
        "--reviewer", "editor-03",
        "--decision", "VERIFIED",
        "--rationale", "Original catalogue and issuing institution checked.",
    ])
    output = capsys.readouterr().out
    assert result == 0
    assert '"decision": "VERIFIED"' in output
    assert '"reviewer": "editor-03"' in output
    assert store.get_source(source_id)["verification_status"] == "UNVERIFIED"



def test_research_status_reports_review_coverage(tmp_path):
    from vbp.research_cli import status

    store, source_id = make_store_with_source(tmp_path)
    before = status(store)
    assert before["sources_without_human_review"] == 1
    assert before["source_reviews"] == 0

    record_source_review(
        store, source_id, reviewer="reviewer",
        decision="VERIFIED", rationale="Source identity and provenance checked.",
    )
    after = status(store)
    assert after["sources_without_human_review"] == 0
    assert after["source_reviews"] == 1



def test_source_review_becomes_stale_when_content_hash_changes(tmp_path):
    import json

    store, source_id = make_store_with_source(tmp_path)
    review = record_source_review(
        store, source_id, reviewer="reviewer",
        decision="VERIFIED", rationale="Original source content checked.",
    )
    with store.state.conn() as conn:
        row = conn.execute(
            "SELECT record_json FROM research_sources WHERE source_id = ?",
            (source_id,),
        ).fetchone()
        source = json.loads(row["record_json"])
        source["content_sha256"] = "0" * 64
        conn.execute(
            "UPDATE research_sources SET record_json = ? WHERE source_id = ?",
            (json.dumps(source), source_id),
        )
    latest = latest_source_reviews(store, [source_id])[source_id]
    assert latest["review_id"] == review["review_id"]
    assert latest["reviewed_decision"] == "VERIFIED"
    assert latest["decision"] == "STALE_REVIEW"
    from vbp.research_cli import status
    assert status(store)["sources_without_human_review"] == 1



def test_source_review_status_distinguishes_unreviewed_and_reviewed(tmp_path):
    store, source_id = make_store_with_source(tmp_path)
    assert source_review_status(store, source_id)["review_status"] == "UNREVIEWED"
    record_source_review(
        store, source_id, reviewer="reviewer",
        decision="REVIEW_REQUIRED", rationale="Need a second independent source.",
    )
    status = source_review_status(store, source_id)
    assert status["review_status"] == "REVIEW_REQUIRED"
    assert status["review"]["reviewer"] == "reviewer"


def test_cli_can_inspect_source_review_status(tmp_path, monkeypatch, capsys):
    from types import SimpleNamespace
    from vbp import cli

    root = tmp_path / "cli-status-sources"
    root.mkdir()
    (root / "source.md").write_text("Primary archive catalogue.", encoding="utf-8")
    store = ResearchStore(State(tmp_path / "estado.sqlite3"))
    source_id = ingest_local_document(store, root, "source.md")["source_id"]
    monkeypatch.setattr(
        cli, "load_config", lambda _path: SimpleNamespace(workspace=tmp_path)
    )
    assert cli.main([
        "--config", str(tmp_path / "pipeline.toml"),
        "research", "review-source",
        "--source-id", source_id,
        "--reviewer", "editor-04",
        "--decision", "VERIFIED",
        "--rationale", "Institutional provenance checked.",
    ]) == 0
    capsys.readouterr()
    assert cli.main([
        "--config", str(tmp_path / "pipeline.toml"),
        "research", "review-status",
        "--source-id", source_id,
    ]) == 0
    output = capsys.readouterr().out
    assert '"review_status": "VERIFIED"' in output



def test_source_review_requires_content_sha256(tmp_path):
    import json

    store, source_id = make_store_with_source(tmp_path)
    with store.state.conn() as conn:
        row = conn.execute(
            "SELECT record_json FROM research_sources WHERE source_id = ?",
            (source_id,),
        ).fetchone()
        source = json.loads(row["record_json"])
        source.pop("content_sha256", None)
        conn.execute(
            "UPDATE research_sources SET record_json = ? WHERE source_id = ?",
            (json.dumps(source), source_id),
        )
    with pytest.raises(SourceReviewError, match="SHA-256"):
        record_source_review(
            store, source_id, reviewer="reviewer",
            decision="VERIFIED", rationale="Cannot verify without content identity.",
        )
