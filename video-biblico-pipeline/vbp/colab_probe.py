"""Independent technical validation of experimental Colab video assets."""

import json
import math
import subprocess

from fractions import Fraction
from pathlib import Path

from .colab_bridge import verify_result, file_sha256


def validate_local_video(request, report, video):
    """Verify transfer integrity, metadata and full video decoding.

    Technical validation does not establish artistic acceptance,
    commercial rights or production authorization.
    """

    receipt = verify_result(request, report, video)

    if report.get("production_authorized") is not False:
        raise PermissionError("Production must remain blocked")

    for field in (
        "operation",
        "execution_mode",
        "max_incremental_cost_brl",
        "schema_version",
    ):
        if report.get(field) != request[field]:
            raise ValueError(f"Result mismatch: {field}")

    video = Path(video).resolve()

    probe = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_streams",
            "-show_format",
            "-count_frames",
            "-of", "json",
            str(video),
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )

    metadata = json.loads(probe.stdout)

    streams = metadata.get("streams", [])

    if len(streams) != 1:
        raise ValueError("Expected exactly one video stream")

    stream = streams[0]

    expected = {
        "codec_type": "video",
        "codec_name": "h264",
        "pix_fmt": "yuv420p",
        "width": request["width"],
        "height": request["height"],
    }

    for field, value in expected.items():
        if stream.get(field) != value:
            raise ValueError(f"Invalid video metadata: {field}")

    if Fraction(stream["avg_frame_rate"]) != request["fps"]:
        raise ValueError("Invalid frame rate")

    if int(stream["nb_read_frames"]) != request["frames"]:
        raise ValueError("Invalid frame count")

    duration = float(metadata["format"]["duration"])

    expected_duration = request["frames"] / request["fps"]

    if (
        not math.isfinite(duration)
        or abs(duration - expected_duration) > 0.05
    ):
        raise ValueError("Invalid video duration")

    subprocess.run(
        [
            "ffmpeg",
            "-v", "error",
            "-xerror",
            "-i", str(video),
            "-f", "null", "-",
        ],
        capture_output=True,
        check=True,
        timeout=60,
    )

    if file_sha256(video) != receipt["video_sha256"]:
        raise ValueError("Video changed during validation")

    return {
        **receipt,
        "status": "LOCAL_TECHNICAL_PASS",
        "technical_status": "TECHNICAL_PASS",
        "codec": stream["codec_name"],
        "pixel_format": stream["pix_fmt"],
        "width": stream["width"],
        "height": stream["height"],
        "frames": int(stream["nb_read_frames"]),
        "fps": request["fps"],
        "duration": duration,
        "full_decode": "PASS",
        "artistic_status": "NOT_ASSESSED",
        "commercial_rights": "PENDING_FULL_VERIFICATION",
        "production_authorized": False,
        "publication_eligible": False,
    }
