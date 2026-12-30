"""Runs inside a private Kaggle kernel: edits approved stills with FLUX.2 klein 4B (Apache 2.0).

animate_kaggle fills JOBS_JSON. Each job is one picture, one instruction and one seed.
"""
import base64
import hashlib
import io
import json
import subprocess
import sys
import time
from pathlib import Path

JOBS = json.loads(r'''__JOBS_JSON__''')
LIMIT_S = __LIMIT_S__
MODEL = "black-forest-labs/FLUX.2-klein-4B"
OUT = Path("/kaggle/working")
START = time.monotonic()


def log(message):
    print(f"[{time.monotonic() - START:7.0f}s] {message}", flush=True)


subprocess.run([sys.executable, "-m", "pip", "install", "-q", "diffusers==0.44.0"], check=True)

import torch  # noqa: E402
from diffusers import Flux2KleinPipeline  # noqa: E402
from PIL import Image  # noqa: E402

pipe = Flux2KleinPipeline.from_pretrained(MODEL, torch_dtype=torch.bfloat16)
pipe.enable_model_cpu_offload()
pipe.set_progress_bar_config(disable=True)
log("model ready")
picture = None
for job in JOBS:
    if time.monotonic() - START > LIMIT_S:
        log("stopped: the time limit is close")
        break
    if job["image"]:
        picture = Image.open(io.BytesIO(base64.b64decode(job["image"]))).convert("RGB")
    result = pipe(image=picture, prompt=job["prompt"], width=1280, height=720, num_inference_steps=4, guidance_scale=1.0,
                  generator=torch.Generator("cpu").manual_seed(job["seed"])).images[0]
    target = OUT / f"{job['id']}.png"
    result.save(target)
    log(f"{job['id']} {result.size} {hashlib.sha256(target.read_bytes()).hexdigest()[:12]}")
log("done")
