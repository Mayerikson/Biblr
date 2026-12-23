"""Experimental Biblr-Colab file exchange contract."""

import hashlib
import json
import re
from pathlib import Path


MODEL_ID = "ltxv-2b-0.9.8-distilled"

MODEL_REVISION = (
    "8984fa25007f376c1a299016d0957a37a2f797bb"
)

MAX_VIDEO_BYTES = 256 * 1024 * 1024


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
):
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

    return {
        **payload,
        "request_sha256": canonical_sha256(payload),
    }


def validate_request(request):
    expected = build_request(
        request["request_id"],
        request["prompt"],
        seed=request["seed"],
    )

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
