"""Local experimental preview, never an approved production master."""
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from .audio_treatment import plan_treatment
from .pcm_analysis import analyze_pcm
from .audio_analysis import measure_loudness
from .audio_preview_quality import compare_preview
from .audio_match import plan_loudness_match


def render_preview(source: Path, output: Path, *, eq=(), compression=None, cleanup=None, limiter_dbfs=None):
    plan = plan_treatment(eq=eq, compression=compression, cleanup=cleanup, limiter_dbfs=limiter_dbfs)
    if source.suffix != ".wav" or output.suffix != ".wav":
        raise ValueError("expected WAV paths")
    if source.is_symlink() or not source.is_file() or source.stat().st_size > 7_000_000:
        raise ValueError("invalid source")
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        staged = Path(work) / "input.wav"
        candidate = Path(work) / "candidate.wav"
        shutil.copyfile(source, staged)
        before = analyze_pcm(staged)
        original_hash = hashlib.sha256(staged.read_bytes()).hexdigest()
        before_loudness = measure_loudness(staged)
        if plan["status"] == "BYPASS":
            shutil.copyfile(staged, candidate)
        else:
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error",
                            "-protocol_whitelist", "file", "-f", "wav", "-i", str(staged),
                            "-map", "0:a:0", "-af", plan["filter_chain"],
                            "-t", "46", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s24le",
                            str(candidate)], check=True, capture_output=True, timeout=60)
        after = analyze_pcm(candidate)
        if after["samples"] != before["samples"]:
            raise ValueError("preview duration changed")
        after_loudness = measure_loudness(candidate)
        digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
        # Exclusive creation: never overwrite an existing file.
        with output.open("xb") as dest:
            try:
                with candidate.open("rb") as src:
                    shutil.copyfileobj(src, dest)
            except BaseException:
                dest.close()
                output.unlink()
                raise
    return {"status": "REVIEW", "plan": plan, "original_sha256": original_hash,
            "preview_sha256": digest, "before": before, "after": after,
            "before_loudness": before_loudness, "after_loudness": after_loudness,
            "production_approved": False, "loudness_matched": False,
            "peak_protection_verified": (after_loudness.get("status") == "MEASURED" and
                                         after_loudness["true_peak_dbtp"] <= -2),
            "comparison": compare_preview(before, after, before_loudness, after_loudness),
            "listening_match_plan": plan_loudness_match(before_loudness, after_loudness)}
