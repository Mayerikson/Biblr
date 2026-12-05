import pytest

from vbp.state import State
from vbp.research_store import ResearchStore
from vbp.knowledge_builder import KnowledgeBuilder, KnowledgeBuilderError
from test_research_store import make_bundle


class FakeLLM:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def json(self, prompt, **kwargs):
        self.calls.append((prompt, kwargs))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def extraction(text="A documentação preserva a memória histórica."):
    return {"claims": [{
        "text": text, "claim_type": "FACT", "evidence_ids": ["ev-test-001"]
    }]}


def evaluation(status="PARTIAL", reasoning="O trecho oferece suporte incompleto."):
    return {"support_status": status, "reasoning": reasoning}


def make_builder(tmp_path, responses):
    store = ResearchStore(State(tmp_path / "knowledge.sqlite3"))
    sources, evidences, _, _ = make_bundle()
    store.save_bundle(sources, evidences, [], [])
    llm = FakeLLM(responses)
    return store, llm, KnowledgeBuilder(store, llm)


def counts(store):
    with store.state.conn() as conn:
        return {
            "claims": conn.execute("SELECT COUNT(*) FROM research_claims").fetchone()[0],
            "citations": conn.execute("SELECT COUNT(*) FROM research_citations").fetchone()[0],
            "assessments": conn.execute("SELECT COUNT(*) FROM research_claim_assessments").fetchone()[0],
        }


def test_extract_assess_and_persist_atomically(tmp_path):
    store, _, builder = make_builder(tmp_path, [extraction(), evaluation()])
    result = builder.extract_and_assess(["ev-test-001"])
    assert len(result["claims"]) == 1
    assert len(result["citations"]) == 1
    assert result["assessments"][0]["support_status"] == "PARTIAL"
    assert result["assessments"][0]["review_status"] == "PENDING_HUMAN"
    assert result["inserted"] == {"claims": 1, "citations": 1, "assessments": 1}
    assert counts(store) == {"claims": 1, "citations": 1, "assessments": 1}


def test_identical_rerun_does_not_duplicate_records(tmp_path):
    store, _, builder = make_builder(
        tmp_path, [extraction(), evaluation(), extraction(), evaluation()]
    )
    first = builder.extract_and_assess(["ev-test-001"])
    second = builder.extract_and_assess(["ev-test-001"])
    assert first["assessments"][0]["assessment_id"] == second["assessments"][0]["assessment_id"]
    assert second["inserted"] == {"claims": 0, "citations": 0, "assessments": 0}
    assert counts(store) == {"claims": 1, "citations": 1, "assessments": 1}


def test_failure_during_assessment_leaves_no_partial_records(tmp_path):
    store, _, builder = make_builder(
        tmp_path, [extraction(), RuntimeError("falha simulada no provedor")]
    )
    before = counts(store)
    with pytest.raises(RuntimeError, match="falha simulada"):
        builder.extract_and_assess(["ev-test-001"])
    assert counts(store) == before


def test_invalid_status_leaves_no_partial_records(tmp_path):
    store, _, builder = make_builder(
        tmp_path, [extraction(), evaluation(status="VERIFIED", reasoning="inválido")]
    )
    with pytest.raises(KnowledgeBuilderError, match="support_status"):
        builder.extract_and_assess(["ev-test-001"])
    assert counts(store) == {"claims": 0, "citations": 0, "assessments": 0}


def test_rejects_claim_referencing_evidence_outside_batch(tmp_path):
    store, _, builder = make_builder(
        tmp_path, [{"claims": [{
            "text": "Afirmação sem evidência deste lote.",
            "claim_type": "FACT", "evidence_ids": ["ev-not-in-batch"]
        }]}]
    )
    with pytest.raises(KnowledgeBuilderError, match="fora do lote"):
        builder.extract_and_assess(["ev-test-001"])
    assert counts(store) == {"claims": 0, "citations": 0, "assessments": 0}


def test_append_only_assessment_table(tmp_path):
    store, _, builder = make_builder(tmp_path, [extraction(), evaluation()])
    result = builder.extract_and_assess(["ev-test-001"])
    assessment_id = result["assessments"][0]["assessment_id"]
    with pytest.raises(Exception, match="append-only"):
        with store.state.conn() as conn:
            conn.execute(
                "DELETE FROM research_claim_assessments WHERE assessment_id = ?",
                (assessment_id,),
            )


def test_missing_evidence_is_rejected(tmp_path):
    store = ResearchStore(State(tmp_path / "knowledge.sqlite3"))
    builder = KnowledgeBuilder(store, FakeLLM([]))
    with pytest.raises(KnowledgeBuilderError, match="informe ao menos"):
        builder.extract_and_assess([])
