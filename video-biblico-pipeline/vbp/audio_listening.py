"""Explicit offline A/B listening copies; no production approval."""
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from .audio_analysis import measure_loudness
from .audio_match import plan_loudness_match
from .pcm_analysis import analyze_pcm
from .audio_preview_quality import compare_preview


def render_listening_pair(a: Path, b: Path, output: Path) -> dict:
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        root = Path(work)
        sources = []
        for label, path in (("a", a), ("b", b)):
            if path.suffix != ".wav" or path.is_symlink() or not path.is_file() or path.stat().st_size > 7_000_000:
                raise ValueError("invalid listening source")
            staged = root / (label + "-source.wav")
            shutil.copyfile(path, staged)
            pcm = analyze_pcm(staged)
            sources.append((label, staged, pcm, measure_loudness(staged)))
        plan = plan_loudness_match(sources[0][3], sources[1][3])
        if plan["status"] != "CANDIDATE":
            return {"status": "REVIEW", "plan": plan, "matched_verified": False}
        results = []
        for label, staged, pcm, _ in sources:
            candidate = root / (label + ".wav")
            gain = plan["gain_" + label + "_db"]
            if gain == 0:
                shutil.copyfile(staged, candidate)
            else:
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error",
                                "-protocol_whitelist", "file", "-f", "wav", "-i", str(staged),
                                "-map", "0:a:0", "-af", f"volume={gain:.8g}dB",
                                "-t", "46", "-ac", "1", "-ar", "48000",
                                "-c:a", "pcm_s24le", str(candidate)],
                               check=True, capture_output=True, timeout=60)
            measured = analyze_pcm(candidate)
            if measured["samples"] != pcm["samples"]:
                raise ValueError("listening copy duration changed")
            results.append({"file": candidate.name, "source_sha256": hashlib.sha256(staged.read_bytes()).hexdigest(),
                            "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest(),
                            "pcm": measured, "loudness": measure_loudness(candidate)})
        comparison = compare_preview(results[0]["pcm"], results[1]["pcm"],
                                     results[0]["loudness"], results[1]["loudness"])
        verified = (comparison["loudness_within_half_lu"] is True and
                    all(row["loudness"]["status"] == "MEASURED" and
                        row["loudness"]["true_peak_dbtp"] <= -2 for row in results))
        output.mkdir(exist_ok=False)
        try:
            for row in results:
                with (output / row["file"]).open("xb") as dest:
                    with (root / row["file"]).open("rb") as src:
                        shutil.copyfileobj(src, dest)
        except BaseException:
            # Keep any partial output visible; never delete unrelated files.
            raise
    return {"status": "REVIEW", "plan": plan, "copies": results,
            "comparison": comparison, "matched_verified": verified,
            "production_approved": False}
