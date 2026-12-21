"""Descriptive coverage of a bounded, reviewed editorial sample.

Not a collector, market saturation estimate, or scoring adapter.
"""
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import date


def review_coverage(*, topic, market, locale, start, end, angles, records):
    """Count distinct reviewed works by angle within one declared sample."""
    def label(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Expected nonempty text")
        return value.strip()

    topic, market, locale = map(label, (topic, market, locale))
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    if first > last:
        raise ValueError("Invalid sample window")
    if not isinstance(angles, Sequence) or isinstance(angles, (str, bytes)):
        raise ValueError("Expected angle sequence")
    vocabulary = [label(angle) for angle in angles]
    if not vocabulary or len(vocabulary) > 50 or len(set(vocabulary)) != len(vocabulary):
        raise ValueError("Invalid angle vocabulary")
    if not isinstance(records, Sequence) or isinstance(records, (str, bytes)) or len(records) > 500:
        raise ValueError("Invalid sample")
    seen = {}
    counts = Counter()
    for row in records:
        if not isinstance(row, Mapping):
            raise ValueError("Invalid record")
        if (row.get("topic"), row.get("market"), row.get("locale")) != (topic, market, locale):
            raise ValueError("Incompatible sample scope")
        published = date.fromisoformat(row["published"])
        if not first <= published <= last:
            raise ValueError("Outside sample window")
        work = label(row["work_id"])
        source = label(row["source_id"])
        angle = label(row["angle"])
        if angle not in vocabulary or row.get("reviewed") is not True:
            raise ValueError("Unreviewed or unknown angle")
        identity = (published, angle, source)
        if work in seen:
            if seen[work] != identity:
                raise ValueError("Conflicting duplicate work")
            continue
        seen[work] = identity
        counts[angle] += 1
    return {
        "topic": topic, "market": market, "locale": locale,
        "start": first.isoformat(), "end": last.isoformat(),
        "sample_size": len(seen),
        "source_ids": sorted({entry[2] for entry in seen.values()}),
        "reviewed_works": [
            {"work_id": work, "published": entry[0].isoformat(),
             "angle": entry[1], "source_id": entry[2]}
            for work, entry in sorted(seen.items())
        ],
        "angle_counts": {angle: counts[angle] for angle in vocabulary},
        "unobserved_angles": [angle for angle in vocabulary if not counts[angle]],
        "status": "DESCRIPTIVE_SAMPLE" if seen else "INSUFFICIENT_DATA",
        "market_coverage": "UNKNOWN",
        "market_saturation": "UNKNOWN",
        "editorial_gap_score": None,
        "competition_score": None,
        "ranking_authorized": False,
    }
