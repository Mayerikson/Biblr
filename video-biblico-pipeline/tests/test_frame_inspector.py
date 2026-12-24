"""Every frame is looked at before it enters the film."""

import base64
import io
import json

import pytest
from PIL import Image

from vbp import frame_inspector, media
from vbp.config import load_config

CLEAN = {"heads": 1, "bodies": 1, "fused_or_extra_parts": False, "split_image": False, "text_or_watermark": False}


@pytest.mark.parametrize("seen, people, status", [
    (CLEAN, 1, "PASS"), (CLEAN, None, "PASS"), ({**CLEAN, "heads": 0}, 1, "PASS"),
    ({**CLEAN, "heads": 2}, 1, "FAIL"), (CLEAN, 0, "FAIL"), ({**CLEAN, "heads": 0}, 0, "FAIL"),
    ({**CLEAN, "heads": 0, "bodies": 0}, 0, "PASS"), ({**CLEAN, "split_image": True}, 1, "FAIL"),
    ({**CLEAN, "fused_or_extra_parts": True}, 1, "FAIL"), ({**CLEAN, "text_or_watermark": True}, 1, "FAIL"),
    ("nada", 1, "NOT_RUN"), ({}, 1, "NOT_RUN"), ({**CLEAN, "heads": 30}, 20, "PASS"),
])
def test_what_is_seen_is_compared_with_what_was_asked(seen, people, status):
    assert frame_inspector.judge(seen, people)[0] == status


def config(tmp_path, **images):
    return load_config(path=tmp_path / "none.toml", overrides={
        "video": {"largura": 320, "altura": 180},
        "imagens": {"provedor": "a1111", "inspetor": True, **images}})


def test_pictures_never_leave_the_machine(tmp_path):
    result = frame_inspector.inspect(tmp_path / "x.png", {}, config(tmp_path, inspetor_url="https://example.com/v1"))
    assert result["status"] == "NOT_RUN" and "ValueError" in result["problemas"][0]


@pytest.mark.parametrize("answers, status, draws", [(["FAIL", "PASS"], "PASS", 2), (["FAIL", "FAIL"], "FAIL", 2),
                                                    (["PASS"], "PASS", 1), (["NOT_RUN"], "NOT_RUN", 1)])
def test_a_broken_frame_is_drawn_once_more_with_another_seed(tmp_path, monkeypatch, answers, status, draws):
    seeds, replies = [], iter(answers)

    def draw(path, scene, cfg):
        seeds.append(scene["seed"])
        Image.effect_noise((320, 180), 60).convert("RGB").save(path)
    monkeypatch.setattr(media, "_a1111", draw)
    monkeypatch.setattr(frame_inspector, "inspect", lambda *a: {"status": next(replies), "problemas": ["x"]})
    board = {"cenas": [{"id": 1, "plano": "wide", "seed": 7, "prompt_imagem": "p", "texto": "t"}]}
    result = media.make_images(board, tmp_path, config(tmp_path))
    sidecar = json.loads((tmp_path / "imagens" / "cena_001.png.json").read_text(encoding="utf-8"))
    assert seeds == [7, 1007][:draws] and result["geradas"] == draws
    assert sidecar["inspecao"]["status"] == status and sidecar["seed"] == seeds[-1]


def test_the_question_carries_a_small_local_copy(tmp_path, monkeypatch):
    image, sent = tmp_path / "a.png", {}
    Image.new("RGB", (1920, 1080), "red").save(image)

    def reply(request, timeout):
        sent.update(json.loads(request.data))
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": json.dumps(CLEAN)}}]}).encode())
    monkeypatch.setattr(frame_inspector.urllib.request, "urlopen", reply)
    assert frame_inspector.inspect(image, {"quadro": {"pessoas": 1}}, config(tmp_path))["status"] == "PASS"
    data = sent["messages"][0]["content"][1]["image_url"]["url"].split(",")[1]
    assert max(Image.open(io.BytesIO(base64.b64decode(data))).size) == 896
