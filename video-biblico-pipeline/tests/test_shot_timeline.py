"""Regression tests for the continuous shot clock."""
import pytest

from vbp.shot_timeline import allocate_shot_frames


def test_charon_six_shot_clock():
    cuts = [0, 120000, 242880, 408000, 566400, 734400, 899520]
    shots = allocate_shot_frames(cuts, sample_rate=48000, fps=25,
                                 total_samples=899520)
    assert [s["frames"] for s in shots] == [63, 64, 86, 82, 88, 86]
    assert sum(s["frames"] for s in shots) == 469
    assert all(a["end_frame"] == b["start_frame"]
               for a, b in zip(shots, shots[1:]))
    for shot in shots:
        assert abs(shot["end_frame"] * 48000 -
                   shot["end_sample"] * 25) <= 24000


@pytest.mark.parametrize("cuts", [[1, 48000], [0, 47999],
                                  [0, 24000, 24000, 48000],
                                  [0, 1, 48000], [0, 48000.0]])
def test_invalid_boundaries(cuts):
    with pytest.raises(ValueError):
        allocate_shot_frames(cuts, sample_rate=48000, fps=25,
                             total_samples=48000)


@pytest.mark.parametrize("rate,fps,total", [(0,25,48000), (48000,0,48000),
                                          (48000,True,48000), (48000,25,-1)])
def test_invalid_clock(rate, fps, total):
    with pytest.raises(ValueError):
        allocate_shot_frames([0, 48000], sample_rate=rate, fps=fps,
                             total_samples=total)

def test_continuous_pcm_preserves_samples(tmp_path):
    import wave
    from vbp.shot_timeline import concatenate_pcm

    parts = []
    payloads = [bytes(range(60)), bytes(range(90))]
    for index, payload in enumerate(payloads):
        path = tmp_path / f"{index}.wav"
        with wave.open(str(path), "wb") as out:
            out.setparams((1, 3, 48000, 0, "NONE", "not compressed"))
            out.writeframes(payload)
        parts.append(path)
    target = tmp_path / "continuous.wav"
    concatenate_pcm(parts, target)
    with wave.open(str(target), "rb") as src:
        assert src.getframerate() == 48000
        assert src.getsampwidth() == 3
        assert src.getnframes() == 50
        assert src.readframes(50) == b"".join(payloads)


def test_continuous_pcm_rejects_mixed_formats(tmp_path):
    import wave
    from vbp.shot_timeline import concatenate_pcm

    parts = []
    for rate in (44100, 48000):
        path = tmp_path / f"{rate}.wav"
        with wave.open(str(path), "wb") as out:
            out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            out.writeframes(b"\x00\x00" * 10)
        parts.append(path)
    with pytest.raises(ValueError, match="incompatible PCM"):
        concatenate_pcm(parts, tmp_path / "continuous.wav")
