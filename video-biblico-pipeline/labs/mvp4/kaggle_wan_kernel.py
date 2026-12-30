"""Runs inside a private Kaggle kernel: approved stills become Wan 2.2 TI2V-5B clips.

animate_kaggle fills JOBS_JSON. A job without an image continues from the last frame of the
job before it. Every clip is written as soon as it is ready, so a late failure keeps the
earlier ones. No key is used or needed in here.
"""
import base64
import gc
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

JOBS = json.loads(r'''__JOBS_JSON__''')
LIMIT_S = __LIMIT_S__
MODEL = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
WIDTH, HEIGHT, FPS, STEPS, GUIDANCE = 1280, 704, 24, 30, 5.0
NEGATIVE = ("static, still picture, frozen, blurry details, soft focus, low quality, jpeg artifacts, overexposed, "
            "deformed hands, extra fingers, fused fingers, disfigured face, morphing, text, subtitles, watermark, "
            "painting, cartoon, objects sliding, stretched flame, hands swapping objects, "
            "cloudy eyes, white eyes, blind eye, crossed eyes, turning away from the camera, back of the head, camera movement, zoom")
OUT, CACHE = Path("/kaggle/working"), Path("/tmp/model")
START = time.monotonic()


def log(message):
    print(f"[{time.monotonic() - START:7.0f}s] {message}", flush=True)


subprocess.run([sys.executable, "-m", "pip", "install", "-q", "diffusers==0.44.0", "ftfy"], check=True)

os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
import torch  # noqa: E402
from diffusers import AutoencoderKLWan, WanImageToVideoPipeline, WanTransformer3DModel  # noqa: E402
from huggingface_hub import snapshot_download  # noqa: E402
from PIL import Image  # noqa: E402

log(f"gpus={[torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]} "
    f"torch={torch.__version__} free_tmp_gb={shutil.disk_usage('/tmp').free / 1e9:.0f}")


def fit(picture):
    picture = picture.convert("RGB")
    scale = max(WIDTH / picture.width, HEIGHT / picture.height)
    picture = picture.resize((round(picture.width * scale), round(picture.height * scale)), Image.LANCZOS)
    left, top = (picture.width - WIDTH) // 2, (picture.height - HEIGHT) // 2
    return picture.crop((left, top, left + WIDTH, top + HEIGHT))


# The text encoder alone fills most of a T4, so it runs first and leaves.
snapshot_download(MODEL, local_dir=CACHE, allow_patterns=["model_index.json", "tokenizer/*", "scheduler/*", "text_encoder/*"])
log("text encoder downloaded")
from transformers import AutoTokenizer, UMT5EncoderModel  # noqa: E402

encoder = UMT5EncoderModel.from_pretrained(CACHE / "text_encoder", torch_dtype=torch.bfloat16)
helper = WanImageToVideoPipeline(
    tokenizer=AutoTokenizer.from_pretrained(CACHE / "tokenizer"), text_encoder=encoder.to("cuda:0"), vae=None,
    scheduler=None)
with torch.no_grad():
    prompts = [
        [part.cpu() for part in helper.encode_prompt(
            job["prompt"], NEGATIVE, do_classifier_free_guidance=True, max_sequence_length=512,
            device=torch.device("cuda:0"))]
        for job in JOBS]
del helper, encoder
torch.cuda.empty_cache()
shutil.rmtree(CACHE / "text_encoder")
log(f"{len(prompts)} prompts encoded")

snapshot_download(MODEL, local_dir=CACHE, allow_patterns=["transformer/*", "vae/*"])
log("video model downloaded")
vae = AutoencoderKLWan.from_pretrained(CACHE / "vae", torch_dtype=torch.float32)
# At 720p one T4 runs out of memory, so the transformer is split between the two.
transformer = WanTransformer3DModel.from_pretrained(
    CACHE / "transformer", torch_dtype=torch.float16, device_map="auto", max_memory={0: "4GiB", 1: "9GiB"})
pipe = WanImageToVideoPipeline.from_pretrained(
    CACHE, vae=vae.to("cuda:0"), transformer=transformer, text_encoder=None, torch_dtype=torch.float16)
pipe.set_progress_bar_config(disable=True)


def progress(_pipe, step, _timestep, values):
    if step % 5 == 4:
        log(f"  step {step + 1}/{STEPS}")
    return values


def decode(latents, kind, tile, stride):
    vae = pipe.vae.to("cuda:0", kind)
    vae.enable_tiling(*tile, *stride)
    shape = (1, vae.config.z_dim, 1, 1, 1)
    mean = torch.tensor(vae.config.latents_mean).view(shape).to("cuda:0")
    std = torch.tensor(vae.config.latents_std).view(shape).to("cuda:0")
    with torch.no_grad():
        clip = vae.decode((latents.to("cuda:0", torch.float32) * std + mean).to(kind), return_dict=False)[0].cpu()
    if not torch.isfinite(clip).all():
        raise RuntimeError("invalid numbers")
    return clip


# Fast settings first; the last line is the slow one that worked on the first clip.
DECODING = [
    (torch.float16, (448, 704), (352, 640)),
    (torch.float16, (256, 256), (192, 192)),
    (torch.float32, (256, 256), (192, 192)),
]


def animate(image, prompt, job):
    pipe.vae.to("cuda:0", torch.float32)
    pipe.vae.enable_tiling(256, 256, 192, 192)
    latents = pipe(
        image=image, prompt_embeds=prompt[0].to("cuda:0"), negative_prompt_embeds=prompt[1].to("cuda:0"),
        height=HEIGHT, width=WIDTH, num_frames=job["frames"], num_inference_steps=STEPS, guidance_scale=GUIDANCE,
        generator=torch.Generator("cpu").manual_seed(job["seed"]), output_type="latent",
        callback_on_step_end=progress).frames
    if not torch.isfinite(latents).all():
        raise RuntimeError("the model returned invalid numbers")
    while DECODING:
        gc.collect()
        torch.cuda.empty_cache()
        try:
            video = decode(latents, *DECODING[0])
            break
        except RuntimeError as error:  # includes running out of memory
            log(f"  decoding option refused: {str(error)[:120]}")
            DECODING.pop(0)
    else:
        raise RuntimeError("no decoding option worked")
    return ((video[0].float().clamp(-1, 1) + 1) * 127.5).round().byte().permute(1, 2, 3, 0).numpy()


def write(frames, target):
    encode = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-pix_fmt", "yuv420p", str(target)],
        stdin=subprocess.PIPE)
    encode.communicate(frames.tobytes())
    if encode.returncode:
        raise RuntimeError("ffmpeg failed")


last_frame, slowest = None, 0.0
for job, prompt in zip(JOBS, prompts):
    if time.monotonic() - START + slowest * 1.1 > LIMIT_S:
        log(f"stopped before {job['id']}: the time limit is close")
        break
    began = time.monotonic()
    log(f"{job['id']}: {job['frames']} frames")
    if job["image"]:
        picture = fit(Image.open(io.BytesIO(base64.b64decode(job["image"]))))
    else:
        picture = Image.fromarray(last_frame)
    frames = animate(picture, prompt, job)
    last_frame = frames[-1]
    target = OUT / f"{job['id']}.mp4"
    write(frames, target)
    slowest = max(slowest, time.monotonic() - began)
    (OUT / f"{job['id']}.json").write_text(json.dumps({
        "schema": "biblr.animate.v1", "id": job["id"], "provider": f"kaggle:{MODEL}", "operation": "image_to_video",
        "seed": job["seed"], "steps": STEPS, "guidance": GUIDANCE, "frames": len(frames),
        "elapsed_s": round(time.monotonic() - began), "video_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "image_sha256": job["image_sha256"], "artistic_status": "NOT_ASSESSED", "publication_eligible": False}, indent=1))
    log(f"{job['id']}: ready in {slowest:.0f}s; peak_gb="
        f"{[round(torch.cuda.max_memory_allocated(i) / 1e9, 1) for i in (0, 1)]}")
log("done")
