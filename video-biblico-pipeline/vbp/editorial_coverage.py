"""Descriptive coverage of a bounded, reviewed editorial sample.

Not a collector, market saturation estimate, or scoring adapter.
"""
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import date


NARRATIVE_STRUCTURES = ("investigation", "chronology", "comparison", "case_study", "thematic_explanation")


def review_coverage(*, topic, market, locale, start, end, angles, records):
    """Count distinct reviewed works by angle within one declared sample."""
    def label(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Expected nonempty text")
        return value.strip()

    topic, market, locale = map(label, (topic, market, locale))
    def sample_date(value):
        try:
            return date.fromisoformat(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("Invalid sample date") from exc

    first, last = sample_date(start), sample_date(end)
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
    structures = Counter()
    for row in records:
        if not isinstance(row, Mapping):
            raise ValueError("Invalid record")
        if (row.get("topic"), row.get("market"), row.get("locale")) != (topic, market, locale):
            raise ValueError("Incompatible sample scope")
        published = sample_date(row.get("published"))
        if not first <= published <= last:
            raise ValueError("Outside sample window")
        work = label(row.get("work_id"))
        source = label(row.get("source_id"))
        angle = label(row.get("angle"))
        if angle not in vocabulary or row.get("reviewed") is not True:
            raise ValueError("Unreviewed or unknown angle")
        structure = row.get("narrative_structure")
        if structure is not None and (not isinstance(structure, str) or structure not in NARRATIVE_STRUCTURES):
            raise ValueError("Unknown narrative structure")
        identity = (published, angle, source, structure)
        if work in seen:
            if seen[work] != identity:
                raise ValueError("Conflicting duplicate work")
            continue
        seen[work] = identity
        counts[angle] += 1
        if structure is not None:
            structures[structure] += 1
    return {
        "topic": topic, "market": market, "locale": locale,
        "start": first.isoformat(), "end": last.isoformat(),
        "sample_size": len(seen),
        "source_ids": sorted({entry[2] for entry in seen.values()}),
        "reviewed_works": [
            {"work_id": work, "published": entry[0].isoformat(),
             "angle": entry[1], "source_id": entry[2],
             **({"narrative_structure": entry[3]} if entry[3] is not None else {})}
            for work, entry in sorted(seen.items())
        ],
        "angle_counts": {angle: counts[angle] for angle in vocabulary},
        "unobserved_angles": [angle for angle in vocabulary if not counts[angle]],
        "narrative_structure_counts": {key: structures[key] for key in NARRATIVE_STRUCTURES},
        "narrative_unclassified_count": len(seen) - sum(structures.values()),
        "narrative_classified_count": sum(structures.values()),
        "status": "DESCRIPTIVE_SAMPLE" if seen else "INSUFFICIENT_DATA",
        "market_coverage": "UNKNOWN",
        "market_saturation": "UNKNOWN",
        "editorial_gap_score": None,
        "competition_score": None,
        "ranking_authorized": False,
    }


def review_editorial_hypothesis(*, sample, angle, narrative_structure):
    """Evaluate a proposed angle/structure pair only against reviewed works."""
    report = review_coverage(**sample)
    if angle not in report["angle_counts"]:
        raise ValueError("Unknown proposed angle")
    if narrative_structure not in NARRATIVE_STRUCTURES:
        raise ValueError("Unknown proposed narrative structure")
    relevant = [row for row in report["reviewed_works"] if row["angle"] == angle]
    classified = [row for row in relevant if "narrative_structure" in row]
    matches = [row["work_id"] for row in classified
               if row["narrative_structure"] == narrative_structure]
    return {
        "topic": report["topic"], "market": report["market"],
        "locale": report["locale"], "start": report["start"], "end": report["end"],
        "angle": angle, "narrative_structure": narrative_structure,
        "sample_size": report["sample_size"],
        "angle_sample_size": len(relevant),
        "unclassified_count": len(relevant) - len(classified),
        "matching_work_ids": matches,
        "status": ("OBSERVED" if matches else
                   "NOT_OBSERVED_IN_REVIEWED_ANGLE" if classified and len(classified) == len(relevant)
                   else "INSUFFICIENT_DATA"),
        "market_gap_confirmed": False,
        "recommendation": None,
    }

HOOK_TYPES = ("question", "contrast", "revelation", "conflict", "curiosity")
CONTENT_FORMATS = ("short", "long_form", "documentary")


def review_competitive_sample(*, sample, annotations):
    """Describe manually reviewed works; never infer market-wide performance."""
    coverage = review_coverage(**sample)
    works = {row["work_id"]: row for row in coverage["reviewed_works"]}
    if not isinstance(annotations, (list, tuple)) or len(annotations) > 500:
        raise ValueError("Invalid annotations")
    seen = {}
    producers = set()
    hooks, formats, combinations = Counter(), Counter(), Counter()
    for row in annotations:
        if not isinstance(row, Mapping):
            raise ValueError("Invalid annotation")
        required = {"work_id", "producer_id", "hook", "format", "evidence_ref", "reviewed", "source_policy"}
        if set(row) != required or row["reviewed"] is not True or row["source_policy"] != "manual_qualitative":
            raise ValueError("Only manually reviewed qualitative evidence is allowed")
        for key in ("work_id", "producer_id", "evidence_ref"):
            if not isinstance(row[key], str) or not row[key].strip() or row[key] != row[key].strip():
                raise ValueError("Missing evidence identity")
        work = row["work_id"]
        if work not in works or work in seen:
            raise ValueError("Unknown or duplicate work")
        hook, fmt = row["hook"], row["format"]
        if hook not in (*HOOK_TYPES, None) or fmt not in (*CONTENT_FORMATS, None):
            raise ValueError("Unknown hook or format")
        seen[work] = dict(row)
        producers.add(row["producer_id"])
        if hook is not None:
            hooks[hook] += 1
        if fmt is not None:
            formats[fmt] += 1
        structure = works[work].get("narrative_structure")
        if hook is not None and fmt is not None and structure is not None:
            combinations[(works[work]["angle"], structure, hook, fmt)] += 1
    return {"coverage": coverage,
            "status": "DESCRIPTIVE_SAMPLE" if seen else "INSUFFICIENT_DATA",
            "annotated_work_count": len(seen),
            "unannotated_work_count": len(works) - len(seen),
            "distinct_producer_count": len(producers),
            "hook_counts": {key: hooks[key] for key in HOOK_TYPES},
            "format_counts": {key: formats[key] for key in CONTENT_FORMATS},
            "unknown_hook_count": len(works) - sum(hooks.values()),
            "unknown_format_count": len(works) - sum(formats.values()),
            "observed_combinations": [{"angle": a, "structure": s, "hook": h, "format": f, "count": n}
                                      for (a, s, h, f), n in sorted(combinations.items())],
            "annotations": [seen[key] for key in sorted(seen)],
            "market_gap_confirmed": False, "ranking_authorized": False,
            "performance_prediction": None, "recommendation": None}
