from pathlib import Path

from vbp.knowledge_builder import KnowledgeBuilder
from vbp.research_script import (
    build_script_research_context,
    build_script_research_manifest,
)
from vbp.research_store import ResearchStore
from vbp.research_workflow import ingest_local_document
from vbp.state import State


class FakeLLM:
    def __init__(self, responses):
        self.responses = list(responses)

    def json(self, prompt, **kwargs):
        return self.responses.pop(0)


def make_context(tmp_path, support_status="DIRECT"):
    root = tmp_path / "sources"
    root.mkdir()
    (root / "source.md").write_text(
        "# Preservação documental\n\n"
        "A preservação documental exige catalogação e controle de procedência.\n",
        encoding="utf-8",
    )
    store = ResearchStore(State(tmp_path / "research-script.sqlite3"))
    ingested = ingest_local_document(store, root, "source.md")
    evidence = store.search("preservação documental", limit=1)[0]
    llm = FakeLLM([
        {"claims": [{
            "text": "A preservação documental exige catalogação e controle de procedência.",
            "claim_type": "FACT",
            "evidence_ids": [evidence["evidence_id"]],
        }]},
        {
            "support_status": support_status,
            "reasoning": "O trecho declara diretamente a relação.",
        },
    ])
    built = KnowledgeBuilder(store, llm).extract_and_assess([evidence["evidence_id"]])
    return store, ingested, built


def test_script_context_uses_only_direct_claims_from_selected_profile(tmp_path):
    store, ingested, built = make_context(tmp_path)
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    assert context["status"] == "PASS"
    assert context["pending_human_review"] is True
    assert len(context["claims"]) == 1
    assert context["claims"][0]["claim_id"] == built["claims"][0]["claim_id"]
    assert context["allowed_references"] == ["source"]
    assert context["sources"][0]["verification_status"] == "UNVERIFIED"
    assert context["claims"][0]["evidence"][0]["support_status"] == "DIRECT"


def test_script_context_blocks_when_support_is_not_direct(tmp_path):
    store, _, _ = make_context(tmp_path, support_status="PARTIAL")
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    assert context["status"] == "BLOCKED"
    assert context["claims"] == []


def test_script_manifest_is_deterministic_and_keeps_source_provenance(tmp_path):
    store, _, built = make_context(tmp_path)
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    sections = [{
        "titulo": "Contexto",
        "texto": "A preservação exige catalogação.",
        "referencias": ["source"],
        "claim_ids": [built["claims"][0]["claim_id"]],
    }]
    first = build_script_research_manifest(sections, context)
    second = build_script_research_manifest(sections, context)
    assert first == second
    assert first["pending_human_review"] is True
    assert first["claim_ids"] == [built["claims"][0]["claim_id"]]
    assert first["sources"][0]["source_id"] == context["sources"][0]["source_id"]
