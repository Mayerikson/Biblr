"""Advisory review only; never authorize or execute audio effects."""
import math


def plan_audio_review(measurements: dict) -> dict:
    flags = []
    original = measurements.get("original", {})
    pcm = measurements.get("normalized_pcm", {})
    spectrum = measurements.get("spectrum", {})
    peak = original.get("true_peak_dbtp")
    if original.get("status") != "MEASURED" or type(peak) not in (int, float) or not math.isfinite(peak):
        flags.append("ORIGINAL_PEAK_UNAVAILABLE")
    elif peak > -2:
        flags.append("REVIEW_PEAK_HEADROOM")
    if pcm.get("full_scale_samples", 0) > 0:
        flags.append("REVIEW_NORMALIZED_FULL_SCALE")
    if spectrum.get("status") != "MEASURED":
        flags.append("SPECTRUM_UNAVAILABLE")
    return {"status": "REVIEW", "flags": flags,
            "unassessed": ["noise", "sibilance", "clipping", "perceptual_quality"],
            "recommended_action": "PRESERVE_PENDING_REVIEW",
            "effects_authorized": False, "human_review_required": True}
