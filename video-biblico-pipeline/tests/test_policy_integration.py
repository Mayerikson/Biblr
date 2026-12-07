"""Integration tests: policy enforcement at the real LIVE publication boundary."""
import json

import pytest

from vbp import approval, compliance, publish
from vbp.obs import StageResult
from conftest import make_pipeline as _fixture_reference  # noqa: F401


def test_live_publish_policy_blocks_without_persisted_human_approval(
    make_pipeline, episode, monkeypatch
):
    p = make_pipeline(live=True)
    p.state.add_episode(*episode)
    ep = p.state.episode("EP001")
    d = p.ep_dir("EP001")
    d.mkdir(parents=True, exist_ok=True)

    # Simulate a stale/incorrect upstream approval result: the policy boundary
    # must independently require a persisted approval record with its ID.
    monkeypatch.setattr(approval, "is_approved", lambda *_: (True, "mocked upstream"))
    monkeypatch.setattr(compliance, "is_approved", lambda *_: (True, "ok"))

    def must_not_publish(*args, **kwargs):
        pytest.fail("YouTube publisher was invoked despite missing approval record")

    monkeypatch.setattr(publish, "publish", must_not_publish)

    with pytest.raises(StageResult, match="política bloqueou youtube.publish"):
        p.stage_publish(ep, {}, None)

    events = [e for e in p.state.timeline("EP001") if e["event"] == "policy_decision"]
    assert events
    assert events[-1]["status"] == "BLOCKED"


def test_live_publish_policy_allows_valid_content_bound_approval(
    make_pipeline, episode, monkeypatch
):
    p = make_pipeline(live=True)
    p.state.add_episode(*episode)
    d = p.ep_dir("EP001")
    d.mkdir(parents=True, exist_ok=True)
    (d / "roteiro.json").write_text(json.dumps({"titulo": "Teste"}), encoding="utf-8")
    (d / "storyboard.json").write_text(json.dumps({"cenas": []}), encoding="utf-8")
    approval.approve(p.state, "EP001", d, "Revisor autorizado")
    monkeypatch.setattr(compliance, "is_approved", lambda *_: (True, "ok"))
    def fake_publish(*args, **kwargs):
        kwargs["on_uploaded"]("yt-test-id")
        return {"video_id": "yt-test-id", "pendencias_licenca": []}

    monkeypatch.setattr(publish, "publish", fake_publish)

    info = {}
    p.stage_publish(p.state.episode("EP001"), info, None)

    assert p.state.kv_get("youtube_video:EP001") == "yt-test-id"
    assert p.state.episode("EP001")["status"] == "PUBLICADO"
    events = [e for e in p.state.timeline("EP001") if e["event"] == "policy_decision"]
    assert events
    assert events[-1]["status"] == "PASS"
