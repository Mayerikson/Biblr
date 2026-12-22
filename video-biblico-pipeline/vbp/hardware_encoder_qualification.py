"""Explicit, bounded synthetic encoder smoke test; never processes user media."""
from __future__ import annotations
import shutil
import subprocess

ALLOWED_ENCODERS = {
    "h264_amf", "hevc_amf", "av1_amf",
    "h264_nvenc", "hevc_nvenc", "av1_nvenc",
    "h264_qsv", "hevc_qsv", "av1_qsv",
    "h264_videotoolbox", "hevc_videotoolbox",
}

def qualify_hardware_encoder(encoder: str, *, ffmpeg_path: str | None = None,
                             timeout_seconds: float = 8.0, frames: int = 24) -> dict:
    if encoder not in ALLOWED_ENCODERS:
        raise ValueError("encoder is not in the supported hardware encoder allowlist")
    if isinstance(timeout_seconds,bool) or not isinstance(timeout_seconds,(int,float)) or not 0 < timeout_seconds <= 15:
        raise ValueError("timeout must be between 0 and 15 seconds")
    if type(frames) is not int or not 1 <= frames <= 48:
        raise ValueError("frames must be between 1 and 48")
    executable = ffmpeg_path or shutil.which("ffmpeg")
    if not executable:
        return {"status":"FFMPEG_NOT_FOUND","encoder":encoder,"hardware_qualified":False}
    command = [executable,"-hide_banner","-loglevel","error","-f","lavfi",
               "-i","color=c=black:s=640x360:r=24","-frames:v",str(frames),
               "-an","-c:v",encoder,"-f","null","-"]
    try:
        result = subprocess.run(command,capture_output=True,text=True,
                                timeout=timeout_seconds,check=False,shell=False)
    except subprocess.TimeoutExpired:
        return {"status":"TIMEOUT","encoder":encoder,"hardware_qualified":False}
    except OSError:
        return {"status":"EXECUTION_ERROR","encoder":encoder,"hardware_qualified":False}
    if result.returncode != 0:
        return {"status":"ENCODER_FAILED","encoder":encoder,"hardware_qualified":False,
                "diagnostic":(result.stderr or "")[-1000:]}
    return {"status":"SYNTHETIC_SMOKE_TEST_PASSED","encoder":encoder,
            "frames":frames,"hardware_qualified":True,
            "scope":"synthetic 640x360 encode only; not a quality, throughput or stability benchmark"}
