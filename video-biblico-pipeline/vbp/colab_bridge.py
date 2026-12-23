"""Experimental Biblr-Colab file exchange contract."""

import hashlib
import json
import re
from pathlib import Path


MODEL_ID = "ltxv-2b-0.9.8-distilled"

MODEL_REVISION = (
    "8984fa25007f376c1a299016d0957a37a2f797bb"
)

WAN_MODEL_ID = "wan2.2-ti2v-5b-q6_k"

# Each entry overrides the shared request fields. The LTX payload must stay
# byte-identical, because stored requests are verified by hash.
MODELS = {
    MODEL_ID: {},
    WAN_MODEL_ID: {
        # Weight files are pinned by the owner's cache manifest, not by a Git revision.
        "revision": "wan-cache-manifest",
        "steps": 20,
        "guidance_scale": 5.0,
        "shift": 8.0,
        "sampler": "uni_pc",
        "scheduler_mode": "simple",
    },
}

MAX_VIDEO_BYTES = 256 * 1024 * 1024


def i2v_parameters():
    return {
        "frame_index": 0,
        "strength": 1.0,
        "image_cond_noise_scale": 0.025,
        "timesteps": [
            1000, 993, 987, 981,
            975, 909, 725, 0.03,
        ],
    }


def i2v_overrides(model):
    if model == MODEL_ID:
        return {
            "scheduler_mode": "i2v_custom_timesteps",
            "conditioning": i2v_parameters(),
        }

    return {"conditioning": {"method": "wan22_start_image", "frame_index": 0}}


def canonical_sha256(payload):
    data = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")

    return hashlib.sha256(data).hexdigest()


def file_sha256(path):
    path = Path(path)

    if path.is_symlink() or not path.is_file():
        raise ValueError("Invalid artifact")

    if not 0 < path.stat().st_size <= MAX_VIDEO_BYTES:
        raise ValueError("Invalid artifact size")

    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for chunk in iter(
            lambda: stream.read(1024 * 1024), b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def build_request(
    request_id,
    prompt,
    *,
    seed=42,
    model=MODEL_ID,
):
    if model not in MODELS:
        raise ValueError("Unknown model")

    if not isinstance(request_id, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{1,80}", request_id
    ):
        raise ValueError("Invalid request ID")

    if not isinstance(prompt, str) or not (
        1 <= len(prompt.strip()) <= 2000
    ):
        raise ValueError("Invalid prompt")

    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("Invalid seed")

    payload = {
        "schema_version": "1.0",
        "request_id": request_id,
        "operation": "text_to_video",
        "provider": "local_colab",
        "model": MODEL_ID,
        "revision": MODEL_REVISION,
        "prompt": prompt.strip(),
        "seed": seed,
        "width": 768,
        "height": 448,
        "frames": 121,
        "fps": 24,
        "steps": 8,
        "guidance_scale": 1.0,
        "decode_timestep": 0.05,
        "decode_noise_scale": 0.025,
        "scheduler_mode": "pipeline_default_sigmas",
        "max_incremental_cost_brl": "0",
        "execution_mode": "manual_experimental",
        "production_authorized": False,
        "publication_eligible": False,
    }

    if model != MODEL_ID:
        for key in ("decode_timestep", "decode_noise_scale"):
            del payload[key]
        payload.update(MODELS[model], model=model)

    return {
        **payload,
        "request_sha256": canonical_sha256(payload),
    }


def validate_request(request):
    expected = build_request(
        request["request_id"],
        request["prompt"],
        seed=request["seed"],
        model=request["model"],
    )

    if request.get("operation") == "image_to_video":
        reference = request["reference_image"]

        if not isinstance(reference, dict):
            raise ValueError("Invalid reference metadata")

        if set(reference) != {"file", "sha256", "bytes"}:
            raise ValueError("Invalid reference fields")

        filename = reference["file"]

        allowed_names = {
            request["request_id"] + "-reference" + suffix
            for suffix in (".png", ".jpg", ".jpeg")
        }

        if filename not in allowed_names:
            raise ValueError("Invalid reference filename")

        if not isinstance(reference["sha256"], str) or not re.fullmatch(
            r"[a-f0-9]{64}", reference["sha256"]
        ):
            raise ValueError("Invalid reference SHA256")

        if type(reference["bytes"]) is not int or not (
            0 < reference["bytes"] <= MAX_VIDEO_BYTES
        ):
            raise ValueError("Invalid reference size")

        expected.pop("request_sha256")
        expected["schema_version"] = "1.1"
        expected["operation"] = "image_to_video"
        expected.update(i2v_overrides(request["model"]))
        expected["reference_image"] = dict(reference)

        expected["request_sha256"] = canonical_sha256(expected)

    if canonical_sha256(request) != canonical_sha256(expected):
        raise ValueError("Request integrity mismatch")

    return expected



def write_request(request, directory):
    request = validate_request(request)

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)

    path = directory / (
        request["request_id"] + ".json"
    )

    with path.open("x", encoding="utf-8") as stream:
        json.dump(
            request,
            stream,
            indent=2,
            ensure_ascii=False,
        )

    return path


def verify_result(request, report, video):
    request = validate_request(request)

    fields = (
        "request_id",
        "request_sha256",
        "provider",
        "model",
        "revision",
        "prompt",
        "seed",
        "width",
        "height",
        "frames",
        "fps",
        "steps",
        "guidance_scale",
        "decode_timestep",
        "decode_noise_scale",
        "scheduler_mode",
    )

    if request["model"] != MODEL_ID:
        fields = tuple(request)

    if request["operation"] == "image_to_video":
        fields += (
            "schema_version",
            "operation",
            "reference_image",
            "conditioning",
        )

    for field in fields:
        if canonical_sha256(report.get(field)) != canonical_sha256(
            request[field]
        ):
            raise ValueError(
                f"Result mismatch: {field}"
            )

    if report.get("publication_eligible") is not False:
        raise PermissionError("Publication must remain blocked")

    video = Path(video)

    if video.name != request["request_id"] + ".mp4":
        raise ValueError("Unexpected video filename")

    digest = file_sha256(video)

    if report.get("sha256") != digest:
        raise ValueError("Video SHA256 mismatch")

    if report.get("bytes") != video.stat().st_size:
        raise ValueError("Video size mismatch")

    return {
        "status": "TRANSFER_INTEGRITY_PASS",
        "request_id": request["request_id"],
        "request_sha256": request["request_sha256"],
        "video_sha256": digest,
        "file": str(video),
        "technical_status": "PENDING_LOCAL_PROBE",
        "artistic_status": "NOT_ASSESSED",
        "commercial_rights": "PENDING_FULL_VERIFICATION",
        "production_authorized": False,
        "publication_eligible": False,
    }
def build_i2v_request(
    request_id,
    prompt,
    reference_image,
    *,
    seed=42,
    model=MODEL_ID,
):
    reference = Path(reference_image)

    if reference.suffix.lower() not in (".png", ".jpg", ".jpeg"):
        raise ValueError("Unsupported reference image format")

    inspect_reference_image(reference)
    digest = file_sha256(reference)

    payload = build_request(
        request_id,
        prompt,
        seed=seed,
        model=model,
    )

    payload.pop("request_sha256")
    payload["schema_version"] = "1.1"
    payload["operation"] = "image_to_video"
    payload.update(i2v_overrides(model))

    payload["reference_image"] = {
        "file": request_id + "-reference" + reference.suffix.lower(),
        "sha256": digest,
        "bytes": reference.stat().st_size,
    }

    return {
        **payload,
        "request_sha256": canonical_sha256(payload),
    }


def validate_reference_image(request, reference_image):
    request = validate_request(request)

    if request["operation"] != "image_to_video":
        raise ValueError("I2V request required")

    reference = Path(reference_image)
    expected = request["reference_image"]

    if reference.name != expected["file"]:
        raise ValueError("Reference filename mismatch")

    if file_sha256(reference) != expected["sha256"]:
        raise ValueError("Reference SHA256 mismatch")

    if reference.stat().st_size != expected["bytes"]:
        raise ValueError("Reference size mismatch")

    inspect_reference_image(reference)
    return reference
def inspect_reference_image(reference_image):
    from PIL import Image

    reference = Path(reference_image)

    file_sha256(reference)

    if reference.stat().st_size > 20 * 1024 * 1024:
        raise ValueError("Reference image exceeds 20 MiB")

    expected_formats = {
        ".png": "PNG",
        ".jpg": "JPEG",
        ".jpeg": "JPEG",
    }

    expected_format = expected_formats.get(
        reference.suffix.lower()
    )

    if expected_format is None:
        raise ValueError("Unsupported reference image format")

    try:
        with Image.open(reference) as image:
            if image.format != expected_format:
                raise ValueError("Reference format mismatch")

            if image.size != (768, 448):
                raise ValueError(
                    "Reference must be 768x448"
                )

            if getattr(image, "n_frames", 1) != 1:
                raise ValueError("Animated reference not supported")

            image.verify()

        with Image.open(reference) as image:
            image.load()

            if image.mode != "RGB":
                raise ValueError("Reference must use RGB mode")

    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid reference image content") from exc

    return {
        "width": 768,
        "height": 448,
        "format": expected_format,
        "mode": "RGB",
    }
