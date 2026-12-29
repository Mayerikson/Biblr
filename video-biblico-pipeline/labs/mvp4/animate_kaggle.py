"""Animate one approved still on Kaggle's free weekly GPU quota, in a private kernel.

    python -m labs.mvp4.animate_kaggle labs/mvp4/animate/farol-001.json OUT_DIR

One call pushes one kernel run with a hard time limit, waits and downloads the clip. It never
pushes twice. The key is read by the Kaggle CLI from KAGGLE_API_TOKEN and stays out of the kernel.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from labs.mvp4.animate_scene import load_scene, probe

OWNER = "mayerikson"
RUN_LIMIT_S = 3 * 3600
MAX_WAIT_S = 5 * 3600
TEMPLATE = Path(__file__).with_name("kaggle_wan_kernel.py")


def build(scene: dict, commit: str, repo: str, folder: Path) -> str:
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError("invalid commit or repository")
    url = f"https://raw.githubusercontent.com/{repo}/{commit}/video-biblico-pipeline/labs/mvp4/animate/{scene['image']}"
    data = {k: scene[k] for k in ("id", "prompt", "duration_s", "seed", "image_sha256")} | {"image_url": url}
    text = json.dumps(data, ensure_ascii=True)
    if "'''" in text:
        raise ValueError("prompt cannot contain triple quotes")
    (folder / "kernel.py").write_text(TEMPLATE.read_text(encoding="utf-8").replace("__SCENE_JSON__", text), encoding="utf-8")
    slug = f"{OWNER}/biblr-animar-{scene['id']}"
    (folder / "kernel-metadata.json").write_text(json.dumps({
        "id": slug, "title": f"biblr-animar-{scene['id']}", "code_file": "kernel.py", "language": "python",
        "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True,
        "dataset_sources": [], "competition_sources": [], "kernel_sources": [], "model_sources": []}), encoding="utf-8")
    return slug


def cli(*args: str) -> str:
    done = subprocess.run(["kaggle", *args], capture_output=True, text=True, timeout=600)
    if done.returncode:
        raise RuntimeError(f"kaggle {args[1]} failed: {(done.stdout + done.stderr)[-600:]}")
    return done.stdout


def wait(slug: str, run=cli, sleep=time.sleep) -> str:
    waited, errors, last = 0, 0, ""
    while waited < MAX_WAIT_S:
        sleep(60)
        waited += 60
        try:
            state = run("kernels", "status", slug).lower()
            errors = 0
        except RuntimeError as error:  # reading the status is safe to repeat
            errors += 1
            if errors > 10:
                raise
            state = str(error).lower()[:200] if not last else last
        if state != last:
            print(f"{waited}s {state.strip()}", flush=True)
            last = state
        if "complete" in state:
            return "complete"
        if errors == 0 and ("error" in state or "cancel" in state):
            return "failed"
    return "timeout"


def main(argv: list[str]) -> int:
    scene = load_scene(Path(argv[0]))
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    if not os.environ.get("KAGGLE_API_TOKEN", "").strip():
        print("BLOCKED: KAGGLE_API_TOKEN is missing")
        return 2
    with tempfile.TemporaryDirectory() as folder:
        slug = build(scene, os.environ["GITHUB_SHA"], os.environ["GITHUB_REPOSITORY"], Path(folder))
        pushed = cli("kernels", "push", "-p", folder, "-t", str(RUN_LIMIT_S), "--accelerator", "NvidiaTeslaT4")
    print(pushed)
    if "successfully pushed" not in pushed.lower():
        return 1
    state = wait(slug)
    print(cli("kernels", "output", slug, "-p", str(out)))
    for record in out.glob("*.log"):
        print(record.read_text(encoding="utf-8", errors="replace")[-12000:])
    video = out / f"{scene['id']}-kaggle.mp4"
    if state != "complete" or not video.is_file():
        print(f"FAILED: {state}")
        return 1
    print(json.dumps(probe(video)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
