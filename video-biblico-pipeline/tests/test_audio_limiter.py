import math
import shutil
import wave
import pytest
from vbp.audio_treatment import plan_treatment
from vbp.audio_treatment_preview import render_preview


def test_limiter_plan():
    assert plan_treatment()["status"] == "BYPASS"
    assert "level=0:latency=1" in plan_treatment(limiter_dbfs=-3)["filter_chain"]
    for invalid in (-1, -7, True, float("nan")):
        with pytest.raises(ValueError):
            plan_treatment(limiter_dbfs=invalid)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="FFmpeg unavailable")
def test_limiter_preview(tmp_path):
    source = tmp_path / "source.wav"
    with wave.open(str(source), "wb") as wav:
        wav.setparams((1, 3, 48000, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(int(8000000 * math.sin(2*math.pi*1000*i/48000)).to_bytes(
            3, "little", signed=True) for i in range(48000*4)))
    original = source.read_bytes()
    result = render_preview(source, tmp_path / "limited.wav", limiter_dbfs=-3)
    assert result["peak_protection_verified"]
    assert source.read_bytes() == original
    assert not result["production_approved"]
