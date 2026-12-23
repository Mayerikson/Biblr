"""Allocate visual shots on one continuous narration sample clock."""
from __future__ import annotations

from collections.abc import Sequence


def allocate_shot_frames(
    cuts: Sequence[int], *, sample_rate: int, fps: int, total_samples: int
) -> list[dict[str, int]]:
    """Round cumulative boundaries half-up, never individual durations.

    Cuts are absolute PCM sample offsets, including zero and the audio end.
    Reject shots that collapse to zero frames rather than silently dropping them.
    """
    for value in (sample_rate, fps, total_samples):
        if type(value) is not int or value <= 0:
            raise ValueError("positive integer clock parameters required")
    if len(cuts) < 2 or any(type(c) is not int for c in cuts):
        raise ValueError("integer sample boundaries required")
    if cuts[0] != 0 or cuts[-1] != total_samples:
        raise ValueError("cuts must cover the complete narration")
    result = []
    for index, (start, end) in enumerate(zip(cuts, cuts[1:]), 1):
        if end <= start:
            raise ValueError("cuts must strictly increase")
        first = (2 * start * fps + sample_rate) // (2 * sample_rate)
        last = (2 * end * fps + sample_rate) // (2 * sample_rate)
        if last <= first:
            raise ValueError("shot shorter than frame allocation permits")
        result.append(dict(shot_id=index, start_sample=start, end_sample=end,
                           start_frame=first, end_frame=last, frames=last-first))
    return result
