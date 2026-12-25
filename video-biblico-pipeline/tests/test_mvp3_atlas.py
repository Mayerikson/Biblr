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


# sessão 08: cenas com chegada e objetos

S08 = ROOT / "docs/mvp3/evidence/s08-video"


def lote(number=7):
    test = json.loads((S08 / f"cena-{number}.json").read_text(encoding="utf-8"))
    return atlas.story.load(ROOT / test["manifesto"]["arquivo"]), test


def test_scene_7_follows_the_manifest_time_and_the_cast_of_scene_1():
    scene, first = atlas.load(S08 / "cena-7.json"), {f["id"]: f["desenho"] for f in atlas.load()["figuras"]}
    assert atlas.check(scene) == []
    assert scene["quadros"] == 144 and scene["avisos"] == [] and scene["etiquetas"] is None
    assert [f["nome"] for f in scene["figuras"]] == ["Abrão", "Sarai", "Ló"]
    assert all({k: v for k, v in f["desenho"].items() if k != "rosto"} == first[f["id"]] for f in scene["figuras"])  # mesma roupa, cor e altura


def test_who_arrives_stops_with_both_feet_down_and_never_slides():
    scene = atlas.load(S08 / "cena-7.json")
    path = atlas.Path_(scene)
    frames = [atlas.walkers(scene, path, atlas.View(scene, n / 30)) for n in range(scene["quadros"])]
    for before, now in zip(frames, frames[1:]):
        for a, b in zip(before, now):
            assert b["gone"] >= a["gone"] - 1e-12  # ninguém anda para trás
            assert any(p[2] == 0 for p in b["pes"])  # nunca os dois pés no ar
            assert all(abs(p[3] - q[3]) < 1e-9 for p, q in zip(a["pes"], b["pes"]) if p[2] == q[2] == 0)
    assert all(p[2] == 0 for w in frames[-1] for p in w["pes"])
    assert all(a["gone"] == b["gone"] for a, b in zip(frames[-9], frames[-1]))


def _far_oak(a): a["objetos"]["itens"][0].update(lon=34.9)
def _low_oak(a): a["objetos"]["itens"][0].update(lat=32.1)
def _old_camera(a): a["camera"]["quadros"][0].update(lat=33.0, largura=2.9)
def _late_stop(a): a["figuras"]["percurso"]["lo"]["para_s"] = 4.7
def _old_name(a): a["rotulos"]["itens"][0].update(lon=35.2, lat=32.62)


@pytest.mark.parametrize("change,reason", [
    (_far_oak, "carvalho longe de Siquém"), (_low_oak, "zona da legenda"), (_old_camera, "ponto Siquém na zona da legenda"),
    (_late_stop, "não termina de parar"), (_old_name, "cobre o nome Canaã")])
def test_a_broken_arrival_is_refused(change, reason):
    data, test = lote()
    test = copy.deepcopy(test)
    change(test["ajustes"])
    assert any(reason in error for error in atlas.check(atlas.join(data, test)))


def test_who_stops_needs_a_place_to_stop():
    data, test = lote()
    del test["ajustes"]["figuras"]["percurso"]["lo"]
    with pytest.raises(ValueError, match="precisa de percurso"):
        atlas.join(data, test)


def test_who_walks_down_the_map_is_drawn_facing_the_way():
    data, test = lote()
    assert atlas.join(data, test)["vista"] == "tres_quartos" and atlas.load()["vista"] == "perfil"
    test["ajustes"]["figuras"]["vista"] = "costas"
    with pytest.raises(ValueError, match="vista sem desenho"):
        atlas.join(data, test)


def test_a_blank_face_is_refused_from_the_front():
    data, test = lote()
    del test["desenho"]["acrescenta"]["sarai"]
    with pytest.raises(ValueError, match="precisa de rosto"):
        atlas.join(data, test)


def test_the_staff_has_no_front_drawing_yet():
    data, test = parts()
    test["ajustes"]["figuras"]["vista"] = "tres_quartos"
    with pytest.raises(ValueError, match="cajado"):
        atlas.join(data, test)
