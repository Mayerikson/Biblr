import json

from vbp.approval import _research_release_check, approve, is_approved
from vbp.claim_review import record_claim_review
from vbp.research_script import build_script_research_context, build_script_research_manifest
from vbp.source_review import record_source_review
from test_claim_review import make_claim


def make_research_episode(tmp_path):
    store, claim_id, source_id = make_claim(tmp_path)
    context = build_script_research_context(
        store, "preservação documento", "biblr-biblical"
    )
    manifest = build_script_research_manifest([{
        "titulo": "Contexto",
        "texto": "O documento foi preservado.",
        "referencias": context["allowed_references"],
        "claim_ids": [claim_id],
    }], context)
    episode_dir = tmp_path / "episodios" / "TEST-001"
    episode_dir.mkdir(parents=True)
    (episode_dir / "roteiro.json").write_text(
        json.dumps({
            "titulo": "Teste",
            "secoes": [{"titulo": "Contexto", "claim_ids": [claim_id]}],
            "research_manifest": manifest,
        }),
        encoding="utf-8",
    )
    return store, claim_id, source_id, episode_dir, manifest


def test_episode_approval_is_blocked_until_source_and_claim_reviews_pass(tmp_path):
    store, claim_id, source_id, episode_dir, manifest = make_research_episode(tmp_path)
    ok, reason = _research_release_check(store.state, episode_dir)
    assert not ok
    assert "pendente" in reason

    record_source_review(
        store, source_id, reviewer="source-editor",
        decision="VERIFIED", rationale="Fonte e proveniência conferidas.",
    )
    record_claim_review(
        store, claim_id, reviewer="fact-editor",
        decision="APPROVED", rationale="Afirmação e evidência conferidas.",
    )
    # The original manifest remains pending until the research context is rebuilt.
    ok, _ = _research_release_check(store.state, episode_dir)
    assert not ok

    context = build_script_research_context(
        store, "preservação documento", "biblr-biblical"
    )
    refreshed = build_script_research_manifest([{
        "titulo": "Contexto",
        "texto": "O documento foi preservado.",
        "referencias": context["allowed_references"],
        "claim_ids": [claim_id],
    }], context)
    (episode_dir / "roteiro.json").write_text(
        json.dumps({
            "titulo": "Teste",
            "secoes": [{"titulo": "Contexto", "claim_ids": [claim_id]}],
            "research_manifest": refreshed,
        }),
        encoding="utf-8",
    )
    assert _research_release_check(store.state, episode_dir) == (
        True, "fontes e afirmações aprovadas e hashes atuais"
    )


def test_episode_approval_rechecks_latest_human_decisions(tmp_path):
    store, claim_id, source_id, episode_dir, _ = make_research_episode(tmp_path)
    record_source_review(
        store, source_id, reviewer="source-editor",
        decision="VERIFIED", rationale="Fonte conferida.",
    )
    record_claim_review(
        store, claim_id, reviewer="fact-editor",
        decision="APPROVED", rationale="Afirmação conferida.",
    )
    context = build_script_research_context(
        store, "preservação documento", "biblr-biblical"
    )
    manifest = build_script_research_manifest([{
        "titulo": "Contexto",
        "texto": "O documento foi preservado.",
        "referencias": context["allowed_references"],
        "claim_ids": [claim_id],
    }], context)
    (episode_dir / "roteiro.json").write_text(
        json.dumps({
            "titulo": "Teste",
            "secoes": [{"titulo": "Contexto", "claim_ids": [claim_id]}],
            "research_manifest": manifest,
        }),
        encoding="utf-8",
    )
    assert _research_release_check(store.state, episode_dir)[0] is True

    record_claim_review(
        store, claim_id, reviewer="fact-editor-2",
        decision="REVISION_REQUIRED", rationale="Nova revisão solicitou ajuste.",
    )
    ok, reason = _research_release_check(store.state, episode_dir)
    assert not ok
    assert "afirmação" in reason



def test_approve_command_enforces_and_revalidates_research_gates(tmp_path):
    store, claim_id, source_id, episode_dir, _ = make_research_episode(tmp_path)
    state = store.state
    state.add_episode("TEST-001", "Teste", "Tema", "Fonte")
    (episode_dir / "storyboard.json").write_text(
        json.dumps({"cenas": []}), encoding="utf-8"
    )
    try:
        approve(state, "TEST-001", episode_dir, "human-editor")
    except ValueError as exc:
        assert "pesquisa pendente" in str(exc)
    else:
        raise AssertionError("aprovação final deveria ser bloqueada sem revisão humana")

    record_source_review(
        store, source_id, reviewer="source-editor",
        decision="VERIFIED", rationale="Fonte original conferida.",
    )
    record_claim_review(
        store, claim_id, reviewer="fact-editor",
        decision="APPROVED", rationale="Afirmação confrontada com a evidência.",
    )
    context = build_script_research_context(
        store, "preservação documento", "biblr-biblical"
    )
    manifest = build_script_research_manifest([{
        "titulo": "Contexto",
        "texto": "O documento foi preservado.",
        "referencias": context["allowed_references"],
        "claim_ids": [claim_id],
    }], context)
    (episode_dir / "roteiro.json").write_text(
        json.dumps({
            "titulo": "Teste",
            "secoes": [{"titulo": "Contexto", "claim_ids": [claim_id]}],
            "research_manifest": manifest,
        }),
        encoding="utf-8",
    )
    approve(state, "TEST-001", episode_dir, "human-editor")
    assert is_approved(state, "TEST-001", episode_dir)[0] is True

    record_source_review(
        store, source_id, reviewer="source-editor-2",
        decision="REVIEW_REQUIRED", rationale="Nova dúvida sobre a procedência.",
    )
    ok, reason = is_approved(state, "TEST-001", episode_dir)
    assert not ok
    assert "fonte" in reason



def test_episode_approval_rejects_manifest_ids_not_matching_script_sections(tmp_path):
    store, claim_id, source_id, episode_dir, _ = make_research_episode(tmp_path)
    record_source_review(
        store, source_id, reviewer="source-editor",
        decision="VERIFIED", rationale="Fonte conferida.",
    )
    record_claim_review(
        store, claim_id, reviewer="fact-editor",
        decision="APPROVED", rationale="Afirmação conferida.",
    )
    context = build_script_research_context(
        store, "preservação documento", "biblr-biblical"
    )
    manifest = build_script_research_manifest([{
        "titulo": "Contexto",
        "texto": "O documento foi preservado.",
        "referencias": context["allowed_references"],
        "claim_ids": [claim_id],
    }], context)
    manifest["source_ids"] = ["src-tampered"]
    (episode_dir / "roteiro.json").write_text(
        json.dumps({
            "titulo": "Teste",
            "secoes": [{"titulo": "Contexto", "claim_ids": [claim_id]}],
            "research_manifest": manifest,
        }),
        encoding="utf-8",
    )
    ok, reason = _research_release_check(store.state, episode_dir)
    assert not ok
    assert "não correspondem" in reason



def test_episode_cannot_bypass_required_research_by_removing_manifest(tmp_path):
    store, _, _, episode_dir, _ = make_research_episode(tmp_path)
    script_path = episode_dir / "roteiro.json"
    script = json.loads(script_path.read_text(encoding="utf-8"))
    script.pop("research_manifest", None)
    script_path.write_text(json.dumps(script), encoding="utf-8")
    store.state.kv_set(
        "research_required:TEST-001",
        {
            "required": True,
            "editorial_profile_id": "biblr-biblical",
            "policy": "grounded-script-v1",
        },
    )

    ok, reason = _research_release_check(store.state, episode_dir)
    assert not ok
    assert "manifesto ausente" in reason
