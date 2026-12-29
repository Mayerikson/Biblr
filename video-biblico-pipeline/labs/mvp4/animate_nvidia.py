"""Animate one approved still with NVIDIA's hosted Cosmos3-Nano trial endpoint.

    python -m labs.mvp4.animate_nvidia labs/mvp4/animate/farol-001.json OUT_DIR

Same scene contract as animate_scene. One call is one generation: it is never repeated,
only a pending result is polled. The key is read from NVIDIA_API_KEY and never logged.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import time
from pathlib import Path

from labs.mvp4.animate_scene import load_scene, probe

URL = "https://ai.api.nvidia.com/v1/cosmos/nvidia/cosmos3-nano"
STATUS_URL = "https://api.nvcf.nvidia.com/v2/nvcf/pexec/status/"
MODEL = "nvidia/cosmos3-nano"
FPS = 24
MAX_POLL_S = 20 * 60


def payload(scene: dict) -> dict:
    image = base64.b64encode(scene["image_path"].read_bytes()).decode()
    return {
        "model_mode": "image2video", "input_reference": f"data:image/png;base64,{image}",
        "prompt": scene["prompt"], "resolution": "720_16_9", "num_frames": int(scene["duration_s"] * FPS) + 1,
        "fps": float(FPS), "seed": scene["seed"],
    }


def generate(session, scene: dict, key: str, sleep=time.sleep) -> bytes:
    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json"}
    reply = session.post(URL, headers=headers, json=payload(scene), timeout=900)
    request_id, waited = reply.headers.get("NVCF-REQID", ""), 0
    while reply.status_code == 202:
        if not request_id or waited >= MAX_POLL_S:
            raise RuntimeError(f"no result after {waited}s")
        sleep(10)
        waited += 10
        reply = session.get(STATUS_URL + request_id, headers=headers, timeout=300)
    if reply.status_code != 200:
        raise RuntimeError(f"HTTP {reply.status_code}: {reply.text[:600].replace(key, '***')}")
    body = reply.json()
    if not body.get("b64_video"):
        raise RuntimeError(f"no video in the answer; fields: {sorted(body)}")
    return base64.b64decode(body["b64_video"])


def main(argv: list[str]) -> int:
    scene = load_scene(Path(argv[0]))
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    key = os.environ.get("NVIDIA_API_KEY", "").strip()
    if not key:
        print("BLOCKED: NVIDIA_API_KEY is missing")
        return 2
    import requests

    started = time.monotonic()
    video = out / f"{scene['id']}-nvidia.mp4"
    video.write_bytes(generate(requests.Session(), scene, key))
    report = {
        "schema": "biblr.animate.v1", "id": scene["id"], "provider": MODEL, "operation": "image_to_video",
        "seed": scene["seed"], "elapsed_s": round(time.monotonic() - started, 1),
        "video_sha256": hashlib.sha256(video.read_bytes()).hexdigest(), "image_sha256": scene["image_sha256"],
        "probe": probe(video), "artistic_status": "NOT_ASSESSED", "publication_eligible": False,
    }
    video.with_suffix(".json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
