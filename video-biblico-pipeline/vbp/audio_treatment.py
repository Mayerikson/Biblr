"""Offline AP-03 filter planning; no execution or approval inferred."""
import math


def _number(value, low, high):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError("invalid treatment parameter")
    return format(value, ".8g")


def plan_treatment(*, eq=(), compression=None):
    """Build a candidate FFmpeg chain from explicit parameters, default bypass."""
    if not isinstance(eq, (tuple, list)) or len(eq) > 4:
        raise ValueError("at most four EQ bands")
    filters = []
    for band in eq:
        if not isinstance(band, dict) or set(band) != {"frequency_hz", "gain_db", "q"}:
            raise ValueError("invalid EQ band")
        f = _number(band["frequency_hz"], 40, 16000)
        g = _number(band["gain_db"], -6, 6)
        q = _number(band["q"], 0.3, 4)
        if band["gain_db"]:
            filters.append(f"equalizer=f={f}:t=q:w={q}:g={g}")
    if compression is not None:
        if not isinstance(compression, dict) or set(compression) != {"threshold_dbfs", "ratio", "attack_ms", "release_ms"}:
            raise ValueError("invalid compression settings")
        _number(compression["threshold_dbfs"], -30, -6)
        ratio = _number(compression["ratio"], 1, 3)
        attack = _number(compression["attack_ms"], 5, 100)
        release = _number(compression["release_ms"], 50, 500)
        threshold = format(10 ** (compression["threshold_dbfs"] / 20), ".8g")
        if compression["ratio"] > 1:
            filters.append(f"acompressor=threshold={threshold}:ratio={ratio}:attack={attack}:release={release}:makeup=1")
    return {"status": "CANDIDATE" if filters else "BYPASS",
            "filter_chain": ",".join(filters), "execution_authorized": False,
            "human_review_required": bool(filters)}
