"""Read-only measurements for staged benchmark audio."""
import json
import math
import re
import subprocess
from pathlib import Path


def parse_loudness(stderr: str) -> dict:
    blocks = re.findall(r"\{[^{}]*\}", stderr)
    for block in reversed(blocks):
        try:
            data = json.loads(block)
            values = {}
            for key, field in (("input_i", "integrated_lufs"),
                               ("input_tp", "true_peak_dbtp"),
                               ("input_lra", "loudness_range_lu")):
                value = float(data[key])
                values[field] = value if math.isfinite(value) else None
            return {"status": "MEASURED" if all(v is not None for v in values.values())
                    else "REVIEW", **values}
        except (ValueError, KeyError, TypeError, OverflowError):
            continue
    return {"status": "UNAVAILABLE"}


def measure_loudness(path: Path) -> dict:
    """Measure at most 46 seconds of an already staged WAV/MP3, never modify it."""
    if path.suffix not in (".wav", ".mp3"):
        raise ValueError("unsupported audio format")
    try:
        proc = subprocess.run(
            ["ffmpeg", "-nostdin", "-hide_banner", "-v", "info",
             "-protocol_whitelist", "file", "-f", path.suffix[1:],
             "-t", "46", "-i", str(path), "-map", "0:a:0",
             "-af", "loudnorm=I=-23:TP=-2:LRA=7:print_format=json",
             "-f", "null", "-"], capture_output=True, timeout=60)
        if proc.returncode:
            return {"status": "UNAVAILABLE"}
        return parse_loudness(proc.stderr.decode("utf-8", errors="replace"))
    except (OSError, subprocess.SubprocessError):
        return {"status": "UNAVAILABLE"}
