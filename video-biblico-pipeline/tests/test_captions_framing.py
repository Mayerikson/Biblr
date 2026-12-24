"""Burned-in captions and whole-picture framing, checked on real rendered pixels."""
import json
import math
import struct
import subprocess
import wave

import pytest
from PIL import Image, ImageChops, ImageDraw

from vbp import captions, media
from vbp.assets import Manifest
from vbp.obs import StageResult

SIZES = {"vertical": (270, 480), "horizontal": (480, 270)}
TEXT = "Chegou a coleção de verão. Peça já pelo número na tela, a condição é só até sábado."


def build(folder, cfg, size, clock=True, motions=("static", "zoom_in_smooth"), **video):
    (folder / "imagens").mkdir(parents=True)
    (folder / "audio").mkdir()
    audio, scenes = Manifest(folder / "audio"), []
    for number, motion in enumerate(motions, 1):
        name = media.scene_name(number)
        picture = Image.new("RGB", (640, 360), (90, 90, 90))
        pen = ImageDraw.Draw(picture)
        for box, color in (((0, 0, 40, 360), "red"), ((600, 0, 640, 360), "blue")):
            pen.rectangle(box, fill=color)
        picture.save(folder / "imagens" / f"{name}.png")
        with wave.open(str(folder / "audio" / f"{name}.wav"), "wb") as wav:
            wav.setnchannels(1), wav.setsampwidth(2), wav.setframerate(16000)
            wav.writeframes(b"".join(struct.pack("<h", int(5000 * math.sin(i * .1))) for i in range(48000)))
        audio.record(name, folder / "audio" / f"{name}.wav", "k", generated=True)
        scenes.append({"id": number, "texto": TEXT, "plano": "medium", "movimento": motion})
    cfg["video"].update({"largura": size[0], "altura": size[1], "fps": 25, "continuous_shot_clock": clock, **video})
    cfg["narracao"]["provedor"] = "externo"
    return media.render({"titulo": "Teste", "cenas": scenes}, folder, cfg)


def frame(folder, name, second):
    out = folder / f"q_{name}_{second}.png"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(second), "-i", str(folder / name),
                    "-map", "0:v", "-frames:v", "1", str(out)], check=True)
    return Image.open(out).convert("RGB")


def streams(path):
    data = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,nb_frames",
                                      "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout)
    return {s["codec_type"]: s for s in data["streams"]}


@pytest.mark.parametrize("clock", [True, False])
@pytest.mark.parametrize("shape", SIZES)
def test_caption_is_in_the_picture_and_inside_the_safe_area(tmp_path, cfg, shape, clock):
    width, height = SIZES[shape]
    result = build(tmp_path / "ep", cfg, (width, height), clock, legenda_gravada=True)
    ep = tmp_path / "ep"
    changed = ImageChops.difference(frame(ep, "video.mp4", 1), frame(ep, "video_sem_legenda.mp4", 1))
    box = changed.convert("L").point(lambda v: 255 if v > 90 else 0).getbbox()
    assert box and box[2] - box[0] > width * .3
    assert box[0] >= width * .05 and box[2] <= width * .95
    assert box[1] >= height * .1 and box[3] <= height * (.8 if shape == "vertical" else .95)
    got, raw = streams(ep / "video.mp4"), streams(ep / "video_sem_legenda.mp4")
    assert "subtitle" not in got and "audio" in got  # never shown twice
    extra = int(got["video"]["nb_frames"]) - int(raw["video"]["nb_frames"])
    assert extra == 0 if clock else 0 <= extra <= 2  # the legacy path pads the gap between scenes
    assert result["legenda_gravada_blocos"] >= 4
    assert (ep / "legendas.srt").is_file()


def test_off_by_default_keeps_the_separate_track(tmp_path, cfg):
    result = build(tmp_path / "ep", cfg, SIZES["horizontal"])
    ep = tmp_path / "ep"
    assert "subtitle" in streams(ep / "video.mp4") and "legenda_gravada_blocos" not in result
    assert frame(ep, "video.mp4", 1).tobytes() == frame(ep, "video_sem_legenda.mp4", 1).tobytes()


def test_caption_changes_at_the_srt_time(tmp_path):
    srt = "1\n00:00:01,000 --> 00:00:02,000\nPrimeiro bloco\n\n2\n00:00:03,000 --> 00:00:04,500\nSegundo bloco\n"
    track, _, count = captions.overlay_track(srt, 270, 480, tmp_path)
    rows = track.read_text(encoding="utf-8").splitlines()[1:]
    shown = [(a.split()[1], float(b.split()[1])) for a, b in zip(rows[::2], rows[1::2])]
    assert count == 2
    assert shown[:4] == [("vazio.png", 1.0), ("legenda_00000.png", 1.0), ("vazio.png", 1.0), ("legenda_00001.png", 1.5)]


def test_split_keeps_every_word_and_the_total_time():
    cues = captions.split_cues([(0, 6000, TEXT)], 6)
    assert " ".join(c[2] for c in cues) == TEXT
    assert cues[0][0] == 0 and cues[-1][1] == 6000
    assert all(a[1] == b[0] for a, b in zip(cues, cues[1:])) and max(len(c[2].split()) for c in cues) <= 6


def test_long_word_shrinks_and_impossible_text_is_refused():
    spec = captions.layout(270, 480)
    assert captions.draw("Otorrinolaringologista", 270, spec).getbbox()
    with pytest.raises(ValueError, match="não cabe"):
        captions.draw("x" * 400, 270, spec)


@pytest.mark.parametrize("motion", ["static", "zoom_in", "zoom_out_smooth", "pan_left", "tilt_up", "dutch"])
def test_whole_picture_never_loses_an_edge(tmp_path, cfg, motion):
    build(tmp_path / "ep", cfg, SIZES["vertical"], motions=(motion,), enquadramento="inteira", cor_fundo="#00ff00")
    for second in (0, 1.5, 2.9):
        shot = frame(tmp_path / "ep", "video.mp4", second)
        row = [shot.getpixel((x, 240)) for x in range(270)]
        assert any(r > 150 and g < 90 and b < 90 for r, g, b in row), (motion, second, "borda esquerda")
        assert any(b > 150 and r < 90 and g < 90 for r, g, b in row), (motion, second, "borda direita")
        top = shot.getpixel((135, 20))
        assert top[1] > 200 and top[0] < 60  # plain background, never blurred


def test_crop_stays_the_default_and_cuts_a_wide_picture(tmp_path, cfg):
    build(tmp_path / "ep", cfg, SIZES["vertical"], motions=("static",))
    shot = frame(tmp_path / "ep", "video.mp4", 1)
    assert not any(shot.getpixel((x, 240))[0] > 150 and shot.getpixel((x, 240))[1] < 80 for x in range(270))


def test_changing_the_framing_redraws_the_cached_clip(tmp_path, cfg):
    build(tmp_path / "ep", cfg, SIZES["vertical"], motions=("static",))
    stamp = tmp_path / "ep" / "clipes" / "cena_001.hash"
    before = stamp.read_text()
    cfg["video"]["enquadramento"] = "inteira"
    board = {"titulo": "Teste", "cenas": [{"id": 1, "texto": TEXT, "plano": "medium", "movimento": "static"}]}
    media.render(board, tmp_path / "ep", cfg)
    assert stamp.read_text() != before


@pytest.mark.parametrize("wrong", [{"enquadramento": "desfocado"}, {"cor_fundo": "red;movie=x"}, {"legenda_gravada": "sim"}])
def test_invalid_options_are_refused(tmp_path, cfg, wrong):
    with pytest.raises(StageResult, match="video.enquadramento"):
        build(tmp_path / "ep", cfg, SIZES["vertical"], **wrong)
