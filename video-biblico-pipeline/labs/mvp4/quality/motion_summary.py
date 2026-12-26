"""Offline summaries adapted from OI e833ecc temporal.py and motion.py."""

import math
import re
from statistics import median


def _number(value, low, high):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError("Invalid measurement")
    return float(value)


def summarize(temporal: dict, motion: dict) -> dict:
    """Compare paired OI reports for one clip. No semantic or release decision."""
    if not isinstance(temporal, dict) or not isinstance(motion, dict):
        raise ValueError("Expected two reports")
    digest = temporal.get("sha256")
    if (not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest)
            or digest != motion.get("sha256")):
        raise ValueError("Missing or mismatched clip digest")
    n = temporal.get("frames")
    rows, values = motion.get("data"), temporal.get("mad")
    if (type(n) is not int or n < 2 or type(motion.get("frames")) is not int
            or motion["frames"] != n or not isinstance(rows, list) or len(rows) != n
            or not isinstance(values, list) or len(values) != n - 1):
        raise ValueError("Inconsistent frame counts")
    fps = _number(temporal.get("fps"), 0, 1e6)
    if not fps:
        raise ValueError("Invalid frame rate")
    mad = [_number(v, 0, 255) for v in values]
    threshold = max(12, 5 * median(mad))
    longest = run = 0
    for value in mad:
        run = run + 1 if value < 0.5 else 0
        longest = max(longest, run)

    light, sharp, missing, distances = [], [], [], []
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or "global_xy" not in row:
            raise ValueError("Incomplete motion row")
        light.append(_number(row.get("light"), 0, 255))
        sharp.append(_number(row.get("sharp"), 0, 1e12))
        xy = row["global_xy"]
        if index == 0:
            if xy is not None:
                raise ValueError("First frame has no preceding frame")
        elif xy is None:
            missing.append(index)
        elif isinstance(xy, list) and len(xy) == 2:
            distances.append(math.hypot(*(_number(v, -1e9, 1e9) for v in xy)))
        else:
            raise ValueError("Invalid motion vector")
    valid = motion.get("valid_pairs")
    if type(valid) is not int or valid != len(distances):
        raise ValueError("Inconsistent motion coverage")
    return {
        "sha256": digest, "frames": n, "fps": fps, "pares": n - 1,
        "mad_media": math.fsum(mad) / len(mad), "pico": max(mad),
        "repeticoes": mad.count(0), "maior_sequencia_quase_estatica": longest,
        "saltos": [i for i, v in enumerate(mad, 1) if v > threshold],
        "median_sharp": median(sharp),
        "max_light_step": max(abs(b - a) for a, b in zip(light, light[1:])),
        "valid_pairs": valid, "missing_pairs": missing,
        "median_global_shift_px": median(distances) if distances else None,
        "subject_motion": "NOT_ASSESSED", "human_review_required": True,
        "publication_eligible": False,
    }
