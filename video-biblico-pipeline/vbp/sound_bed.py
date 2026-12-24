"""Procedural ambience under the narration, made by FFmpeg. No external audio."""
from __future__ import annotations

import math
import re

# (words in the narration, noise colour, low-pass Hz, movement Hz, gain)
PLACES = (
    (r"mar|onda|praia|rio|chuva|tempestade", "pink", 1400, 0.14, 0.060),
    (r"deserto|vento|areia|duna|montanha|penhasco|encosta", "brown", 620, 0.10, 0.110),
    (r"caverna|gruta|túnel|porão|subterrân\w*", "brown", 260, 0.10, 0.090),
    (r"cidade|rua|mercado|porto|estação", "brown", 420, 0.12, 0.070),
)
DEFAULT = ("brown", 380, 0.10, 0.060)
# Two quiet open chords, alternating slowly. Frequencies in Hz.
CHORDS = ((110.0, 164.81, 220.0), (98.0, 146.83, 220.0))


def choose(board: dict) -> tuple:
    """The most frequent kind of place in the narration."""
    text = " ".join(scene["texto"] for scene in board["cenas"]).lower()
    counted = [(len(re.findall(rf"\b(?:{words})s?\b", text)), index) for index, (words, *_) in enumerate(PLACES)]
    hits, index = max(counted, key=lambda pair: (pair[0], -pair[1]))
    return PLACES[index][1:] if hits else DEFAULT


def filter_graph(board: dict, seconds: float, gain_db: float = 0.0) -> str:
    """Graph whose input 0 is the narration and whose output is [mix]."""
    if not math.isfinite(seconds) or seconds <= 0 or not -30 <= gain_db <= 12:
        raise ValueError("parâmetros de ambiente inválidos")
    colour, cutoff, pace, gain = choose(board)
    voices = "+".join(
        f"{0.030 if note else 0.045:.3f}*sin(2*PI*{f}*t)*(0.5{'+' if chord == 0 else '-'}0.5*cos(2*PI*t/24))"
        for chord, notes in enumerate(CHORDS) for note, f in enumerate(notes))
    fade = min(3.0, seconds / 4)
    return (
        f"anoisesrc=color={colour}:amplitude=1:sample_rate=48000:seed=7:duration={seconds:.3f},"
        f"highpass=f=60,lowpass=f={cutoff},tremolo=f={pace}:d=0.6,volume={gain}[air];"
        f"aevalsrc='{voices}':s=48000:d={seconds:.3f},lowpass=f=900[pad];"
        f"[air][pad]amix=inputs=2:normalize=0,afade=t=in:d={fade:.2f},"
        f"afade=t=out:st={seconds - fade:.3f}:d={fade:.2f},volume={gain_db - 8}dB[bed];"
        "[0:a]aresample=48000,aformat=channel_layouts=mono,asplit=2[voice][key];"
        "[bed][key]sidechaincompress=threshold=0.02:ratio=3:attack=60:release=1200[low];"
        "[voice][low]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.84:level=disabled[mix]")
