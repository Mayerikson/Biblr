"""Technical comparison of experimental previews, not perceptual approval."""
import math


def compare_preview(before, after, before_loudness, after_loudness):
    def finite(value):
        return type(value) in (int, float) and math.isfinite(value)
    flags = []
    deltas = {}
    for key in ("rms_dbfs", "crest_factor_db", "sample_peak_dbfs"):
        a, b = before.get(key), after.get(key)
        deltas[key] = b - a if finite(a) and finite(b) else None
    for key in ("integrated_lufs", "true_peak_dbtp"):
        a, b = before_loudness.get(key), after_loudness.get(key)
        deltas[key] = b - a if finite(a) and finite(b) else None
    if after.get("full_scale_samples", 0) > before.get("full_scale_samples", 0):
        flags.append("FULL_SCALE_INCREASE")
    peak = after_loudness.get("true_peak_dbtp")
    if not finite(peak):
        flags.append("TRUE_PEAK_UNAVAILABLE")
    elif peak > -2:
        flags.append("REVIEW_PEAK_HEADROOM")
    delta = deltas["integrated_lufs"]
    if delta is None:
        flags.append("LOUDNESS_COMPARISON_UNAVAILABLE")
    elif abs(delta) > 0.5:
        flags.append("LOUDNESS_MISMATCH")
    if before.get("samples") != after.get("samples"):
        flags.append("DURATION_CHANGED")
    return {"status": "REVIEW", "deltas": deltas, "flags": flags,
            "loudness_within_half_lu": abs(delta) <= 0.5 if delta is not None else None,
            "perceptual_quality_assessed": False, "production_approved": False}
