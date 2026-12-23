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

def concatenate_pcm(parts, target):
    """Join validated PCM WAV segments without resampling or intermediate AAC."""
    import wave

    if not parts:
        raise ValueError("no PCM segments")
    expected = None
    try:
        with wave.open(str(target), "wb") as out:
            for part in parts:
                with wave.open(str(part), "rb") as src:
                    fmt = (src.getnchannels(), src.getsampwidth(), src.getframerate())
                    if expected is None:
                        expected = fmt
                        out.setnchannels(fmt[0])
                        out.setsampwidth(fmt[1])
                        out.setframerate(fmt[2])
                    elif fmt != expected:
                        raise ValueError("incompatible PCM formats")
                    remaining = src.getnframes()
                    while remaining:
                        count = min(remaining, 65536)
                        data = src.readframes(count)
                        if len(data) != count * fmt[0] * fmt[1]:
                            raise ValueError("truncated PCM segment")
                        out.writeframesraw(data)
                        remaining -= count
    except (wave.Error, EOFError) as exc:
        raise ValueError("invalid PCM segment") from exc
