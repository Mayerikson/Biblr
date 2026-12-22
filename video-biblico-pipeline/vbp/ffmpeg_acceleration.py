"""Read-only FFmpeg encoder inventory; availability is not hardware qualification."""
from __future__ import annotations
import re
import shutil
import subprocess

ENCODERS = {
    "amd_amf": ("h264_amf", "hevc_amf", "av1_amf"),
    "nvidia_nvenc": ("h264_nvenc", "hevc_nvenc", "av1_nvenc"),
    "intel_qsv": ("h264_qsv", "hevc_qsv", "av1_qsv"),
    "apple_videotoolbox": ("h264_videotoolbox", "hevc_videotoolbox"),
}

def inspect_ffmpeg_encoders(ffmpeg_path: str | None = None, *, timeout_seconds: float = 5.0) -> dict:
    executable = ffmpeg_path or shutil.which("ffmpeg")
    if not executable:
        return {"status":"FFMPEG_NOT_FOUND","encoders":{},"hardware_qualification":"NOT_TESTED"}
    if isinstance(timeout_seconds,bool) or not isinstance(timeout_seconds,(int,float)) or not 0 < timeout_seconds <= 30:
        raise ValueError("timeout must be between 0 and 30 seconds")
    try:
        result = subprocess.run([executable,"-hide_banner","-encoders"],
                                capture_output=True,text=True,timeout=timeout_seconds,
                                check=False,shell=False)
    except (OSError, subprocess.TimeoutExpired):
        return {"status":"FFMPEG_PROBE_FAILED","encoders":{},"hardware_qualification":"NOT_TESTED"}
    if result.returncode != 0:
        return {"status":"FFMPEG_PROBE_FAILED","encoders":{},"hardware_qualification":"NOT_TESTED"}
    available = set(re.findall(r"^\s*[VAS.]\S+\s+(\S+)",result.stdout,re.MULTILINE))
    detected = {vendor:[name for name in names if name in available]
                for vendor,names in ENCODERS.items()}
    return {"status":"ENCODER_INVENTORY_ONLY","encoders":detected,
            "hardware_qualification":"NOT_TESTED",
            "note":"Encoder listed by this FFmpeg build; GPU presence, driver support and successful encoding are not verified."}
