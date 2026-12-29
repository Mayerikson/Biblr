"""Animate one approved still with the public LTX-2.5 Space (free ZeroGPU quota).

    python -m labs.mvp4.animate_scene labs/mvp4/animate/farol-001.json OUT_DIR

One scene file is one generation. The quota refusal happens before any GPU work, so it
may be waited out; any other failure stops. Nothing here publishes or spends money.
The token is read from HF_TOKEN and is never written to the report or the log.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

SPACE = "Lightricks/LTX-2.5"
MAX_WAIT_S = 45 * 60
FIELDS = {"id", "image", "image_sha256", "prompt", "width", "height", "duration_s", "seed"}
DECODERS = ("conv", "diffusion")  # diffusion keeps more detail and costs more quota


def load_scene(path: Path) -> dict:
    scene = json.loads(Path(path).read_text(encoding="utf-8"))
    scene.setdefault("decoder", "conv")
    if set(scene) != FIELDS | {"decoder"} or scene["decoder"] not in DECODERS:
        raise ValueError("scene fields do not match the contract")
    if not re.fullmatch(r"[a-z0-9-]{3,40}", scene["id"]):
        raise ValueError("invalid scene id")
    if not isinstance(scene["prompt"], str) or not 40 <= len(scene["prompt"]) <= 2000:
        raise ValueError("prompt must have 40 to 2000 characters")
    for side in ("width", "height"):
        if type(scene[side]) is not int or not 512 <= scene[side] <= 1536 or scene[side] % 64:
            raise ValueError(f"invalid {side}")
    if not 1 <= scene["duration_s"] <= 5 or type(scene["seed"]) is not int:
        raise ValueError("invalid duration or seed")
    if Path(scene["image"]).name != scene["image"]:
        raise ValueError("image must sit next to the scene file")
    image = Path(path).parent / scene["image"]
    if hashlib.sha256(image.read_bytes()).hexdigest() != scene["image_sha256"]:
        raise ValueError("image changed after the scene was written")
    return scene | {"image_path": image}


def quota_wait(message: str) -> int | None:
    """Seconds to wait when the Space refused for quota; None for any other error."""
    if "quota" not in message.lower():
        return None
    found = re.search(r"try again in (?:(\d+) days?, )?(\d+):(\d\d):(\d\d)", message, re.I)
    if not found:
        return None
    days, hours, minutes, seconds = (int(part or 0) for part in found.groups())
    return days * 86400 + hours * 3600 + minutes * 60 + seconds + 20


def generate(client, image, scene: dict, sleep=time.sleep) -> tuple:
    waited = 0
    while True:
        try:
            return client.predict(
                prompt=scene["prompt"], image_path=image, height=scene["height"], width=scene["width"],
                duration_s=scene["duration_s"], seed=scene["seed"], decoder=scene["decoder"], auto_len=False,
                randomize_seed=False, do_enhance=False, api_name="/run"), waited
        except Exception as exc:  # the Space reports quota as a generic application error
            pause = quota_wait(str(exc))
            if pause is None or waited + pause > MAX_WAIT_S:
                raise
            print(f"quota: waiting {pause}s before the only generation", flush=True)
            sleep(pause)
            waited += pause


def probe(video: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
         "stream=codec_name,width,height,r_frame_rate,nb_read_frames:format=duration", "-of", "json", str(video)],
        capture_output=True, text=True, timeout=120, check=True).stdout
    data = json.loads(out)
    return data["streams"][0] | {"duration": data["format"]["duration"]}


def main(argv: list[str]) -> int:
    scene = load_scene(Path(argv[0]))
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    token = os.environ.get("HF_TOKEN", "").strip()
    if not token:
        print("BLOCKED: HF_TOKEN is missing")
        return 2
    from gradio_client import Client, handle_file

    client = Client(SPACE, token=token, verbose=False)
    started = time.monotonic()
    result, waited = generate(client, handle_file(str(scene["image_path"])), scene)
    source = result[0]["video"] if isinstance(result[0], dict) else result[0]
    video = out / f"{scene['id']}.mp4"
    shutil.copyfile(source, video)
    report = {
        "schema": "biblr.animate.v1", "id": scene["id"], "space": SPACE, "operation": "image_to_video",
        "seed": result[2], "decoder": scene["decoder"], "quota_wait_s": waited, "elapsed_s": round(time.monotonic() - started - waited, 1),
        "video_sha256": hashlib.sha256(video.read_bytes()).hexdigest(), "image_sha256": scene["image_sha256"],
        "probe": probe(video), "cost_brl": 0, "artistic_status": "NOT_ASSESSED", "publication_eligible": False,
    }
    (out / f"{scene['id']}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
