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

@pytest.mark.parametrize("layered", [False, True])
def test_continuous_renderer_end_to_end(tmp_path, cfg, monkeypatch, layered):
    import json
    import shutil
    import subprocess
    import wave
    from fractions import Fraction
    from PIL import Image
    from vbp import media

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg unavailable")
    cfg["video"].update(largura=320, altura=180, fps=25, continuous_shot_clock=True)
    cfg["narracao"].update(provedor="silencio")
    ep = tmp_path / "EP"
    (ep / "imagens").mkdir(parents=True)
    (ep / "audio").mkdir()
    scenes = []
    for index, samples in enumerate((120000, 122880, 165120, 158400, 168000, 165120), 1):
        stem = f"cena_{index:03d}"
        Image.new("RGB", (320, 180), (index * 30, 50, 80)).save(ep / "imagens" / (stem + ".png"))
        with wave.open(str(ep / "audio" / (stem + ".wav")), "wb") as audio:
            audio.setparams((1, 3, 48000, 0, "NONE", "not compressed"))
            audio.writeframes(bytes(samples * 3))
        scene = dict(id=index, texto="Cena de teste.", plano="medio", movimento="static")
        if layered:
            directory = ep / "imagens" / "layers" / stem
            directory.mkdir(parents=True)
            Image.new("RGB", (384, 180), (30, 50, 80)).save(directory / "background.png")
            for role in ("middle", "foreground"):
                layer = Image.new("RGBA", (384, 180))
                layer.paste((180, 90, 30, 255), (100, 40, 140, 140))
                layer.save(directory / (role + ".png"))
            scene["layered_motion"] = {"overscan": 64, "offsets": [0, 0, 0]}
        scenes.append(scene)
    monkeypatch.setattr(media, "make_thumbnail", lambda *args: None)
    import hashlib
    raw_srt = b"0\r\n00:00:00,000 --> 00:00:04,280\r\nCena real.\r\n"
    (ep / "audio" / "transcript.srt").write_bytes(raw_srt)
    digest = hashlib.sha256(raw_srt).hexdigest()
    board = {"cenas": scenes, "asr_subtitles_sha256": digest}
    result = media.render(board, ep, cfg)
    assert (ep / "legendas.srt").read_bytes() == raw_srt
    assert result["asr_subtitles_sha256"] == digest
    assert result["duracao_s"] == 18.74
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", result["video"]
    ], timeout=30))
    streams = {s["codec_type"]: s for s in probe["streams"]}
    video, audio = streams["video"], streams["audio"]
    assert int(video["nb_frames"]) == 469
    assert Fraction(video["avg_frame_rate"]) == 25
    assert int(audio["sample_rate"]) == 48000
    assert abs(float(video["duration"]) - float(audio["duration"])) <= 0.04
    assert abs(float(video["start_time"]) - float(audio["start_time"])) <= 0.04
    assert streams["subtitle"]["codec_name"] == "mov_text"
    clip = ep / "clipes" / "cena_001.mp4"
    stamp = clip.stat().st_mtime_ns
    media.render(board, ep, cfg)
    assert clip.stat().st_mtime_ns == stamp

@pytest.mark.parametrize("payload", [
    b"1\n00:00:00,000 --> 00:00:19,000\nToo long\n",
    b"1\n00:00:02,000 --> 00:00:01,000\nReversed\n",
    b"1\n00:00:00,000 --> 00:00:02,000\nFirst\n\n2\n00:00:01,000 --> 00:00:03,000\nOverlap\n",
    b"1\n00:00:60,000 --> 00:01:01,000\nInvalid\n",
    b"not an SRT",
])
def test_verified_srt_rejects_invalid_cues(tmp_path, payload):
    import hashlib
    from vbp.shot_timeline import read_verified_srt

    path = tmp_path / "transcript.srt"
    path.write_bytes(payload)
    with pytest.raises(ValueError):
        read_verified_srt(path, hashlib.sha256(payload).hexdigest(), 899520, 48000)


def test_verified_srt_rejects_digest_mismatch(tmp_path):
    from vbp.shot_timeline import read_verified_srt

    path = tmp_path / "transcript.srt"
    path.write_bytes(b"1\n00:00:00,000 --> 00:00:01,000\nTest\n")
    with pytest.raises(ValueError, match="digest mismatch"):
        read_verified_srt(path, "0" * 64, 899520, 48000)
