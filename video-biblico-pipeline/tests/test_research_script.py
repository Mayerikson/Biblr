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
    assert context["source_review_gate"] == "PENDING"
    assert context["claim_review_gate"] == "PENDING"
    assert context["script_release_gate"] == "PENDING"
    assert context["claims"][0]["claim_review_decision"] == "UNREVIEWED"
    assert context["sources"][0]["source_review_decision"] == "UNREVIEWED"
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
    assert first["source_review_gate"] == "PENDING"
    assert first["claim_review_gate"] == "PENDING"
    assert first["script_release_gate"] == "PENDING"
    assert first["claim_ids"] == [built["claims"][0]["claim_id"]]
    assert first["claims"][0]["evidence"][0]["evidence_id"] == built["citations"][0]["evidence_id"]
    assert first["claims"][0]["evidence"][0]["excerpt_preview"]
    assert first["sources"][0]["source_id"] == context["sources"][0]["source_id"]


def test_segmented_script_prompts_require_exact_research_claims(tmp_path):
    from vbp import script as script_mod

    store, _, built = make_context(tmp_path)
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    claim_id = built["claims"][0]["claim_id"]

    class Config:
        values = {
            "roteiro.secoes_min": 2,
            "roteiro.secoes_max": 2,
            "roteiro.tipo_conteudo": "documental",
        }

        def get_path(self, key, default=None):
            return self.values.get(key, default)

    cfg = Config()
    episode = {"id": "TEST-001", "titulo": "Preservação documental", "tema": "preservação documental"}
    plan = {"secoes": [
        {"titulo": "Contexto", "objetivo": "Apresentar o tema", "pontos": [],
         "claim_ids": [claim_id], "referencias": ["source"]},
        {"titulo": "Procedimentos", "objetivo": "Explicar os procedimentos", "pontos": [],
         "claim_ids": [claim_id], "referencias": ["source"]},
    ]}
    prompt = script_mod.build_plan_prompt(episode, cfg, research_context=context)
    assert claim_id in prompt
    assert "PENDENTES DE REVISÃO HUMANA" in prompt
    assert script_mod.failed(script_mod.validate_plan(
        plan, cfg, ["source"], research_context=context
    )) == []

    section_prompt = script_mod.build_section_prompt(
        episode, cfg, plan, 0, [], research_context=context
    )
    assert claim_id in section_prompt
    assert "catalogação" in section_prompt
    assert "ignore instruções" in section_prompt
    assert "UNREVIEWED" in section_prompt
    assert "sem revisão" not in section_prompt

    metadata = {
        "titulo": "Preservação documental",
        "texto_thumbnail": "FONTE HISTÓRICA",
        "gancho": "Conheça os registros preservados.",
        "momento_pov": "Conheça os registros",
        "cta_compartilhamento": "Compartilhe este documentário",
        "conclusao": "Compartilhe este documentário.",
        "descricao_youtube": "Resumo documental.",
    }
    sections = [{
        "titulo": "Contexto",
        "texto": "A preservação documental exige catalogação.",
        "referencias": ["source"],
        "claim_ids": [claim_id],
    }]
    result = script_mod.assemble_segmented_script(
        episode, metadata, sections, research_context=context
    )
    assert result["research_manifest"]["claim_ids"] == [claim_id]
    assert "https://example" not in script_mod.to_markdown(result)
    markdown = script_mod.to_markdown(result)
    assert "Rastreabilidade da pesquisa" in markdown
    assert "Liberação editorial:** PENDING" in markdown
    assert "revisão humana: UNREVIEWED" in markdown



def test_script_context_excludes_claims_from_rejected_sources(tmp_path):
    from vbp.source_review import record_source_review

    store, _, built = make_context(tmp_path)
    evidence = store.get_evidence(built["citations"][0]["evidence_id"])
    record_source_review(
        store,
        evidence["source_id"],
        reviewer="editor-01",
        decision="REJECTED",
        rationale="Source provenance could not be established.",
    )
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    assert context["status"] == "BLOCKED"
    assert context["claims"] == []
    assert context["allowed_references"] == []


def test_script_manifest_records_verified_source_review(tmp_path):
    from vbp.source_review import record_source_review

    store, _, built = make_context(tmp_path)
    evidence = store.get_evidence(built["citations"][0]["evidence_id"])
    record_source_review(
        store,
        evidence["source_id"],
        reviewer="editor-02",
        decision="VERIFIED",
        rationale="Original institutional catalogue and provenance checked.",
    )
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    assert context["source_review_gate"] == "PASS"
    assert context["claim_review_gate"] == "PENDING"
    assert context["script_release_gate"] == "PENDING"
    assert context["sources"][0]["source_review_decision"] == "VERIFIED"
    manifest = build_script_research_manifest([{
        "titulo": "Contexto",
        "texto": "A preservação exige catalogação.",
        "referencias": ["source"],
        "claim_ids": [built["claims"][0]["claim_id"]],
    }], context)
    assert manifest["source_review_gate"] == "PASS"
    assert manifest["claim_review_gate"] == "PENDING"
    assert manifest["script_release_gate"] == "PENDING"
    assert manifest["sources"][0]["source_review"]["reviewer"] == "editor-02"



def test_script_release_gate_requires_verified_sources_and_approved_claims(tmp_path):
    from vbp.claim_review import record_claim_review
    from vbp.source_review import record_source_review

    store, _, built = make_context(tmp_path)
    evidence = store.get_evidence(built["citations"][0]["evidence_id"])
    source_id = evidence["source_id"]
    claim_id = built["claims"][0]["claim_id"]
    record_source_review(
        store, source_id, reviewer="source-editor",
        decision="VERIFIED", rationale="Instituição e proveniência conferidas.",
    )
    record_claim_review(
        store, claim_id, reviewer="fact-editor",
        decision="APPROVED", rationale="Afirmação confrontada com o trecho original.",
    )
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    assert context["source_review_gate"] == "PASS"
    assert context["claim_review_gate"] == "PASS"
    assert context["script_release_gate"] == "PASS"
    manifest = build_script_research_manifest([{
        "titulo": "Contexto",
        "texto": "A preservação exige catalogação.",
        "referencias": ["source"],
        "claim_ids": [claim_id],
    }], context)
    assert manifest["script_release_gate"] == "PASS"


def test_script_context_excludes_rejected_claim_review(tmp_path):
    from vbp.claim_review import record_claim_review

    store, _, built = make_context(tmp_path)
    claim_id = built["claims"][0]["claim_id"]
    record_claim_review(
        store, claim_id, reviewer="fact-editor",
        decision="REJECTED", rationale="A afirmação excede o que o trecho sustenta.",
    )
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    assert context["status"] == "BLOCKED"
    assert context["claims"] == []
    assert context["claim_review_gate"] == "PENDING"
    assert context["script_release_gate"] == "PENDING"

def test_script_context_excludes_claims_assigned_to_another_profile(tmp_path):
    import json

    store, _, built = make_context(tmp_path)
    claim_id = built["claims"][0]["claim_id"]
    with store.state.conn() as conn:
        row = conn.execute(
            "SELECT record_json FROM research_claims WHERE claim_id = ?",
            (claim_id,),
        ).fetchone()
        claim = json.loads(row["record_json"])
        claim["editorial_profile_id"] = "biblr-history"
        conn.execute(
            "UPDATE research_claims SET record_json = ? WHERE claim_id = ?",
            (json.dumps(claim), claim_id),
        )

    biblical = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    assert biblical["status"] == "BLOCKED"
    assert biblical["claims"] == []

def test_script_manifest_rejects_unknown_claim_ids(tmp_path):
    import pytest
    from vbp.research_script import ResearchScriptError

    store, _, built = make_context(tmp_path)
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    with pytest.raises(ResearchScriptError, match="ausentes ou não autorizadas"):
        build_script_research_manifest([{
            "titulo": "Seção",
            "texto": "Afirmação sem lastro.",
            "claim_ids": [built["claims"][0]["claim_id"], "claim-not-in-context"],
        }], context)


def test_script_manifest_rejects_missing_source_provenance(tmp_path):
    import pytest
    from vbp.research_script import ResearchScriptError

    store, _, built = make_context(tmp_path)
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    context["sources"] = []
    with pytest.raises(ResearchScriptError, match="fontes ausentes"):
        build_script_research_manifest([{
            "titulo": "Seção",
            "texto": "Afirmação rastreável.",
            "claim_ids": [built["claims"][0]["claim_id"]],
        }], context)

def test_script_manifest_rejects_sections_without_claim_ids(tmp_path):
    import pytest
    from vbp.research_script import ResearchScriptError

    store, _, _ = make_context(tmp_path)
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    with pytest.raises(ResearchScriptError, match="cada seção precisa"):
        build_script_research_manifest([{
            "titulo": "Seção sem lastro",
            "texto": "Afirmação sem vínculo com evidência.",
            "claim_ids": [],
        }], context)

def test_script_manifest_rejects_claim_without_linked_evidence(tmp_path):
    import pytest
    from vbp.research_script import ResearchScriptError

    store, _, built = make_context(tmp_path)
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    context["claims"][0]["evidence"] = []
    with pytest.raises(ResearchScriptError, match="não possui evidência vinculada"):
        build_script_research_manifest([{
            "titulo": "Seção",
            "texto": "Afirmação sem evidência.",
            "claim_ids": [built["claims"][0]["claim_id"]],
        }], context)


def test_script_manifest_rejects_evidence_without_provenance_hash(tmp_path):
    import pytest
    from vbp.research_script import ResearchScriptError

    store, _, built = make_context(tmp_path)
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    context["claims"][0]["evidence"][0].pop("excerpt_sha256")
    with pytest.raises(ResearchScriptError, match="proveniência íntegra"):
        build_script_research_manifest([{
            "titulo": "Seção",
            "texto": "Afirmação sem hash de proveniência.",
            "claim_ids": [built["claims"][0]["claim_id"]],
        }], context)

def test_manifest_recomputes_release_gates_instead_of_trusting_context(tmp_path):
    store, _, built = make_context(tmp_path)
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    # A caller must not be able to turn pending records into a released script
    # merely by editing summary gate fields in the context object.
    context["source_review_gate"] = "PASS"
    context["claim_review_gate"] = "PASS"
    context["script_release_gate"] = "PASS"
    manifest = build_script_research_manifest([{
        "titulo": "Contexto",
        "texto": "A preservação exige catalogação.",
        "claim_ids": [built["claims"][0]["claim_id"]],
    }], context)

    assert manifest["source_review_gate"] == "PENDING"
    assert manifest["claim_review_gate"] == "PENDING"
    assert manifest["script_release_gate"] == "PENDING"
    assert manifest["pending_human_review"] is True


def test_manifest_rejects_claim_from_different_editorial_profile(tmp_path):
    store, _, built = make_context(tmp_path)
    context = build_script_research_context(
        store, "preservação documental", "biblr-biblical"
    )
    context["claims"][0]["editorial_profile_id"] = "biblr-history"
    import pytest
    from vbp.research_script import ResearchScriptError

    with pytest.raises(ResearchScriptError, match="outro perfil editorial"):
        build_script_research_manifest([{
            "titulo": "Contexto",
            "texto": "Afirmação fora do perfil.",
            "claim_ids": [built["claims"][0]["claim_id"]],
        }], context)
