import json
import shutil
import subprocess
import wave

import pytest

from vbp import media
from vbp.asset_registry import add_asset


@pytest.mark.parametrize("duration,blocked", [(2, False), (0.5, True)])
def test_native_clip_render(tmp_path, cfg, monkeypatch, duration, blocked):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg unavailable")
    cfg["video"].update(largura=320, altura=180, fps=25, continuous_shot_clock=True)
    cfg["narracao"].update(provedor="silencio")
    ep = tmp_path / "EP"
    (ep / "videos").mkdir(parents=True)
    (ep / "audio").mkdir()
    (ep / "imagens").mkdir()
    source = ep / "videos" / "shot.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=160x96:rate=25", "-t", str(duration),
                    "-c:v", "libx264", "-threads", "1", "-an", str(source)],
                   check=True, timeout=30)
    add_asset(ep, file="videos/shot.mp4", kind="video", license_name="fixture",
              evidence="local testsrc2", rights_status="GENERATED",
              generated_by="ffmpeg", model="testsrc2")
    with wave.open(str(ep / "audio" / "cena_001.wav"), "wb") as audio:
        audio.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(96000))
    board = {"cenas": [dict(id=1, texto="Teste.", plano="medio",
                            movimento="static", native_clip="videos/shot.mp4")]}
    from vbp.renderers.ffmpeg import FFmpegRenderer
    from vbp.renderers.base import RenderRequest
    cfg["imagens"].update(provedor="externo")
    image_result = media.make_images(board, ep, cfg)
    assert image_result["geradas"] == 0
    assert image_result["native_clips"] == [1]
    assert json.loads((ep / "imagens" / "prompts.json").read_text()) == []
    assert FFmpegRenderer().validate(RenderRequest(board=board, episode_dir=ep, config=cfg, run_id="test")) == []
    if blocked:
        with pytest.raises(media.StageResult, match="shorter"):
            media.render(board, ep, cfg)
        return
    result = media.render(board, ep, cfg)
    assert (ep / "thumbnail.png").is_file()
    from PIL import Image
    with Image.open(ep / "thumbnail.png") as thumb:
        assert thumb.size == (1280, 720)
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", result["video"]],
        timeout=30))
    streams = {s["codec_type"]: s for s in probe["streams"]}
    assert int(streams["video"]["nb_frames"]) == 25
    assert abs(float(streams["video"]["duration"]) - float(streams["audio"]["duration"])) <= 0.04
    assert streams["subtitle"]["codec_name"] == "mov_text"


def test_hybrid_native_and_controlled_scenes(tmp_path, cfg, monkeypatch):
    from PIL import Image
    from vbp.renderers.ffmpeg import FFmpegRenderer
    from vbp.renderers.base import RenderRequest

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg unavailable")
    cfg["video"].update(largura=320, altura=180, fps=25, continuous_shot_clock=True)
    cfg["narracao"].update(provedor="silencio")
    cfg["imagens"].update(provedor="placeholder")
    ep = tmp_path / "EP"
    (ep / "videos").mkdir(parents=True)
    (ep / "audio").mkdir()
    source = ep / "videos" / "shot.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=160x96:rate=25", "-t", "2",
                    "-c:v", "libx264", "-threads", "1", "-an", str(source)],
                   check=True, timeout=30)
    add_asset(ep, file="videos/shot.mp4", kind="video", license_name="fixture",
              evidence="local testsrc2", rights_status="GENERATED",
              generated_by="ffmpeg", model="testsrc2")
    scenes = []
    for index, samples in enumerate((48000, 60000, 36000), 1):
        with wave.open(str(ep / "audio" / f"cena_{index:03d}.wav"), "wb") as audio:
            audio.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
            audio.writeframes(bytes(samples * 2))
        scene = dict(id=index, texto="Teste.", plano="medio", movimento="static",
                     seed=index, prompt_imagem="Synthetic fixture")
        if index != 2:
            scene["native_clip"] = "videos/shot.mp4"
        scenes.append(scene)
    board = {"cenas": scenes}
    images = media.make_images(board, ep, cfg)
    assert images["geradas"] == 1
    assert images["native_clips"] == [1, 3]
    assert not (ep / "imagens" / "cena_001.png").exists()
    assert (ep / "imagens" / "cena_002.png").exists()
    assert not (ep / "imagens" / "cena_003.png").exists()
    renderer = FFmpegRenderer()
    request = RenderRequest(board=board, episode_dir=ep, config=cfg, run_id="hybrid")
    assert renderer.validate(request) == []
    result = renderer.render(request)
    assert (ep / "thumbnail.png").is_file()
    from PIL import Image
    with Image.open(ep / "thumbnail.png") as thumb:
        assert thumb.size == (1280, 720)
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", result["video"]],
        timeout=30))
    streams = {s["codec_type"]: s for s in probe["streams"]}
    assert int(streams["video"]["nb_frames"]) == 75
    assert abs(float(streams["video"]["duration"]) - float(streams["audio"]["duration"])) <= 0.04
    assert streams["subtitle"]["codec_name"] == "mov_text"
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", result["video"],
                    "-f", "null", "-"], check=True, timeout=30)
    stamps = [p.stat().st_mtime_ns for p in sorted((ep / "clipes").glob("cena_*.mp4"))]
    assert len(stamps) == 3
    renderer.render(request)
    assert stamps == [p.stat().st_mtime_ns for p in sorted((ep / "clipes").glob("cena_*.mp4"))]
