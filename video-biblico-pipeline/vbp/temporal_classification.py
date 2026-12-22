
"""MVP2: deterministic temporal classification of comparable monthly evidence."""

import math
from datetime import date
from statistics import median


def classify_temporal(observations, *, source_id, market, term):
    """Classify one comparable monthly series.

    Values must belong to the same source, scale and market.
    Thresholds are experimental, not calibrated predictions.
    """
    for value in (source_id, market, term):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Source, market and term are required")

    rows = {}

    for period, value in observations:
        if not isinstance(period, str) or len(period) != 7:
            raise ValueError("Expected YYYY-MM")

        month = date.fromisoformat(period + "-01")
        index = month.year * 12 + month.month - 1

        if index in rows:
            raise ValueError("Duplicate observation")

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
        ):
            raise ValueError("Invalid observation")

        rows[index] = float(value)

    periods = sorted(rows)
    values = [rows[p] for p in periods]

    result = {
        "term": term,
        "market": market,
        "source_id": source_id,
        "observations": len(values),
        "status": "INSUFFICIENT_DATA",
        "classifications": [],
        "experimental": True,
        "predicted_views": None,
        "recommendation": None,
    }

    if len(values) < 12:
        return result

    if periods[-1] - periods[0] + 1 != len(periods):
        return result

    baseline = median(values[:-3])
    recent = median(values[-3:])

    if baseline > 0 and values[-1] >= baseline * 2:
        result["classifications"].append("TRENDING")

    if (
        baseline > 0
        and recent >= baseline * 1.5
        and values[-3] < values[-2] < values[-1]
    ):
        result["classifications"].append("EMERGING")

    if len(values) >= 24:
        long_baseline = median(values)

        if (
            long_baseline > 0
            and sum(v >= long_baseline * 0.5 for v in values)
            / len(values) >= 0.85
        ):
            result["classifications"].append("EVERGREEN")

    if len(values) >= 36:
        years = [
            values[-36:-24],
            values[-24:-12],
            values[-12:],
        ]

        peaks = [year.index(max(year)) for year in years]

        if (
            len(set(peaks)) == 1
            and all(
                median(year) > 0
                and max(year) >= median(year) * 1.5
                for year in years
            )
        ):
            result["classifications"].append("SEASONAL")

    result["status"] = "ASSESSABLE"

    if not result["classifications"]:
        result["classifications"].append("UNCLASSIFIED")

    return result
