"""Review indicators, not perceptual classifiers or effect authorization."""
import math


def artifact_indicators(measurements: dict) -> dict:
    pcm = measurements.get("normalized_pcm", {})
    spectrum = measurements.get("spectrum", {})
    bands = spectrum.get("band_fraction", {})
    high = bands.get("high")
    quiet = spectrum.get("quiet_nonzero_rms_dbfs_median")
    full = pcm.get("full_scale_samples")
    def valid(v):
        return type(v) in (int, float) and math.isfinite(v)
    return {
        "clipping": {"status": "REVIEW" if valid(full) and full > 0 else "NOT_ASSESSED",
                     "normalized_full_scale_samples": full},
        "sibilance": {"status": "REVIEW" if valid(high) and high >= 0.25 else "NOT_ASSESSED",
                      "high_band_fraction": high, "review_threshold": 0.25},
        "noise": {"status": "REVIEW" if valid(quiet) and quiet >= -55 else "NOT_ASSESSED",
                  "quiet_window_rms_dbfs": quiet, "review_threshold_dbfs": -55},
        "thresholds_calibrated": False,
        "effects_authorized": False,
        "human_review_required": True,
    }
