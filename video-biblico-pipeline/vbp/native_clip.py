"""Bounded local clip preflight; no provider calls or publication approval."""
from pathlib import Path
import json
import re
import subprocess

from .asset_registry import load_registry, RIGHTS
from .state import sha256_file

MAX_BYTES = 256 * 1024 * 1024


def stage_native_clip(ep_dir, relative, destination):
    """Stage exact registered bytes into a caller-owned temporary directory."""
    if not isinstance(relative, str) or not re.fullmatch(r"videos/[A-Za-z0-9_-]+\.mp4", relative):
        raise ValueError("invalid native clip path")
    root = Path(ep_dir).resolve()
    source = root / relative
    if source.parent.is_symlink() or source.is_symlink() or not source.is_file():
        raise ValueError("invalid native clip file")
    entries = [a for a in load_registry(root)["assets"] if a.get("file") == relative]
    if len(entries) != 1:
        raise ValueError("native clip must have one provenance record")
    entry = entries[0]
    if (entry.get("kind") != "video" or entry.get("rights_status") not in RIGHTS - {"NOT_CONFIRMED"}
            or not entry.get("license") or not entry.get("evidence")
            or not (entry.get("source_url") or entry.get("generated_by"))
            or (entry.get("rights_status") == "GENERATED" and not entry.get("model"))):
        raise ValueError("native clip provenance incomplete")
    target = Path(destination)
    with source.open("rb") as inp, target.open("xb") as out:
        remaining = MAX_BYTES
        while chunk := inp.read(1024 * 1024):
            remaining -= len(chunk)
            if remaining < 0:
                raise ValueError("native clip exceeds size limit")
            out.write(chunk)
    digest = sha256_file(target)
    if digest != entry.get("sha256"):
        raise ValueError("native clip hash mismatch")
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height:format=duration", "-of", "json", str(target)],
        capture_output=True, text=True, timeout=30, check=True,
    )
    data = json.loads(proc.stdout)
    streams = data.get("streams", [])
    if len(streams) != 1 or streams[0].get("codec_type") != "video":
        raise ValueError("native clip must contain exactly one silent video stream")
    video = streams[0]
    if video.get("codec_name") != "h264" or not all(
        type(video.get(k)) is int and 1 <= video[k] <= 4096 for k in ("width", "height")
    ):
        raise ValueError("unsupported native clip format")
    duration = float(data.get("format", {}).get("duration", 0))
    if not 0 < duration <= 120:
        raise ValueError("invalid native clip duration")
    return {"sha256": digest, "duration_seconds": duration,
            "width": video["width"], "height": video["height"],
            "artistic_status": "NOT_ASSESSED", "publication_eligible": False}
