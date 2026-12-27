"""Offline Wan004 evidence validation adapted from OI e833ecc/validar004_v2.py.

This is a benchmark-specific laboratory check, not a production quality gate.
"""

import hashlib
import json
import re
import subprocess
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

SEEDS = (22, 23, 24)
RAW_HASH = re.compile(r"[0-9a-f]{64}")
PIXEL_HASH = re.compile(r"SHA256=[0-9a-f]{64}")


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _positive(value):
    _require(type(value) in (int, float), "Expected numeric time")
    number = Decimal(str(value))
    _require(number.is_finite() and number > 0, "Invalid time")
    return number


def _jobs(report):
    _require(isinstance(report, dict), "Expected benchmark report")
    _require(report.get("benchmark_id") == "wan-benchmark-004"
             and report.get("baseline_id") == "wan-benchmark-003"
             and report.get("status") == "PASS"
             and report.get("rendered") is True
             and report.get("weights_downloaded") is True
             and report.get("missing_classes") == [], "Unexpected benchmark declaration")
    total = _positive(report.get("total_seconds"))
    jobs = report.get("jobs")
    _require(isinstance(jobs, list) and len(jobs) == len(SEEDS), "Expected three jobs")
    times, prompts = [], set()
    for seed, job in zip(SEEDS, jobs):
        _require(isinstance(job, dict) and type(job.get("seed")) is int
                 and job["seed"] == seed, "Unexpected seed")
        prompt = job.get("prompt_id")
        _require(isinstance(prompt, str) and bool(prompt.strip())
                 and prompt == prompt.strip() and prompt not in prompts, "Invalid prompt ID")
        prompts.add(prompt)
        cache = job.get("cached")
        _require(isinstance(cache, list) and all(type(node) in (str, int) for node in cache)
                 and "8" not in {str(node).strip() for node in cache}, "Invalid cache declaration")
        _require(type(job.get("output_bytes")) is int and job["output_bytes"] > 0,
                 "Invalid byte count")
        for field, pattern in (("sha256", RAW_HASH), ("pixels", PIXEL_HASH)):
            value = job.get(field)
            _require(isinstance(value, str) and pattern.fullmatch(value), "Invalid digest")
        times.append(_positive(job.get("inference_seconds")))
    _require(sum(map(Fraction, times)) <= Fraction(total), "Invalid total time")
    return jobs


def _run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True,
                          timeout=120).stdout.strip()


def measure_pixels(path: Path) -> str:
    """Inspect/decode a trusted local MP4. No provider, writing or GPU involved."""
    _require(path.is_file() and not path.is_symlink(), "Expected regular clip file")
    source = ("-protocol_whitelist", "file,pipe", "-f", "mov")
    data = json.loads(_run("ffprobe", "-v", "error", *source, "-count_frames",
                           "-show_streams", "-of", "json", str(path.resolve())))
    streams = data.get("streams")
    _require(isinstance(streams, list) and len(streams) == 1, "Unexpected streams")
    v = streams[0]
    try:
        valid = ((v["codec_type"], v["codec_name"], v["width"], v["height"],
                  int(v["nb_read_frames"]), Fraction(v["avg_frame_rate"]))
                 == ("video", "h264", 832, 480, 65, 24)
                 and abs(Fraction(v["duration"]) - Fraction(65, 24)) < Fraction(1, 1000))
    except (KeyError, ValueError, ZeroDivisionError, TypeError):
        valid = False
    _require(valid, "Unexpected Wan004 format")
    digest = _run("ffmpeg", "-nostdin", "-v", "error", "-xerror", *source,
                  "-i", str(path.resolve()), "-map", "0:v:0", "-f", "hash",
                  "-hash", "sha256", "-")
    _require(PIXEL_HASH.fullmatch(digest), "Invalid decoded digest")
    return digest


def _file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def validate_wan004(root: Path, report: dict) -> dict:
    """Check manifest and three local clips under a stable trusted directory."""
    jobs = _jobs(report)
    root = Path(root).resolve(strict=True)
    _require(root.is_dir(), "Missing benchmark directory")
    seen, checked = set(), []
    for job in jobs:
        seed = job["seed"]
        path = root / f"wan-benchmark-004-{seed}.mp4"
        _require(not path.is_symlink() and path.is_file(), "Missing or unsafe clip")
        _require(path.stat().st_size == job["output_bytes"]
                 and _file_digest(path) == job["sha256"], "Clip integrity mismatch")
        pixels = measure_pixels(path)
        _require(pixels == job["pixels"] and pixels not in seen, "Decoded digest mismatch or duplicate")
        _require(_file_digest(path) == job["sha256"], "Clip changed during validation")
        seen.add(pixels)
        checked.append({"seed": seed, "sha256": job["sha256"], "pixels": pixels})
    return {"technical_status": "PASS", "clips": checked,
            "motion_status": "NOT_ASSESSED", "weights_residency": "NOT_VERIFIED",
            "human_review_required": True, "publication_eligible": False}
