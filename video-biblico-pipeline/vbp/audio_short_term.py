"""Read-only short-term LUFS via FFmpeg EBU R128, sampled once per second."""
import math
import re
import subprocess
from pathlib import Path


def parse_short_term(stderr: str) -> dict:
    points = []
    for line in stderr.splitlines():
        match = re.search(r"\bt:\s*([\d.]+)\s+TARGET:.*?\bS:\s*(-?[\d.]+|[-+]?inf)\s+", line)
        if not match:
            continue
        t, value = map(float, match.groups())
        if not math.isfinite(t) or not 3 <= t <= 45:
            continue
        if points and t - points[-1]["time_s"] < 0.999:
            continue
        points.append({"time_s": t, "lufs": value if math.isfinite(value) and value > -120 else None})
    return {"status": "MEASURED" if any(p["lufs"] is not None for p in points) else "REVIEW",
            "window_s": 3, "points": points}


def measure_short_term(path: Path) -> dict:
    if path.suffix != ".wav":
        raise ValueError("expected staged WAV")
    try:
        proc = subprocess.run(
            ["ffmpeg", "-nostdin", "-hide_banner", "-v", "info",
             "-protocol_whitelist", "file", "-f", "wav", "-t", "45",
             "-i", str(path), "-map", "0:a:0", "-af", "ebur128=framelog=info",
             "-f", "null", "-"], capture_output=True, timeout=60)
        if proc.returncode:
            return {"status": "UNAVAILABLE", "points": []}
        return parse_short_term(proc.stderr.decode("utf-8", errors="replace"))
    except (OSError, subprocess.SubprocessError):
        return {"status": "UNAVAILABLE", "points": []}
