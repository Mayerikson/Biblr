"""Runs inside a private Kaggle kernel: one still becomes one Wan 2.2 TI2V-5B clip.

animate_kaggle fills SCENE_JSON. The latents are saved before decoding, so a decoding
failure does not throw the GPU time away. No key is used or needed in here.
"""
import gc
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

SCENE = json.loads(r'''__SCENE_JSON__''')
MODEL = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
WIDTH, HEIGHT, FPS, STEPS, GUIDANCE = 1280, 704, 24, 30, 5.0
NEGATIVE = ("static, still picture, frozen, blurry details, soft focus, low quality, jpeg artifacts, overexposed, "
            "deformed hands, extra fingers, fused fingers, disfigured face, morphing, text, subtitles, watermark, "
            "painting, cartoon, moving jar, sliding candle, stretched flame, hands swapping objects, "
            "turning away from the camera, back of the head, camera movement, zoom")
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

raw = urllib.request.urlopen(SCENE["image_url"], timeout=120).read()
if hashlib.sha256(raw).hexdigest() != SCENE["image_sha256"]:
    raise SystemExit("image does not match the approved one")
image = Image.open(io.BytesIO(raw)).convert("RGB")
scale = max(WIDTH / image.width, HEIGHT / image.height)
image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
left, top = (image.width - WIDTH) // 2, (image.height - HEIGHT) // 2
image = image.crop((left, top, left + WIDTH, top + HEIGHT))

# The text encoder alone fills most of a T4, so it runs first and leaves.
snapshot_download(MODEL, local_dir=CACHE, allow_patterns=["model_index.json", "tokenizer/*", "scheduler/*", "text_encoder/*"])
log("text encoder downloaded")
from transformers import AutoTokenizer, UMT5EncoderModel  # noqa: E402

encoder = UMT5EncoderModel.from_pretrained(CACHE / "text_encoder", torch_dtype=torch.bfloat16)
helper = WanImageToVideoPipeline(
    tokenizer=AutoTokenizer.from_pretrained(CACHE / "tokenizer"), text_encoder=encoder.to("cuda:0"), vae=None,
    scheduler=None)
with torch.no_grad():
    positive, negative = helper.encode_prompt(
        SCENE["prompt"], NEGATIVE, do_classifier_free_guidance=True, max_sequence_length=512,
        device=torch.device("cuda:0"))
positive, negative = positive.cpu(), negative.cpu()
del helper, encoder
torch.cuda.empty_cache()
shutil.rmtree(CACHE / "text_encoder")
log("prompt encoded")

snapshot_download(MODEL, local_dir=CACHE, allow_patterns=["transformer/*", "vae/*"])
log("video model downloaded")
vae = AutoencoderKLWan.from_pretrained(CACHE / "vae", torch_dtype=torch.float32)
# At 720p one T4 runs out of memory, so the transformer is split between the two.
transformer = WanTransformer3DModel.from_pretrained(
    CACHE / "transformer", torch_dtype=torch.float16, device_map="auto", max_memory={0: "4GiB", 1: "9GiB"})
pipe = WanImageToVideoPipeline.from_pretrained(
    CACHE, vae=vae.to("cuda:0"), transformer=transformer, text_encoder=None, torch_dtype=torch.float16)
pipe.vae.enable_tiling()
frames_wanted = int(SCENE["duration_s"] * FPS) // 4 * 4 + 1


def progress(_pipe, step, _timestep, values):
    log(f"step {step + 1}/{STEPS}")
    return values


latents = pipe(
    image=image, prompt_embeds=positive.to("cuda:0"), negative_prompt_embeds=negative.to("cuda:0"), height=HEIGHT, width=WIDTH,
    num_frames=frames_wanted, num_inference_steps=STEPS, guidance_scale=GUIDANCE,
    generator=torch.Generator("cpu").manual_seed(SCENE["seed"]), output_type="latent",
    callback_on_step_end=progress).frames
if not torch.isfinite(latents).all():
    raise SystemExit("the model returned invalid numbers")
torch.save(latents.cpu(), OUT / "latents.pt")
log(f"denoised; peak_gb={[round(torch.cuda.max_memory_allocated(i) / 1e9, 1) for i in (0, 1)]}")

pipe.transformer = None
del transformer
gc.collect()
torch.cuda.empty_cache()


def decode(kind, **tiles):
    vae = pipe.vae.to("cuda:0", kind)
    vae.enable_tiling(**tiles)
    shape = (1, vae.config.z_dim, 1, 1, 1)
    mean = torch.tensor(vae.config.latents_mean).view(shape).to("cuda:0")
    std = torch.tensor(vae.config.latents_std).view(shape).to("cuda:0")
    with torch.no_grad():
        clip = vae.decode((latents.to("cuda:0", torch.float32) * std + mean).to(kind), return_dict=False)[0].cpu()
    if not torch.isfinite(clip).all():
        raise RuntimeError("invalid numbers")
    return clip


# Large half-precision tiles are the fast path; the slow settings that worked on farol-001 are the fallback.
video = None
try:
    video = decode(torch.float16, tile_sample_min_height=448, tile_sample_min_width=704,
                   tile_sample_stride_height=352, tile_sample_stride_width=640)
except RuntimeError as error:  # includes running out of memory
    log(f"fast decoding failed: {str(error)[:120]}")
if video is None:
    gc.collect()
    torch.cuda.empty_cache()
    video = decode(torch.float32, tile_sample_min_height=256, tile_sample_min_width=256,
                   tile_sample_stride_height=192, tile_sample_stride_width=192)
frames = ((video[0].cpu().float().clamp(-1, 1) + 1) * 127.5).round().byte().permute(1, 2, 3, 0).numpy()
log(f"decoded {frames.shape}")

target = OUT / f"{SCENE['id']}-kaggle.mp4"
encode = subprocess.Popen(
    ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}",
     "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-pix_fmt", "yuv420p", str(target)],
    stdin=subprocess.PIPE)
encode.communicate(frames.tobytes())
if encode.returncode:
    raise SystemExit("ffmpeg failed")
(OUT / f"{SCENE['id']}-kaggle.json").write_text(json.dumps({
    "schema": "biblr.animate.v1", "id": SCENE["id"], "provider": f"kaggle:{MODEL}", "operation": "image_to_video",
    "seed": SCENE["seed"], "steps": STEPS, "guidance": GUIDANCE, "frames": len(frames),
    "elapsed_s": round(time.monotonic() - START), "video_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
    "image_sha256": SCENE["image_sha256"], "artistic_status": "NOT_ASSESSED", "publication_eligible": False}, indent=1))
log("done")
