import wave
import pytest
from vbp.pcm_analysis import analyze_pcm


def write_pcm(path, values):
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 3, 48000, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(v.to_bytes(3, "little", signed=True) for v in values))


def test_silence(tmp_path):
    path = tmp_path / "silence.wav"
    write_pcm(path, [0] * 100)
    result = analyze_pcm(path)
    assert result["rms_dbfs"] is None
    assert result["quiet_sample_fraction"] == 1
    assert result["full_scale_samples"] == 0


def test_full_scale(tmp_path):
    path = tmp_path / "peak.wav"
    write_pcm(path, [-8388608, 8388607, 0, 0])
    result = analyze_pcm(path)
    assert result["sample_peak_dbfs"] == 0
    assert result["rms_dbfs"] == pytest.approx(-3.0103, abs=0.001)
    assert result["full_scale_samples"] == 2
    assert result["quiet_sample_fraction"] == 0.5
    assert result["clipping_confirmed"] is False


def test_crest_and_window_levels(tmp_path):
    path = tmp_path / "windows.wav"
    write_pcm(path, [4194304] * 48000 + [0] * 48000 + [0])
    result = analyze_pcm(path)
    assert result["one_second_rms_dbfs"][0] == pytest.approx(-6.0206)
    assert result["one_second_rms_dbfs"][1] is None
    assert result["partial_window_samples"] == 1
    assert result["crest_factor_db"] == pytest.approx(3.01035, abs=0.001)
