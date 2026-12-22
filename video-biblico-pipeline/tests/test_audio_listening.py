import math
import shutil
import wave
import pytest
from vbp.audio_listening import render_listening_pair


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="FFmpeg unavailable")
def test_listening_pair(tmp_path):
    a, b = tmp_path / "a.wav", tmp_path / "b.wav"
    for path, amplitude in ((a, 1000000), (b, 2000000)):
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 3, 48000, 0, "NONE", "not compressed"))
            wav.writeframes(b"".join(int(amplitude * math.sin(2*math.pi*1000*i/48000)).to_bytes(
                3, "little", signed=True) for i in range(48000*4)))
    originals = [a.read_bytes(), b.read_bytes()]
    output = tmp_path / "pair"
    result = render_listening_pair(a, b, output)
    assert result["matched_verified"]
    assert not result["production_approved"]
    assert [a.read_bytes(), b.read_bytes()] == originals
    assert (output / "a.wav").exists() and (output / "b.wav").exists()
    with pytest.raises(FileExistsError):
        render_listening_pair(a, b, output)
