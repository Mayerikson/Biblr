import json

import pytest

from vbp.knowledge_builder import KnowledgeBuilder
from vbp.claim_review import (
    ClaimReviewError,
    claim_review_status,
    latest_claim_reviews,
    record_claim_review,
)
from vbp.research_store import ResearchStore
from vbp.research_workflow import ingest_local_document
from vbp.state import State


class FakeLLM:
    def __init__(self, responses):
        self.responses = list(responses)

    def json(self, prompt, **kwargs):
        return self.responses.pop(0)


def make_claim(tmp_path):
    root = tmp_path / "claim-sources"
    root.mkdir()
    (root / "source.md").write_text(
        "# Catálogo\n\nO arquivo institucional registra a preservação do documento.\n",
        encoding="utf-8",
    )
    store = ResearchStore(State(tmp_path / "claim-review.sqlite3"))
    ingest_local_document(store, root, "source.md")
    evidence = store.search("preservação documento", limit=1)[0]
    llm = FakeLLM([
        {"claims": [{
            "text": "O arquivo institucional registra a preservação do documento.",
            "claim_type": "FACT",
            "evidence_ids": [evidence["evidence_id"]],
        }]},
        {"support_status": "DIRECT", "reasoning": "O trecho afirma diretamente a informação."},
    ])
    built = KnowledgeBuilder(store, llm).extract_and_assess([evidence["evidence_id"]])
    return store, built["claims"][0]["claim_id"], evidence["source_id"]


def test_claim_review_is_append_only_and_bound_to_evidence(tmp_path):
    store, claim_id, _ = make_claim(tmp_path)
    first = record_claim_review(
        store, claim_id, reviewer="editor-01",
        decision="REVISION_REQUIRED", rationale="A redação precisa preservar o contexto.",
    )
    second = record_claim_review(
        store, claim_id, reviewer="editor-02",
        decision="APPROVED", rationale="Afirmação conferida no trecho original.",
    )
    latest = latest_claim_reviews(store, [claim_id])[claim_id]
    assert latest["review_id"] == second["review_id"]
    assert latest["review_id"] != first["review_id"]
    assert claim_review_status(store, claim_id)["review_status"] == "APPROVED"
    with store.state.conn() as conn:
        assert conn.execute(
            "SELECT COUNT(*) FROM research_claim_reviews WHERE claim_id = ?",
            (claim_id,),
        ).fetchone()[0] == 2
        with pytest.raises(Exception, match="append-only"):
            conn.execute(
                "DELETE FROM research_claim_reviews WHERE review_id = ?",
                (second["review_id"],),
            )


@pytest.mark.parametrize("decision", ["APPROVED", "REJECTED", "REVISION_REQUIRED"])
def test_claim_review_supported_decisions(tmp_path, decision):
    store, claim_id, _ = make_claim(tmp_path)
    assert record_claim_review(
        store, claim_id, reviewer="editor",
        decision=decision, rationale="Revisão editorial documentada.",
    )["decision"] == decision


def test_claim_review_rejects_invalid_attestation_and_unknown_claim(tmp_path):
    store, claim_id, _ = make_claim(tmp_path)
    with pytest.raises(ClaimReviewError, match="revisor"):
        record_claim_review(
            store, claim_id, reviewer=" ", decision="APPROVED", rationale="Conferido.",
        )
    with pytest.raises(ClaimReviewError, match="decisão"):
        record_claim_review(
            store, claim_id, reviewer="editor", decision="AUTO_APPROVED", rationale="Conferido.",
        )
    with pytest.raises(ClaimReviewError, match="justificar"):
        record_claim_review(
            store, claim_id, reviewer="editor", decision="APPROVED", rationale=" ",
        )
    with pytest.raises(ClaimReviewError, match="inexistente"):
        record_claim_review(
            store, "claim-does-not-exist", reviewer="editor",
            decision="APPROVED", rationale="Conferido.",
        )


def test_claim_review_becomes_stale_when_evidence_or_source_changes(tmp_path):
    store, claim_id, source_id = make_claim(tmp_path)
    review = record_claim_review(
        store, claim_id, reviewer="editor",
        decision="APPROVED", rationale="Afirmação e evidência conferidas.",
    )
    with store.state.conn() as conn:
        row = conn.execute(
            "SELECT record_json FROM research_sources WHERE source_id = ?",
            (source_id,),
        ).fetchone()
        source = json.loads(row["record_json"])
        source["content_sha256"] = "f" * 64
        conn.execute(
            "UPDATE research_sources SET record_json = ? WHERE source_id = ?",
            (json.dumps(source), source_id),
        )
    latest = latest_claim_reviews(store, [claim_id])[claim_id]
    assert latest["review_id"] == review["review_id"]
    assert latest["reviewed_decision"] == "APPROVED"
    assert latest["decision"] == "STALE_REVIEW"
    assert claim_review_status(store, claim_id)["review_status"] == "STALE_REVIEW"


def test_claim_review_cli_records_and_reads_decision(tmp_path, monkeypatch, capsys):
    from types import SimpleNamespace
    from vbp import cli

    root = tmp_path / "cli-claim-sources"
    root.mkdir()
    (root / "source.md").write_text("A fonte institucional registra o documento.", encoding="utf-8")
    store = ResearchStore(State(tmp_path / "estado.sqlite3"))
    ingest_local_document(store, root, "source.md")
    evidence = store.search("fonte institucional", limit=1)[0]
    llm = FakeLLM([
        {"claims": [{
            "text": "A fonte institucional registra o documento.",
            "claim_type": "FACT",
            "evidence_ids": [evidence["evidence_id"]],
        }]},
        {"support_status": "DIRECT", "reasoning": "O trecho declara a informação."},
    ])
    claim_id = KnowledgeBuilder(store, llm).extract_and_assess([evidence["evidence_id"]])["claims"][0]["claim_id"]
    monkeypatch.setattr(
        cli, "load_config", lambda _path: SimpleNamespace(workspace=tmp_path)
    )
    assert cli.main([
        "--config", str(tmp_path / "pipeline.toml"),
        "research", "review-claim",
        "--claim-id", claim_id,
        "--reviewer", "editor-cli",
        "--decision", "APPROVED",
        "--rationale", "Texto e evidência conferidos.",
    ]) == 0
    capsys.readouterr()
    assert cli.main([
        "--config", str(tmp_path / "pipeline.toml"),
        "research", "claim-status", "--claim-id", claim_id,
    ]) == 0
    assert '"review_status": "APPROVED"' in capsys.readouterr().out



def test_research_status_reports_claim_review_coverage(tmp_path):
    from vbp.research_cli import status

    store, claim_id, _ = make_claim(tmp_path)
    before = status(store)
    assert before["claim_reviews"] == 0
    assert before["claims_without_valid_human_review"] == 1
    record_claim_review(
        store, claim_id, reviewer="editor",
        decision="APPROVED", rationale="Afirmação revisada.",
    )
    after = status(store)
    assert after["claim_reviews"] == 1
    assert after["claims_without_valid_human_review"] == 0



def test_claim_review_becomes_stale_when_support_assessment_changes(tmp_path):
    store, claim_id, _ = make_claim(tmp_path)
    review = record_claim_review(
        store, claim_id, reviewer="editor",
        decision="APPROVED", rationale="Claim and evidence reviewed.",
    )
    with store.state.conn() as conn:
        row = conn.execute(
            "SELECT * FROM research_claim_assessments WHERE claim_id = ?",
            (claim_id,),
        ).fetchone()
        record = json.loads(row["record_json"])
        record["assessment_id"] = record["assessment_id"] + "-new"
        record["reasoning"] = "Reassessment added after editorial approval."
        record["assessed_at"] = "2026-12-17T12:00:00Z"
        conn.execute(
            """
            INSERT INTO research_claim_assessments(
                assessment_id, schema_version, claim_id, evidence_id, source_id,
                support_status, reasoning, review_status, model_provider,
                model_version, assessed_at, record_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["assessment_id"], record["schema_version"], record["claim_id"],
                record["evidence_id"], record["source_id"], record["support_status"],
                record["reasoning"], record["review_status"], record.get("model_provider"),
                record.get("model_version"), record["assessed_at"],
                json.dumps(record, ensure_ascii=False, sort_keys=True),
            ),
        )
    latest = latest_claim_reviews(store, [claim_id])[claim_id]
    assert latest["review_id"] == review["review_id"]
    assert latest["reviewed_decision"] == "APPROVED"
    assert latest["decision"] == "STALE_REVIEW"



def test_legacy_claim_review_infers_profile_from_single_source_scope(tmp_path):
    store, claim_id, _ = make_claim(tmp_path)
    with store.state.conn() as conn:
        row = conn.execute(
            "SELECT record_json FROM research_claims WHERE claim_id = ?",
            (claim_id,),
        ).fetchone()
        claim = json.loads(row["record_json"])
        claim.pop("editorial_profile_id", None)
        conn.execute(
            "UPDATE research_claims SET record_json = ? WHERE claim_id = ?",
            (json.dumps(claim, ensure_ascii=False, sort_keys=True), claim_id),
        )

    status = claim_review_status(store, claim_id)
    assert status["editorial_profile_id"] == "biblr-biblical"
    assert status["review_status"] == "UNREVIEWED"


def test_claim_review_rejects_explicit_profile_mismatch(tmp_path):
    store, claim_id, _ = make_claim(tmp_path)
    with store.state.conn() as conn:
        row = conn.execute(
            "SELECT record_json FROM research_claims WHERE claim_id = ?",
            (claim_id,),
        ).fetchone()
        claim = json.loads(row["record_json"])
        claim["editorial_profile_id"] = "biblr-history"
        conn.execute(
            "UPDATE research_claims SET record_json = ? WHERE claim_id = ?",
            (json.dumps(claim, ensure_ascii=False, sort_keys=True), claim_id),
        )

    with pytest.raises(ClaimReviewError, match="diverge"):
        claim_review_status(store, claim_id)


def test_legacy_claim_review_becomes_stale_when_source_scope_profile_changes(tmp_path):
    store, claim_id, source_id = make_claim(tmp_path)
    with store.state.conn() as conn:
        row = conn.execute(
            "SELECT record_json FROM research_claims WHERE claim_id = ?",
            (claim_id,),
        ).fetchone()
        claim = json.loads(row["record_json"])
        claim.pop("editorial_profile_id", None)
        conn.execute(
            "UPDATE research_claims SET record_json = ? WHERE claim_id = ?",
            (json.dumps(claim, ensure_ascii=False, sort_keys=True), claim_id),
        )

    review = record_claim_review(
        store, claim_id, reviewer="editor",
        decision="APPROVED", rationale="Perfil e proveniência conferidos.",
    )
    with store.state.conn() as conn:
        conn.execute(
            "UPDATE research_source_scopes SET editorial_profile_id = ? WHERE source_id = ?",
            ("biblr-history", source_id),
        )

    latest = latest_claim_reviews(store, [claim_id])[claim_id]
    assert latest["review_id"] == review["review_id"]
    assert latest["reviewed_decision"] == "APPROVED"
    assert latest["decision"] == "STALE_REVIEW"
    assert claim_review_status(store, claim_id)["review_status"] == "STALE_REVIEW"
