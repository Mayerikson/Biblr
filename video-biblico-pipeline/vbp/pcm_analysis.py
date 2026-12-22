"""Offline diagnostics for normalized mono 48 kHz PCM24 benchmark audio."""
import math
import wave
from pathlib import Path


def analyze_pcm(path: Path) -> dict:
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getframerate(), wav.getsampwidth()) != (1, 48000, 3):
            raise ValueError("expected mono PCM24 at 48 kHz")
        frames = wav.getnframes()
        if not 0 < frames <= 45 * 48000:
            raise ValueError("invalid benchmark duration")
        squares = peak = full_scale = quiet = count = 0
        while count < frames:
            raw = wav.readframes(min(4800, frames - count))
            if not raw or len(raw) % 3:
                raise ValueError("truncated PCM")
            for i in range(0, len(raw), 3):
                value = int.from_bytes(raw[i:i+3], "little", signed=True)
                magnitude = abs(value)
                squares += value * value
                peak = max(peak, magnitude)
                full_scale += value in (-8388608, 8388607)
                quiet += magnitude <= 8388
                count += 1
        def db(amplitude):
            return 20 * math.log10(amplitude / 8388608) if amplitude else None
        return {"status": "MEASURED", "rms_dbfs": db(math.sqrt(squares / count)),
                "sample_peak_dbfs": db(peak), "full_scale_samples": full_scale,
                "quiet_sample_fraction": quiet / count, "quiet_threshold_dbfs": -60,
                "samples": count, "clipping_confirmed": False}
