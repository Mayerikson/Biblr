"""Isolated experimental LTX video generation worker."""

import argparse
import json
import time
from pathlib import Path

from vbp.colab_bridge import (
    validate_request,
    validate_reference_image,
    file_sha256,
)
from vbp.colab_probe import validate_local_video


def generate(
    request_path,
    embedding_path,
    output_dir,
    model_root,
):
    started = time.monotonic()

    request = validate_request(
        json.loads(
            Path(request_path).read_text(encoding="utf-8")
        )
    )

    output_dir = Path(output_dir)
    model_root = Path(model_root)

    request_id = request["request_id"]

    is_i2v = request["operation"] == "image_to_video"

    conditioning = {}

    if is_i2v:
        from PIL import Image

        reference = (
            Path(request_path).parent
            / request["reference_image"]["file"]
        )

        validate_reference_image(
            request,
            reference,
        )

        with Image.open(reference) as image:
            reference_image = image.copy()

        validate_reference_image(
            request,
            reference,
        )

        conditioning = {
            "image": reference_image,
            **request["conditioning"],
        }

    output = output_dir / f"{request_id}.mp4"
    report_path = output_dir / f"{request_id}.json"

    if output.exists() or report_path.exists():
        raise FileExistsError("Output already exists")

    import torch

    from safetensors import safe_open
    from safetensors.torch import load_file

    from diffusers import (
        LTXVideoTransformer3DModel,
        AutoencoderKLLTXVideo,
        LTXPipeline,
        FlowMatchEulerDiscreteScheduler,
    )

    from diffusers.utils import export_to_video

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")

    free_gib = torch.cuda.mem_get_info()[0] / 1024**3

    if free_gib < 12:
        raise RuntimeError("Insufficient GPU memory")

    with safe_open(
        str(embedding_path),
        framework="pt",
        device="cpu",
    ) as file:
        digest = file.metadata()["request_sha256"]

    if digest != request["request_sha256"]:
        raise ValueError("Embedding request mismatch")

    data = load_file(str(embedding_path))

    embeddings = data["prompt_embeds"]
    mask = data["prompt_attention_mask"]

    if tuple(embeddings.shape) != (1, 128, 4096):
        raise ValueError("Invalid embedding shape")

    if tuple(mask.shape) != (1, 128):
        raise ValueError("Invalid attention mask shape")

    if not torch.isfinite(embeddings).all().item():
        raise ValueError("Non-finite embeddings")

    model_path = model_root / (
        "ltx/ltxv-2b-0.9.8-distilled.safetensors"
    )

    if not model_path.is_file():
        raise FileNotFoundError(model_path)

    torch.cuda.reset_peak_memory_stats()

    transformer = (
        LTXVideoTransformer3DModel.from_single_file(
            str(model_path),
            torch_dtype=torch.float16,
            local_files_only=True,
        ).to("cuda").eval()
    )

    vae = AutoencoderKLLTXVideo.from_single_file(
        str(model_path),
        torch_dtype=torch.float16,
        local_files_only=True,
    ).to("cuda").eval()

    vae.enable_tiling()

    scheduler = FlowMatchEulerDiscreteScheduler(
        use_dynamic_shifting=False,
        shift_terminal=None,
    )

    pipeline_class = LTXPipeline

    if is_i2v:
        from diffusers import LTXConditionPipeline

        pipeline_class = LTXConditionPipeline

    pipe = pipeline_class(
        scheduler=scheduler,
        vae=vae,
        text_encoder=None,
        tokenizer=None,
        transformer=transformer,
    )

    pipe.set_progress_bar_config(disable=False)

    generation_start = time.monotonic()

    with torch.inference_mode():
        result = pipe(
            prompt_embeds=embeddings.to(
                device="cuda",
                dtype=torch.float16,
            ),
            prompt_attention_mask=mask.to("cuda"),
            height=request["height"],
            width=request["width"],
            num_frames=request["frames"],
            frame_rate=request["fps"],
            num_inference_steps=request["steps"],
            guidance_scale=request["guidance_scale"],
            decode_timestep=request["decode_timestep"],
            decode_noise_scale=request["decode_noise_scale"],
            generator=torch.Generator(
                device="cuda"
            ).manual_seed(request["seed"]),
            output_type="pil",
            **conditioning,
        )

    torch.cuda.synchronize()

    generation_seconds = (
        time.monotonic() - generation_start
    )

    frames = result.frames[0]

    if len(frames) != request["frames"]:
        raise ValueError("Unexpected generated frame count")

    export_to_video(
        frames,
        str(output),
        fps=request["fps"],
    )

    report = {
        **request,
        "status": "COMPLETED",
        "file": output.name,
        "sha256": file_sha256(output),
        "bytes": output.stat().st_size,
        "generation_seconds": round(
            generation_seconds, 2
        ),
        "peak_gpu_gib": round(
            torch.cuda.max_memory_allocated() / 1024**3,
            2,
        ),
        "timesteps": (
            pipe.scheduler.timesteps.cpu().tolist()
        ),
        "sigmas": (
            pipe.scheduler.sigmas.cpu().tolist()
        ),
    }

    if is_i2v:
        report["conditioning_evidence"] = {
            "pipeline": "LTXConditionPipeline",
            "reference_sha256": (
                request["reference_image"]["sha256"]
            ),
            "frame_index": 0,
            "strength": 1.0,
            "image_cond_noise_scale": 0.025,
            "requested_timesteps": conditioning["timesteps"],
        }

    validation = validate_local_video(
        request,
        report,
        output,
    )

    report.update({
        "actual_duration": validation["duration"],
        "decoded_frames": validation["frames"],
        "codec": validation["codec"],
        "pixel_format": validation["pixel_format"],
        "full_decode": validation["full_decode"],
        "technical_status": validation["technical_status"],
        "artistic_status": "NOT_ASSESSED",
        "commercial_rights": "PENDING_FULL_VERIFICATION",
        "production_authorized": False,
        "publication_eligible": False,
        "total_seconds": round(
            time.monotonic() - started, 2
        ),
    })

    with report_path.open("x", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False,
        )

    print("BIBLR_LTX_WORKER_PASS", flush=True)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("request", type=Path)
    parser.add_argument("embeddings", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("model_root", type=Path)

    args = parser.parse_args()

    generate(
        args.request,
        args.embeddings,
        args.output_dir,
        args.model_root,
    )


if __name__ == "__main__":
    main()
