import math
import wave
import pytest
from vbp.audio_spectrum import analyze_spectrum


@pytest.mark.parametrize("hz,band", [(0, None), (250, "body"), (1000, "mid"), (7000, "high")])
def test_spectrum(tmp_path, hz, band):
    path = tmp_path / "signal.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 3, 48000, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(int(1000000 * math.sin(2*math.pi*hz*i/48000)).to_bytes(
            3, "little", signed=True) for i in range(48000)))
    before = path.read_bytes()
    result = analyze_spectrum(path)
    assert result["treatment"] == "BYPASS_PENDING_REVIEW"
    assert not result["noise_assessed"]
    assert not result["sibilance_assessed"]
    if band:
        assert result["status"] == "MEASURED"
        assert result["band_fraction"][band] > 0.9
        assert sum(result["band_fraction"].values()) == pytest.approx(1)
    else:
        assert result["status"] == "REVIEW"
        assert all(v is None for v in result["band_fraction"].values())
    assert path.read_bytes() == before
