import json
from pathlib import Path

import pytest

from labs.mvp4 import animate_kaggle as kg
from labs.mvp4.animate_scene import load_scene

SCENE = Path(kg.__file__).parent / "animate" / "farol-001.json"


def jobs():
    scene = load_scene(SCENE)
    first = kg.job("farol-a", scene["prompt"], 121, 1, scene["image_path"], scene["image_sha256"])
    return [first, kg.job("farol-b", scene["prompt"], 97, 2, None, scene["image_sha256"])]


def test_kernel_is_private_and_carries_the_approved_scenes(tmp_path):
    pytest.importorskip("PIL")
    slug = kg.build(jobs(), "teste", tmp_path)
    meta = json.loads((tmp_path / "kernel-metadata.json").read_text())
    code = (tmp_path / "kernel.py").read_text()
    compile(code, "kernel.py", "exec")
    assert slug == meta["id"] and meta["is_private"] is True
    assert "__JOBS_JSON__" not in code and "__LIMIT_S__" not in code and load_scene(SCENE)["image_sha256"] in code
    assert "KAGGLE_API_TOKEN" not in code and len(code) < 1_000_000


def test_first_job_needs_an_image(tmp_path):
    with pytest.raises(ValueError):
        kg.build(jobs()[1:], "teste", tmp_path)


@pytest.mark.parametrize("last,expected", [("KernelWorkerStatus.COMPLETE", "complete"), ("KernelWorkerStatus.ERROR", "failed")])
def test_wait_follows_the_run(last, expected):
    states = iter(["KernelWorkerStatus.QUEUED", "KernelWorkerStatus.RUNNING", last])
    assert kg.wait("x/y", run=lambda *_: next(states), sleep=lambda _: None) == expected


def test_wait_survives_a_status_hiccup():
    calls = iter([RuntimeError("HTTP error 503"), "KernelWorkerStatus.COMPLETE"])

    def run(*_):
        value = next(calls)
        if isinstance(value, Exception):
            raise value
        return value

    assert kg.wait("x/y", run=run, sleep=lambda _: None) == "complete"


def test_missing_key_blocks(monkeypatch, tmp_path):
    monkeypatch.delenv("KAGGLE_API_TOKEN", raising=False)
    assert kg.main([str(SCENE), str(tmp_path)]) == 2


def test_still_edits_use_their_own_kernel(tmp_path):
    pytest.importorskip("PIL")
    scene = load_scene(SCENE)
    task = [{"id": "cena-011-opcao-1", "prompt": "Change only her eyes.", "seed": 1, "image": scene["image_path"]},
            {"id": "cena-011-opcao-2", "prompt": "Change only her eyes.", "seed": 2, "image": None}]
    kg.build(task, "imagem", tmp_path, kind=".png")
    code = (tmp_path / "kernel.py").read_text()
    compile(code, "kernel.py", "exec")
    assert "Flux2KleinPipeline" in code and "WanImageToVideo" not in code
