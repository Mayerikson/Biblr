import base64
from pathlib import Path

import pytest

from labs.mvp4 import animate_nvidia as nv
from labs.mvp4.animate_scene import load_scene

SCENE = Path(nv.__file__).parent / "animate" / "farol-001.json"


class Reply:
    def __init__(self, status, body=None, request_id=""):
        self.status_code, self._body, self.text = status, body or {}, str(body)
        self.headers = {"NVCF-REQID": request_id} if request_id else {}

    def json(self):
        return self._body


class Session:
    def __init__(self, first, *later):
        self.first, self.later, self.posts = first, list(later), 0

    def post(self, *_, **__):
        self.posts += 1
        return self.first

    def get(self, *_, **__):
        return self.later.pop(0)


DONE = Reply(200, {"b64_video": base64.b64encode(b"mp4").decode()})


def test_payload_follows_the_hosted_contract():
    body = nv.payload(load_scene(SCENE))
    assert body["model_mode"] == "image2video" and body["num_frames"] == 121
    assert body["input_reference"].startswith("data:image/png;base64,")


def test_pending_result_is_polled_without_a_second_generation():
    session = Session(Reply(202, request_id="r1"), Reply(202, request_id="r1"), DONE)
    assert nv.generate(session, load_scene(SCENE), "k", sleep=lambda _: None) == b"mp4"
    assert session.posts == 1


def test_failure_stops_and_hides_the_key():
    session = Session(Reply(402, {"detail": "bad secret-key"}))
    with pytest.raises(RuntimeError) as error:
        nv.generate(session, load_scene(SCENE), "secret-key")
    assert session.posts == 1 and "secret-key" not in str(error.value)


def test_missing_key_blocks(monkeypatch, tmp_path):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    assert nv.main([str(SCENE), str(tmp_path)]) == 2
