"""Advisory spectrum of normalized PCM, not a speech or noise classifier."""
import math
import wave
from pathlib import Path

N = 1024
RATE = 48000
BANDS = (("low", 0, 120), ("body", 120, 500), ("mid", 500, 2000),
         ("presence", 2000, 5000), ("high", 5000, 10000), ("air", 10000, 24001))
WINDOW = tuple(0.5 - 0.5 * math.cos(2 * math.pi * i / (N - 1)) for i in range(N))


def _fft(values):
    a = list(map(complex, values))
    j = 0
    for i in range(1, N):
        bit = N >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    size = 2
    while size <= N:
        for k in range(size // 2):
            w = complex(math.cos(-2 * math.pi * k / size),
                        math.sin(-2 * math.pi * k / size))
            for i in range(k, N, size):
                t = w * a[i + size // 2]
                a[i], a[i + size // 2] = a[i] + t, a[i] - t
        size *= 2
    return a


def analyze_spectrum(path: Path) -> dict:
    energy = dict.fromkeys((name for name, _, _ in BANDS), 0.0)
    quiet_levels = []
    used = 0
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getframerate(), wav.getsampwidth()) != (1, RATE, 3):
            raise ValueError("expected mono PCM24 at 48 kHz")
        frames = wav.getnframes()
        if not 0 < frames <= 45 * RATE:
            raise ValueError("invalid benchmark duration")
        # At most 256 evenly spaced windows; no unbounded FFT workload.
        count = frames // N
        stride = max(1, (count + 255) // 256)
        for block in range(0, count, stride):
            wav.setpos(block * N)
            raw = wav.readframes(N)
            if len(raw) != N * 3:
                raise ValueError("truncated PCM")
            values = [int.from_bytes(raw[i:i+3], "little", signed=True) / 8388608
                      for i in range(0, len(raw), 3)]
            rms = math.sqrt(sum(v*v for v in values) / N)
            if 0 < rms <= 10 ** (-45 / 20):
                quiet_levels.append(20 * math.log10(rms))
            bins = _fft([v*w for v, w in zip(values, WINDOW)])
            for k in range(N // 2 + 1):
                hz = k * RATE / N
                power = abs(bins[k]) ** 2 * (1 if k in (0, N//2) else 2)
                for name, lo, hi in BANDS:
                    if lo <= hz < hi:
                        energy[name] += power
                        break
            used += 1
    total = sum(energy.values())
    return {"status": "MEASURED" if total else "REVIEW",
            "sampled_windows": used, "window_samples": N,
            "band_fraction": {k: v / total if total else None for k, v in energy.items()},
            "quiet_nonzero_rms_dbfs_median": sorted(quiet_levels)[len(quiet_levels)//2] if quiet_levels else None,
            "quiet_windows": len(quiet_levels), "noise_assessed": False,
            "sibilance_assessed": False, "treatment": "BYPASS_PENDING_REVIEW"}
