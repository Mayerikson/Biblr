import json
from pathlib import Path

import pytest

from labs.mvp4 import animate_kaggle as kg
from labs.mvp4.animate_scene import load_scene

SCENE = Path(kg.__file__).parent / "animate" / "farol-001.json"


def test_kernel_is_private_and_carries_the_approved_scene(tmp_path):
    slug = kg.build(load_scene(SCENE), "a" * 40, "Mayerikson/Biblr", tmp_path)
    meta = json.loads((tmp_path / "kernel-metadata.json").read_text())
    code = (tmp_path / "kernel.py").read_text()
    compile(code, "kernel.py", "exec")
    assert slug == meta["id"] and meta["is_private"] is True
    assert "__SCENE_JSON__" not in code and load_scene(SCENE)["image_sha256"] in code
    assert "KAGGLE_API_TOKEN" not in code


def test_invalid_commit_is_refused(tmp_path):
    with pytest.raises(ValueError):
        kg.build(load_scene(SCENE), "main", "Mayerikson/Biblr", tmp_path)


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
