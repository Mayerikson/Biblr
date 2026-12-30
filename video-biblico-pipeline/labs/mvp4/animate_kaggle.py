"""Animate approved stills on Kaggle's free weekly GPU quota, in a private kernel.

    python -m labs.mvp4.animate_kaggle labs/mvp4/animate/farol-001.json OUT_DIR

One call pushes one kernel run with a hard time limit, waits and downloads the clip. It never
pushes twice. The key is read by the Kaggle CLI from KAGGLE_API_TOKEN and stays out of the kernel.
"""
from __future__ import annotations

import base64
import io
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
MAX_WAIT_S = 5 * 3600 + 900
MAX_SCRIPT = 900_000  # characters of images in one script; Kaggle refuses about 1 MB
TEMPLATES = {".mp4": Path(__file__).with_name("kaggle_wan_kernel.py"),   # stills to clips
             ".png": Path(__file__).with_name("kaggle_flux_kernel.py")}  # stills to corrected stills


def embed(path: Path, limit: int) -> str:
    """The still as WebP text. Kaggle refuses large scripts, so quality drops only if it must."""
    from PIL import Image

    with Image.open(path) as picture:
        for quality in (96, 92, 88, 84, 78):
            buffer = io.BytesIO()
            picture.convert("RGB").save(buffer, "WEBP", quality=quality, method=6)
            text = base64.b64encode(buffer.getvalue()).decode()
            if len(text) <= limit:
                return text
    raise ValueError(f"image too large to send: {path.name}")


def job(name: str, prompt: str, frames: int, seed: int, image: Path | None, digest: str) -> dict:
    if not re.fullmatch(r"[a-z0-9-]{3,60}", name) or not 25 <= frames <= 121 or frames % 4 != 1:
        raise ValueError(f"invalid job: {name}")
    return {"id": name, "prompt": prompt, "frames": frames, "seed": seed, "image": image, "image_sha256": digest}


def build(jobs: list[dict], name: str, folder: Path, limit_s: int = RUN_LIMIT_S, kind: str = ".mp4") -> str:
    if not jobs or jobs[0]["image"] is None:
        raise ValueError("the first job needs an image")
    share = MAX_SCRIPT // sum(item["image"] is not None for item in jobs)
    data = [item | {"image": embed(item["image"], share) if item["image"] else None} for item in jobs]
    text = json.dumps(data, ensure_ascii=True)
    if "'''" in text:
        raise ValueError("prompt cannot contain triple quotes")
    code = TEMPLATES[kind].read_text(encoding="utf-8").replace("__JOBS_JSON__", text).replace("__LIMIT_S__", str(limit_s - 600))
    (folder / "kernel.py").write_text(code, encoding="utf-8")
    slug = f"{OWNER}/biblr-{name}"
    (folder / "kernel-metadata.json").write_text(json.dumps({
        "id": slug, "title": f"biblr-{name}", "code_file": "kernel.py", "language": "python",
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


def run(jobs: list[dict], name: str, out: Path, limit_s: int = RUN_LIMIT_S, kind: str = ".mp4") -> list[str]:
    """Push one kernel, wait, download. Returns the ids that came back, even after a late failure."""
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        slug = build(jobs, name, Path(folder), limit_s, kind)
        pushed = cli("kernels", "push", "-p", folder, "-t", str(limit_s), "--accelerator", "NvidiaTeslaT4")
    print(pushed)
    if "successfully pushed" not in pushed.lower():
        raise RuntimeError("Kaggle did not accept the run")
    print("final state:", wait(slug))
    print(cli("kernels", "output", slug, "-p", str(out)))
    for record in out.glob("*.log"):
        print(record.read_text(encoding="utf-8", errors="replace")[-12000:])
        record.unlink()
    return [item["id"] for item in jobs if (out / f"{item['id']}{kind}").is_file()]


def main(argv: list[str]) -> int:
    scene = load_scene(Path(argv[0]))
    if not os.environ.get("KAGGLE_API_TOKEN", "").strip():
        print("BLOCKED: KAGGLE_API_TOKEN is missing")
        return 2
    name = f"{scene['id']}-kaggle"
    frames = int(scene["duration_s"] * 24) // 4 * 4 + 1
    ready = run([job(name, scene["prompt"], frames, scene["seed"], scene["image_path"], scene["image_sha256"])],
                f"animar-{scene['id']}", Path(argv[1]))
    if not ready:
        print("FAILED")
        return 1
    print(json.dumps(probe(Path(argv[1]) / f"{name}.mp4")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
