"""Offline MVP4 lab. Adapted from OI e833ecc, modeljutsu-lab/scenes.py (plan only)."""

from decimal import Decimal

_SCALE = 1_000_000
_MAX_SCENES = 100_000


def _ticks(value):
    if type(value) not in (int, float):
        raise ValueError("Expected seconds as int or float")
    seconds = Decimal(str(value))
    if not seconds.is_finite() or not 0 <= seconds <= 1_000_000_000:
        raise ValueError("Time outside lab range")
    numerator, denominator = seconds.as_integer_ratio()
    ticks, remainder = divmod(numerator * _SCALE, denominator)
    if remainder:
        raise ValueError("Use microsecond precision or coarser")
    return ticks


def plan(duration, cuts, min_seconds=0.5, max_seconds=10):
    """Prefer earlier feasible cuts. Return contiguous scenes for human review."""
    total, low, high = map(_ticks, (duration, min_seconds, max_seconds))
    if not 0 < low <= high or not total:
        raise ValueError("Invalid scene bounds")

    def count(span):
        return (span + high - 1) // high

    def feasible(span):
        return count(span) * low <= span

    if not feasible(total) or count(total) > _MAX_SCENES:
        raise ValueError("Duration infeasible or over lab limit")

    points = [0]
    for cut in sorted({_ticks(value) for value in cuts}):
        if cut > total:
            raise ValueError("Cut beyond duration")
        if cut in (0, total):
            continue
        if feasible(cut - points[-1]) and feasible(total - cut):
            points.append(cut)
    points.append(total)

    scenes = []
    for start, end in zip(points, points[1:]):
        span = end - start
        n = count(span)
        if len(scenes) + n > _MAX_SCENES:
            raise ValueError("Too many scenes")
        for i in range(n):
            scenes.append({
                "id": f"scene-{len(scenes) + 1:04d}",
                "start": (start + span * i // n) / _SCALE,
                "end": (start + span * (i + 1) // n) / _SCALE,
                "action": "review",
            })
    return scenes
