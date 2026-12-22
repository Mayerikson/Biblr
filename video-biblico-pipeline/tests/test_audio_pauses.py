import wave
from vbp.audio_pauses import analyze_quiet_intervals


def test_quiet_intervals(tmp_path):
    path = tmp_path / "test.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 3, 48000, 0, "NONE", "not compressed"))
        loud = (1000000).to_bytes(3, "little", signed=True)
        wav.writeframes(loud * 4800 + bytes(9600 * 3) + loud * 4800 + bytes(4800 * 3))
    result = analyze_quiet_intervals(path)
    assert result["intervals"] == [{"start_s": 0.1, "end_s": 0.3}]
    assert result["semantic_pause_assessed"] is False


def test_trailing_quiet_interval(tmp_path):
    path = tmp_path / "test.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 3, 48000, 0, "NONE", "not compressed"))
        wav.writeframes(bytes(9600 * 3))
    assert analyze_quiet_intervals(path)["intervals"] == [{"start_s": 0, "end_s": 0.2}]
