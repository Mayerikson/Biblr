import math
import shutil
import wave
import pytest
from vbp.audio_treatment_preview import render_preview


@pytest.mark.parametrize("apply_eq", [False, True])
def test_preview(tmp_path, apply_eq):
    if apply_eq and not shutil.which("ffmpeg"):
        pytest.skip("FFmpeg unavailable")
    source = tmp_path / "source.wav"
    output = tmp_path / "preview.wav"
    with wave.open(str(source), "wb") as wav:
        wav.setparams((1, 3, 48000, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(int(1000000 * math.sin(2*math.pi*1000*i/48000)).to_bytes(
            3, "little", signed=True) for i in range(48000)))
    original = source.read_bytes()
    eq = [{"frequency_hz": 1000, "gain_db": -3, "q": 1}] if apply_eq else []
    result = render_preview(source, output, eq=eq)
    assert source.read_bytes() == original
    assert not result["production_approved"]
    if apply_eq:
        assert result["after"]["rms_dbfs"] < result["before"]["rms_dbfs"] - 2
    else:
        assert output.read_bytes() == original
    with pytest.raises(FileExistsError):
        render_preview(source, output)
