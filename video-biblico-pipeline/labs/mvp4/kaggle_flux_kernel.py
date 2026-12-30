"""Runs inside a private Kaggle kernel: edits approved stills with FLUX.2 klein 4B (Apache 2.0).

animate_kaggle fills JOBS_JSON. Each job is one picture, one instruction and one seed.
"""
import base64
import gc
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
from diffusers import Flux2KleinPipeline, Flux2Transformer2DModel  # noqa: E402
from PIL import Image  # noqa: E402

# One T4 is not enough at once: the text encoder runs first and leaves, then the transformer is split in two.
pipe = Flux2KleinPipeline.from_pretrained(MODEL, transformer=None, torch_dtype=torch.bfloat16)
pipe.text_encoder.to("cuda:1")
embeds = {}
with torch.no_grad():
    for text in {job["prompt"] for job in JOBS}:
        embeds[text] = pipe.encode_prompt(prompt=text, device=torch.device("cuda:1"), max_sequence_length=512)[0].to("cuda:0")
pipe.text_encoder = None
gc.collect()
torch.cuda.empty_cache()
log("prompt encoded")
pipe.transformer = Flux2Transformer2DModel.from_pretrained(
    MODEL, subfolder="transformer", torch_dtype=torch.bfloat16, device_map="auto", max_memory={0: "4GiB", 1: "6GiB"})
pipe.vae.to("cuda:0")
pipe.set_progress_bar_config(disable=True)
log("model ready")
picture = None
for job in JOBS:
    if time.monotonic() - START > LIMIT_S:
        log("stopped: the time limit is close")
        break
    if job["image"]:
        picture = Image.open(io.BytesIO(base64.b64decode(job["image"]))).convert("RGB")
    result = pipe(image=picture, prompt_embeds=embeds[job["prompt"]], width=1024, height=576, num_inference_steps=4, guidance_scale=1.0,
                  generator=torch.Generator("cpu").manual_seed(job["seed"])).images[0]
    target = OUT / f"{job['id']}.png"
    result.save(target)
    log(f"{job['id']} {result.size} {hashlib.sha256(target.read_bytes()).hexdigest()[:12]}")
log("done")
