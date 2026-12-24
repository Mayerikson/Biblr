"""Isolated Wan 2.2 TI2V-5B worker: drives a local ComfyUI, no external calls."""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from vbp.colab_bridge import (
    WAN_MODEL_ID,
    file_sha256,
    validate_reference_image,
    validate_request,
)
from vbp.colab_probe import validate_local_video

UNET = "Wan2.2-TI2V-5B-Q6_K.gguf"
TEXT_ENCODER = "umt5_xxl_fp8_e4m3fn_scaled.safetensors"
VAE = "wan2.2_vae.safetensors"
URL = "http://127.0.0.1:8188"
NEGATIVE = (
    "duplicated objects, disappearing objects, extra limbs, morphing, "
    "text, watermark, flicker, low quality"
)


def build_workflow(request):
    """Same settings as the historical K04 runs."""
    node = lambda kind, **inputs: {"class_type": kind, "inputs": inputs}

    workflow = {
        "unet": node("UnetLoaderGGUF", unet_name=UNET),
        "clip": node("CLIPLoader", clip_name=TEXT_ENCODER, type="wan", device="default"),
        "vae": node("VAELoader", vae_name=VAE),
        "shift": node("ModelSamplingSD3", model=["unet", 0], shift=request["shift"]),
        "positive": node("CLIPTextEncode", clip=["clip", 0], text=request["prompt"]),
        "negative": node("CLIPTextEncode", clip=["clip", 0], text=NEGATIVE),
        "latent": node(
            "Wan22ImageToVideoLatent", vae=["vae", 0], width=request["width"],
            height=request["height"], length=request["frames"], batch_size=1,
        ),
        "sampler": node(
            "KSampler", model=["shift", 0], positive=["positive", 0],
            negative=["negative", 0], latent_image=["latent", 0], seed=request["seed"],
            steps=request["steps"], cfg=request["guidance_scale"],
            sampler_name=request["sampler"], scheduler=request["scheduler_mode"], denoise=1.0,
        ),
        "decode": node("VAEDecode", samples=["sampler", 0], vae=["vae", 0]),
        "save": node("SaveImage", images=["decode", 0], filename_prefix="frame"),
    }

    if request["operation"] == "image_to_video":
        workflow["reference"] = node("LoadImage", image=request["reference_image"]["file"])
        workflow["latent"]["inputs"]["start_image"] = ["reference", 0]

    return workflow


def call(path, payload=None, timeout=30):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        URL + path, data=body, headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def wait(check, seconds, server, pause=2):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise RuntimeError("ComfyUI stopped unexpectedly")
        try:
            value = check()
            if value:
                return value
        except (urllib.error.URLError, ConnectionError):
            pass
        time.sleep(pause)
    raise TimeoutError("ComfyUI timeout")


def encode_frames(folder, output, request):
    frames = sorted(folder.rglob("frame_*.png"))

    if len(frames) != request["frames"]:
        raise RuntimeError(f"Expected {request['frames']} frames, got {len(frames)}")

    for index, frame in enumerate(frames):
        frame.rename(folder / f"biblr-{index:05d}.png")

    subprocess.run(
        ["ffmpeg", "-v", "error", "-framerate", str(request["fps"]),
         "-i", str(folder / "biblr-%05d.png"), "-c:v", "libx264", "-crf", "14",
         "-pix_fmt", "yuv420p", "-an", str(output)],
        check=True, timeout=300,
    )


def generate(request_path, output_dir, model_root, comfy_root):
    started = time.monotonic()
    request = validate_request(json.loads(Path(request_path).read_text(encoding="utf-8")))

    if request["model"] != WAN_MODEL_ID:
        raise ValueError("Wan request required")

    output_dir, model_root, comfy_root = map(Path, (output_dir, model_root, comfy_root))
    request_id = request["request_id"]
    output = output_dir / (request_id + ".mp4")
    report_path = output_dir / (request_id + ".json")

    if output.exists() or report_path.exists():
        raise FileExistsError("Output already exists")

    if not (comfy_root / "main.py").is_file():
        raise RuntimeError("ComfyUI not found")

    if request["operation"] == "image_to_video":
        validate_reference_image(
            request, Path(request_path).parent / request["reference_image"]["file"])

    folder = output_dir / "comfy"
    folder.mkdir()
    paths = output_dir / "models.yaml"
    paths.write_text(json.dumps({"biblr": {
        "base_path": str(model_root / "wan"), "unet": "unet",
        "text_encoders": "text_encoders", "vae": "vae",
    }}), encoding="utf-8")  # JSON is valid YAML

    server = subprocess.Popen(
        [sys.executable, "main.py", "--listen", "127.0.0.1", "--port", "8188", "--lowvram",
         "--disable-auto-launch", "--input-directory", str(Path(request_path).parent),
         "--output-directory", str(folder), "--extra-model-paths-config", str(paths)],
        cwd=comfy_root,
    )

    try:
        wait(lambda: call("/system_stats"), 180, server)
        prompt_id = call("/prompt", {"prompt": build_workflow(request)})["prompt_id"]
        generation = time.monotonic()
        entry = wait(lambda: call("/history/" + prompt_id).get(prompt_id), 1200, server, 5)
        if entry["status"]["status_str"] != "success":
            raise RuntimeError("ComfyUI workflow failed")
        generation_seconds = time.monotonic() - generation
    finally:
        server.terminate()
        try:
            server.wait(30)
        except subprocess.TimeoutExpired:
            server.kill()

    encode_frames(folder, output, request)

    report = {
        **request,
        "status": "COMPLETED",
        "file": output.name,
        "sha256": file_sha256(output),
        "bytes": output.stat().st_size,
        "generation_seconds": round(generation_seconds, 2),
    }

    if request["operation"] == "image_to_video":
        report["conditioning_evidence"] = {
            "pipeline": "Wan22ImageToVideoLatent",
            "reference_sha256": request["reference_image"]["sha256"],
            "frame_index": 0,
        }

    validation = validate_local_video(request, report, output)
    report.update(
        actual_duration=validation["duration"],
        technical_status=validation["technical_status"],
        artistic_status="NOT_ASSESSED",
        commercial_rights="PENDING_FULL_VERIFICATION",
        total_seconds=round(time.monotonic() - started, 2),
    )

    with report_path.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)

    print("BIBLR_WAN_WORKER_PASS", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("request", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("model_root", type=Path)
    args = parser.parse_args()
    generate(args.request, args.output_dir, args.model_root,
             os.environ.get("BIBLR_COMFYUI_ROOT", "/content/ComfyUI"))


if __name__ == "__main__":
    main()
