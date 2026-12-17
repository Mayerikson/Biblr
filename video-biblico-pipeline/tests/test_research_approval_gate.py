import json

from vbp.approval import _research_release_check
from vbp.claim_review import record_claim_review
from vbp.research_script import build_script_research_context, build_script_research_manifest
from vbp.source_review import record_source_review
from vbp.state import State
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
        json.dumps({"titulo": "Teste", "research_manifest": manifest}),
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
        json.dumps({"titulo": "Teste", "research_manifest": refreshed}),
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
        json.dumps({"titulo": "Teste", "research_manifest": manifest}),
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
