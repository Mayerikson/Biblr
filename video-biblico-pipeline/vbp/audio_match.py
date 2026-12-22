"""Plan level-matched listening copies; never modify production masters."""
import math


def plan_loudness_match(a: dict, b: dict) -> dict:
    def valid(row):
        return row.get("status") == "MEASURED" and all(
            type(row.get(k)) in (int, float) and math.isfinite(row[k])
            for k in ("integrated_lufs", "true_peak_dbtp"))
    result = {"status": "REVIEW", "gain_a_db": None, "gain_b_db": None,
              "execution_authorized": False, "matched_verified": False}
    if not valid(a) or not valid(b):
        return {**result, "reason": "MEASUREMENT_UNAVAILABLE"}
    target = min(a["integrated_lufs"], b["integrated_lufs"],
                 a["integrated_lufs"] - max(0, a["true_peak_dbtp"] + 2),
                 b["integrated_lufs"] - max(0, b["true_peak_dbtp"] + 2))
    ga, gb = target - a["integrated_lufs"], target - b["integrated_lufs"]
    if min(ga, gb) < -12:
        return {**result, "reason": "ATTENUATION_LIMIT"}
    return {**result, "status": "CANDIDATE", "target_lufs": target,
            "gain_a_db": ga, "gain_b_db": gb, "requires_remeasurement": True}
