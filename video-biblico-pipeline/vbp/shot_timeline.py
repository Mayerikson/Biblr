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

def read_verified_srt(path, digest, total_samples, sample_rate):
    """Validate bounded SRT bytes against the declared digest and PCM clock."""
    import hashlib
    import re

    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("invalid subtitle digest")
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing subtitle source")
    with path.open("rb") as src:
        data = src.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024 or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("subtitle size or digest mismatch")
    text = data.decode("utf-8-sig").replace("\r\n", "\n").strip()
    if not text or "\x00" in text:
        raise ValueError("empty or invalid subtitles")
    pattern = r"(\d{2,}):(\d{2}):(\d{2}),(\d{3})"
    previous_end = 0
    previous_index = -1
    def milliseconds(groups):
        h, m, s, ms = map(int, groups)
        if m >= 60 or s >= 60:
            raise ValueError("invalid subtitle timestamp")
        return ((h * 60 + m) * 60 + s) * 1000 + ms
    for block in re.split(r"\n[ \t]*\n", text):
        lines = block.splitlines()
        if len(lines) < 3 or not re.fullmatch(r"[0-9]+", lines[0]):
            raise ValueError("invalid subtitle block")
        index = int(lines[0])
        match = re.fullmatch(pattern + r" --> " + pattern, lines[1])
        if not match or index <= previous_index or not any(line.strip() for line in lines[2:]):
            raise ValueError("invalid subtitle cue")
        start = milliseconds(match.groups()[:4])
        end = milliseconds(match.groups()[4:])
        if start < previous_end or end <= start or end * sample_rate > total_samples * 1000:
            raise ValueError("subtitle outside continuous clock")
        previous_end, previous_index = end, index
    return data
