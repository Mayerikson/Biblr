"""End-to-end offline validation of the editorial research pipeline.

This test covers local ingestion, deterministic chunking, SQLite persistence,
FTS retrieval, claim extraction, citation creation and support assessment.
It deliberately uses a deterministic fake LLM: no network or paid provider calls.
"""
from vbp.knowledge_builder import KnowledgeBuilder
from vbp.research_store import ResearchStore
from vbp.research_workflow import ingest_local_document
from vbp.state import State


class FakeLLM:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def json(self, prompt, **kwargs):
        self.calls.append({"prompt": prompt, **kwargs})
        return self.responses.pop(0)


def test_research_pipeline_end_to_end_offline(tmp_path):
    input_root = tmp_path / "authorized-sources"
    input_root.mkdir()
    (input_root / "source.md").write_text(
        "# Preservação documental\n\n"
        "O arquivo histórico preserva manuscritos e registros de sua comunidade.\n\n"
        "A catalogação permite localizar cada documento e verificar sua procedência.\n",
        encoding="utf-8",
    )

    store = ResearchStore(State(tmp_path / "research.sqlite3"))

    # 1. Ingest local source and persist deterministic evidence chunks.
    ingested = ingest_local_document(
        store, input_root, "source.md",
        accessed_at="2026-12-07T12:00:00+00:00",
    )
    assert ingested["already_ingested"] is False
    assert ingested["evidence_count"] >= 1

    # 2. Retrieve evidence through the production FTS5 search path.
    retrieved = store.search("manuscritos registros comunidade", limit=5)
    assert retrieved
    evidence_ids = [row["evidence_id"] for row in retrieved]
    selected = next(
        row for row in retrieved
        if "manuscritos" in row["excerpt"].lower()
    )

    # 3. Extract a claim and assess its support using a deterministic fake.
    llm = FakeLLM([
        {
            "claims": [{
                "text": "O arquivo histórico preserva manuscritos e registros de sua comunidade.",
                "claim_type": "FACT",
                "evidence_ids": [selected["evidence_id"]],
            }]
        },
        {
            "support_status": "DIRECT",
            "reasoning": "O trecho afirma explicitamente que o arquivo preserva manuscritos e registros.",
        },
    ])
    builder = KnowledgeBuilder(store, llm, model_version="offline-e2e-fixture")
    result = builder.extract_and_assess([selected["evidence_id"]])

    # 4. Verify claim, citation, source/evidence links and persisted report data.
    assert len(result["claims"]) == 1
    assert len(result["citations"]) == 1
    assert len(result["assessments"]) == 1
    assert result["assessments"][0]["support_status"] == "DIRECT"
    assert result["assessments"][0]["review_status"] == "PENDING_HUMAN"
    assert result["citations"][0]["evidence_id"] == selected["evidence_id"]
    assert result["citations"][0]["source_id"] == ingested["source_id"]
    assert store.get_claim(result["claims"][0]["claim_id"]) is not None
    assert store.get_citation(result["citations"][0]["citation_id"]) is not None
    assert len(builder.list_assessments(claim_id=result["claims"][0]["claim_id"])) == 1
    assert store.counts() == {
        "sources": 1,
        "evidences": ingested["evidence_count"],
        "claims": 1,
        "citations": 1,
    }
    assert len(llm.calls) == 2
