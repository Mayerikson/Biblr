import copy
import importlib.util
from pathlib import Path

import pytest

from vbp.config import load_config
from vbp.renderers.base import RenderRequest
from vbp.renderers.ffmpeg import FFmpegRenderer

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mvp3_storyboard", ROOT / "scripts" / "mvp3_storyboard.py")
story = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story)


def test_manifest_matches_the_approved_script_and_fits_every_pace():
    data = story.load()
    assert story.check(data) == []
    assert sum(len(s["texto"].split()) for s in data["cenas"]) == 98
    ends = {pace: story.timeline(data, pace)[-1]["fim"] / 30 for pace in (110, 120, 140)}
    assert ends[140] < ends[120] == 55 < ends[110] <= 60


def _word(d): d["cenas"][0]["texto"] = d["cenas"][0]["texto"].replace("Canaã", "Egito")
def _pause(d): d["cenas"][8]["pausa_s"] += 1
def _camera(d): d["cenas"][0]["camera"]["quadros"][1]["lon"] = 48
def _dead(d): d["cenas"][5]["figuras"].append({"id": "tera", "onde": {"lugar": "hara", "desvio": [0, 0]}, "acao": "andar"})
def _moses(d): d["cenas"][5]["figuras"].append({"id": "moises", "onde": {"lugar": "hara", "desvio": [0, 0]}, "acao": "andar"})
def _band(d): d["faixa_aviso"]["altura"] = 800
def _pale(d): d["faixa_aviso"]["fundo"] = [200, 190, 160]
def _empty(d): d["cenas"][2]["contrato"]["nao_mostra"] = []


@pytest.mark.parametrize("change,reason", [
    (_word, "difere do roteiro"), (_pause, "passa de 60 s"), (_camera, "câmera sai do mapa"), (_dead, "já saiu da história"),
    (_moses, "figura sem ficha"), (_band, "encosta na legenda"), (_pale, "contraste"), (_empty, "contrato incompleto")])
def test_a_broken_manifest_is_refused(change, reason):
    data = copy.deepcopy(story.load())
    change(data)
    assert any(reason in error for error in story.check(data))


@pytest.mark.parametrize("pace", [110, 120, 140])
def test_notices_never_overlap_and_last_long_enough_to_read(pace):
    data = story.load()
    first, second = story.notices(data, pace)
    assert first["sai"] <= second["entra"]
    for notice in (first, second):
        assert (notice["sai"] - notice["entra"]) / 30 >= notice["leitura_s"] + 2 * data["faixa_aviso"]["transicao_s"]


def test_camera_format_also_describes_the_red_sea_scene():
    """Pixels calculados pela classe Cam do G0 (atlas.py, cena 0), sem mudar o código dela."""
    start = {"lon": 32.45, "lat": 30.17, "largura": (2720 - 340 * story.ease(.2)) / 900, "inclinacao": .46, "giro": -.05, "alvo_y": .5}
    end = {**start, "lon": 32.42, "lat": 30.13, "largura": (2720 - 340 * story.ease(1.3 / 1.5)) / 900, "giro": -.02}
    assert story.project(start, 30, 31.83, 30.80, (1920, 1080)) == pytest.approx((612.87, 209.98), abs=.01)
    assert story.project(end, 30, 33.3, 29.6, (1920, 1080)) == pytest.approx((1546.65, 890.19), abs=.01)


def test_the_existing_renderer_reads_the_board(tmp_path):
    cfg = load_config(path=tmp_path / "none.toml", overrides={"video": {"continuous_shot_clock": True}})
    issues = FFmpegRenderer().validate(RenderRequest(board=story.board(story.load()), episode_dir=tmp_path, config=cfg, run_id="s06"))
    assert {i.split(":")[0] for i in issues} <= {"audio_missing", "ffmpeg_not_found", "ffprobe_not_found"}
