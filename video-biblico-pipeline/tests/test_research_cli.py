import pytest

from vbp.knowledge_builder import KnowledgeBuilder
from vbp.research_cli import build, search, status
from vbp.research_store import ResearchStore
from vbp.state import State
from test_research_store import make_bundle


class FakeLLM:
    def __init__(self, responses):
        self.responses = list(responses)

    def json(self, prompt, **kwargs):
        return self.responses.pop(0)


def make_store(tmp_path):
    store = ResearchStore(State(tmp_path / "research-cli.sqlite3"))
    sources, evidences, claims, citations = make_bundle()
    store.save_bundle(sources, evidences, claims, citations)
    return store


def test_status_reports_store_counts_before_and_after_knowledge_schema(tmp_path):
    store = make_store(tmp_path)
    initial = status(store)
    assert initial["sources"] == 1
    assert initial["evidences"] >= 1
    assert initial["assessments"] == 0

    KnowledgeBuilder(store, FakeLLM([]))
    assert status(store)["assessments"] == 0


def test_search_delegates_to_fts_store(tmp_path):
    store = make_store(tmp_path)
    results = search(store, "preservação histórica", limit=5)
    assert isinstance(results, list)
    assert len(results) <= 5


def test_build_uses_existing_knowledge_builder_and_persists_records(tmp_path):
    store = make_store(tmp_path)
    evidence = store.search("preservação histórica", limit=1)[0]
    llm = FakeLLM([
        {"claims": [{
            "text": "Afirmação sustentada pelo trecho documental.",
            "claim_type": "FACT",
            "evidence_ids": [evidence["evidence_id"]],
        }]},
        {
            "support_status": "DIRECT",
            "reasoning": "O trecho declara diretamente a afirmação.",
        },
    ])

    result = build(store, llm, [evidence["evidence_id"]], episode="DSS001")

    assert len(result["claims"]) == 1
    assert len(result["citations"]) == 1
    assert result["assessments"][0]["review_status"] == "PENDING_HUMAN"
    assert status(store)["claims"] == 2
    assert status(store)["assessments"] == 1
