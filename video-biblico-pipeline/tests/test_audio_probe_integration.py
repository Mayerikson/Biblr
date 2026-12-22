"""Real local FFmpeg probe, using a synthetic signal and no provider calls."""
import hashlib
import math
import shutil
import wave

import pytest

from vbp.audio_analysis import measure_loudness


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg unavailable")
def test_loudness_probe_preserves_input(tmp_path):
    path = tmp_path / "tone.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(
            int(3276 * math.sin(2 * math.pi * 1000 * i / 48000)).to_bytes(
                2, "little", signed=True)
            for i in range(48000 * 4)
        ))
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    result = measure_loudness(path)
    assert result["status"] == "MEASURED"
    assert result["true_peak_dbtp"] == pytest.approx(-20, abs=0.5)
    assert -25 < result["integrated_lufs"] < -18
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
