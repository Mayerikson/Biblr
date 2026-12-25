import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mvp3_atlas", ROOT / "scripts" / "mvp3_atlas.py")
atlas = importlib.util.module_from_spec(spec)
spec.loader.exec_module(atlas)


def parts():
    test = json.loads(atlas.TEST.read_text(encoding="utf-8"))
    return atlas.story.load(ROOT / test["manifesto"]["arquivo"]), test


def test_the_scene_comes_from_the_approved_manifest_and_passes():
    scene = atlas.load()
    assert atlas.check(scene) == []
    assert scene["quadros"] == 312  # 10,4 s a 30 quadros por segundo
    assert [f["nome"] for f in scene["figuras"]] == ["Terá", "Abrão", "Sarai", "Ló"]
    assert [n["linhas"] for n in scene["avisos"]] == [
        ["Local de Ur e caminho aproximados.", "O local de Ur é debatido."],
        ["Em Gênesis 11 e 12, Abraão ainda se chama Abrão."]]


def test_a_changed_manifest_is_refused(tmp_path):
    test = parts()[1]
    test["manifesto"]["sha256"] = "0" * 64
    copy_ = tmp_path / "cena.json"
    copy_.write_text(json.dumps(test), encoding="utf-8")
    with pytest.raises(ValueError, match="manifesto mudou"):
        atlas.load(copy_)


def test_an_action_without_a_drawing_is_refused():
    data, test = parts()
    test["cena"] = 9  # altar e carvalho ainda não têm desenho
    with pytest.raises(ValueError, match="ainda sem desenho.*altar"):
        atlas.join(data, test)


def _west(a): a["camera"]["quadros"][1]["lon"] = 38
def _old_ur(a): a["rotulos"]["itens"][0].update(lon=48.9)
def _late(a): a["avisos"]["itens"][1] = {"id": "nome_abrao", "entra_s": 5.7, "dura_s": 4.3}
def _fast(a): a["avisos"]["itens"][1]["dura_s"] = 2
def _tall(a): a["figuras"]["altura_graus"] = 2.4
def _route(a): a["rota"]["linha"][1][1] = .8


@pytest.mark.parametrize("change,reason", [
    (_west, "câmera sai do mapa"), (_old_ur, "nome Ur cortado"), (_late, "depois da primeira menção"),
    (_fast, "rápido demais"), (_tall, "fora da área livre"), (_route, "difere do manifesto")])
def test_a_broken_scene_is_refused(change, reason):
    data, test = parts()
    test = copy.deepcopy(test)
    change(test["ajustes"])
    assert any(reason in error for error in atlas.check(atlas.join(data, test)))


def test_the_foot_on_the_ground_stays_at_the_same_place_of_the_map():
    scene = atlas.load()
    path, tall = atlas.Path_(scene), scene["altura"]
    held, moves = 0, 0
    before = atlas.walkers(scene, path, atlas.View(scene, 2.0))[0]
    for n in range(61, 200):
        now = atlas.walkers(scene, path, atlas.View(scene, n / 30))[0]
        for old, new in zip(before["pes"], now["pes"]):
            if old[2] == new[2] == 0:  # apoiado nos dois quadros
                assert abs(old[3] - new[3]) < 1e-9
                held += 1
            else:
                moves += 1
        assert any(p[2] == 0 for p in now["pes"])  # nunca os dois pés no ar
        before = now
    assert held > 100 and moves > 100 and tall > 0


def test_name_tags_are_large_enough_for_a_phone_and_never_jump():
    scene = atlas.load()
    assert scene["etiquetas"]["corpo_px"] * 390 / 1920 >= 13  # celular em pé, como os avisos
    path, last = atlas.Path_(scene), {}
    for n in range(scene["quadros"]):
        view = atlas.View(scene, n / 30)
        now = {t["id"]: t["x"] for t in atlas.tags(scene, view, atlas.walkers(scene, path, view), n / 30) if t["visivel"] > .1}
        assert all(abs(x - last[k]) < 12 for k, x in now.items() if k in last), n
        last = now


def test_the_manifest_carries_the_scene_that_was_scored():
    data, test = parts()
    change, first = test["ajustes"], data["cenas"][0]
    assert data["mapas"]["largo"]["limites"] == change["mapa"]["limites"]
    assert first["camera"]["quadros"] == change["camera"]["quadros"][:2]
    assert {f["id"]: f["onde"]["atraso"] for f in first["figuras"]} == change["figuras"]["atraso"]
    assert first["altura_graus"] == change["figuras"]["altura_graus"]
    assert first["etiquetas"]["corpo_px"] == change["etiquetas"]["corpo_px"]
    assert data["faixa_aviso"]["altura_uma_linha"] == change["avisos"]["altura_uma_linha"]
    shown = atlas.load()["avisos"]
    for plan, drawn in zip(atlas.story.notices(data, 120), shown):
        assert abs(plan["entra"] / 30 - drawn["entra"]) < 1 / 30 and abs(plan["sai"] / 30 - drawn["sai"]) < 1 / 30
