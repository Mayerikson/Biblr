"""Quiet intervals in normalized benchmark PCM; not semantic speech pauses."""
import wave
from pathlib import Path

WINDOW = 960  # 20 ms at 48 kHz
MIN_WINDOWS = 10  # 200 ms
THRESHOLD = 8388608 * 10 ** (-45 / 20)


def analyze_quiet_intervals(path: Path) -> dict:
    intervals = []
    start = None
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getframerate(), wav.getsampwidth()) != (1, 48000, 3):
            raise ValueError("expected mono PCM24 at 48 kHz")
        frames = wav.getnframes()
        if not 0 < frames <= 45 * 48000:
            raise ValueError("invalid benchmark duration")
        pos = 0
        while pos < frames:
            n = min(WINDOW, frames - pos)
            raw = wav.readframes(n)
            if len(raw) != n * 3:
                raise ValueError("truncated PCM")
            energy = sum(int.from_bytes(raw[i:i+3], "little", signed=True)**2
                         for i in range(0, len(raw), 3))
            quiet = energy <= n * THRESHOLD**2
            if quiet and start is None:
                start = pos
            if not quiet and start is not None:
                if pos - start >= MIN_WINDOWS * WINDOW:
                    intervals.append({"start_s": start / 48000, "end_s": pos / 48000})
                start = None
            pos += n
        if start is not None and pos - start >= MIN_WINDOWS * WINDOW:
            intervals.append({"start_s": start / 48000, "end_s": pos / 48000})
    return {"status": "MEASURED", "threshold_rms_dbfs": -45,
            "window_ms": 20, "minimum_interval_ms": 200,
            "intervals": intervals, "semantic_pause_assessed": False}
