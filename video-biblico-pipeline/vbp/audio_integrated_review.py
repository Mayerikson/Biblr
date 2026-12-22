"""Offline integrated experiment; technical eligibility is not production approval."""
from pathlib import Path
import json

from .audio_treatment_preview import render_preview
from .audio_listening import render_listening_pair
from .audio_treatment_profiles import treatment_profile


def technical_gate(preview: dict, listening: dict) -> dict:
    reasons = []
    comparison = preview.get("comparison", {})
    flags = comparison.get("flags")
    if not isinstance(flags, list):
        reasons.append("COMPARISON_UNAVAILABLE")
    elif any(flag != "LOUDNESS_MISMATCH" for flag in flags):
        reasons.append("TECHNICAL_REGRESSION_OR_MISSING_EVIDENCE")
    if preview.get("peak_protection_verified") is not True:
        reasons.append("PEAK_NOT_VERIFIED")
    if listening.get("matched_verified") is not True:
        reasons.append("LISTENING_MATCH_NOT_VERIFIED")
    copies = listening.get("copies", [])
    if (not isinstance(copies, list) or len(copies) != 2 or
            not preview.get("original_sha256") or not preview.get("preview_sha256") or
            [row.get("source_sha256") for row in copies] !=
            [preview.get("original_sha256"), preview.get("preview_sha256")]):
        reasons.append("SOURCE_BINDING_UNVERIFIED")
    return {"status": "BLOCKED" if reasons else "READY_FOR_HUMAN_REVIEW",
            "reasons": reasons, "production_approved": False,
            "perceptual_quality_assessed": False}


def run_audio_review(source: Path, output: Path, *, case_id: str,
                     eq=(), compression=None, cleanup=None, limiter_dbfs=None):
    profile = treatment_profile(case_id)
    if profile["requires_per_speaker_review"]:
        raise ValueError("multi-speaker review requires separate speaker evidence")
    output.mkdir(exist_ok=False)
    preview_path = output / "preview.wav"
    preview = render_preview(source, preview_path, eq=eq, compression=compression,
                             cleanup=cleanup, limiter_dbfs=limiter_dbfs)
    listening = render_listening_pair(source, preview_path, output / "listening")
    report = {"schema": "audio-integrated-review-v1", "profile": profile,
            "preview": preview, "listening": listening,
            "gate": technical_gate(preview, listening)}

    with (output / "review.json").open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
    return report
