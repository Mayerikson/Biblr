"""Compare trusted vbp.media.probe_video reports. Adapted from OI e833ecc/media_qc.py."""

from decimal import Decimal


def _milliseconds(value):
    if type(value) not in (int, float):
        raise ValueError("Expected numeric seconds")
    seconds = Decimal(str(value))
    if not seconds.is_finite() or seconds < 0:
        raise ValueError("Expected finite nonnegative seconds")
    numerator, denominator = seconds.as_integer_ratio()
    ticks, remainder = divmod(1000 * numerator, denominator)
    if remainder:
        raise ValueError("Expected millisecond precision from probe_video")
    return ticks


def evaluate(source: dict, output: dict, tolerance=0.15) -> dict:
    """Check container duration and stream metadata only, never synchronization."""
    reports = (source, output)
    durations = []
    for report in reports:
        if not isinstance(report, dict) or report.get("valid") is not True:
            raise ValueError("Expected a successful probe_video report")
        duration = _milliseconds(report.get("duration_seconds"))
        if not duration:
            raise ValueError("Duration must be positive")
        durations.append(duration)

    def has_stream(report, kind):
        stream = report.get(kind)
        if not isinstance(stream, dict):
            return False
        codec = stream.get("codec")
        if not isinstance(codec, str) or codec.strip().lower() in {"", "unknown", "n/a"}:
            return False
        return kind == "audio" or all(
            type(stream.get(k)) is int and stream[k] > 0 for k in ("width", "height")
        )

    delta = abs(durations[0] - durations[1])
    checks = {
        "video_present": all(has_stream(r, "video") for r in reports),
        "audio_present": all(has_stream(r, "audio") for r in reports),
        "duration_within_tolerance": delta <= _milliseconds(tolerance),
    }
    return {
        "checks": checks,
        "duration_delta_seconds": delta / 1000,
        "technical_pass": all(checks.values()),
        "human_review_required": True,
        "commercial_release_approved": False,
        "sync_status": "NOT_ASSESSED",
    }
