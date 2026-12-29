import json
from pathlib import Path

import pytest

from labs.mvp4 import animate_scene as anim

SCENE = Path(__file__).resolve().parents[1] / "labs/mvp4/animate/farol-001.json"
QUOTA = "You have exceeded your free ZeroGPU quota (172s requested vs. 45s left). Try again in 0:10:24."


class FakeClient:
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def predict(self, **kwargs):
        self.calls.append(kwargs)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def test_committed_scene_is_valid():
    scene = anim.load_scene(SCENE)
    assert scene["width"] * 9 == scene["height"] * 16


@pytest.mark.parametrize("change", [
    {"image_sha256": "0" * 64}, {"width": 1000}, {"duration_s": 9}, {"prompt": "short"},
    {"image": "../farol-001.png"}, {"id": "../x"}, {"extra": 1}])
def test_invalid_scene_is_refused(tmp_path, change):
    (tmp_path / "farol-001.png").write_bytes((SCENE.parent / "farol-001.png").read_bytes())
    target = tmp_path / "s.json"
    target.write_text(json.dumps(json.loads(SCENE.read_text(encoding="utf-8")) | change), encoding="utf-8")
    with pytest.raises(ValueError):
        anim.load_scene(target)


def test_quota_refusal_waits_then_generates_once():
    client, naps = FakeClient(RuntimeError(QUOTA), ("v.mp4", "p", 42, "5s")), []
    result, waited = anim.generate(client, "img", anim.load_scene(SCENE), naps.append)
    assert result[0] == "v.mp4" and waited == naps[0] == 644
    assert client.calls[-1]["do_enhance"] is False and client.calls[-1]["randomize_seed"] is False


@pytest.mark.parametrize("message", ["CUDA out of memory", QUOTA.replace("0:10:24", "9:00:00"), "quota exceeded"])
def test_other_failures_are_not_repeated(message):
    client = FakeClient(RuntimeError(message))
    with pytest.raises(RuntimeError):
        anim.generate(client, "img", anim.load_scene(SCENE), lambda _: pytest.fail("must not wait"))
    assert len(client.calls) == 1


def test_missing_token_blocks(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    assert anim.main([str(SCENE), str(tmp_path)]) == 2
    assert "BLOCKED" in capsys.readouterr().out
