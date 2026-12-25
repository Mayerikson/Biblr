import copy
import importlib.util
import itertools
import json
import math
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
    test["cena"] = 5  # as formas de família ainda não têm desenho
    with pytest.raises(ValueError, match="ainda sem desenho.*famílias"):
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


def test_scene_8_brightens_the_whole_frame_and_comes_back():
    scene = atlas.load(S08 / "cena-8.json")
    assert atlas.check(scene) == [] and scene["quadros"] == 198
    light = [atlas.light_at(scene, n / 30) for n in range(198)]
    assert light[0] == 0 and max(light) > .99 and light[-1] < .02
    assert [f["nome"] for f in scene["figuras"]] == ["Abrão"] and [o["id"] for o in scene["objetos"]] == ["carvalho"]


def test_scene_9_finishes_the_altar_on_the_last_word_with_feet_still():
    scene = atlas.load(S08 / "cena-9.json")
    assert atlas.check(scene) == [] and scene["quadros"] == 147
    path = atlas.Path_(scene)
    held = []
    for n in range(147):
        view = atlas.View(scene, n / 30)
        person = atlas.walkers(scene, path, view)[0]
        by = {o["id"]: o for o in atlas.things(scene, view)}
        now = atlas.work(scene, n / 30, by["altar"], by["pedras_soltas"], person)
        held.append(now["pedra"])
        assert all(p[2] == 0 for p in person["pes"])  # os dois pés no chão
    assert [k for k, _ in itertools.groupby(held)] == [9, None, 10, None]  # uma pedra por vez, em ordem


def test_scenes_7_8_and_9_share_the_place():
    seven, eight, nine = (atlas.load(S08 / f"cena-{n}.json") for n in (7, 8, 9))
    oak = [next(o for o in s["objetos"] if o["id"] == "carvalho") for s in (seven, eight, nine)]
    assert oak[0] == oak[1] == oak[2] and seven["paisagem"] == eight["paisagem"] == nine["paisagem"]
    stop = seven["figuras"][0]["percurso"]["fim"]
    assert stop == eight["figuras"][0]["lugar"]["onde"] == nine["figuras"][0]["lugar"]["onde"]
    assert {k: v for k, v in eight["camera"][-1].items() if k != "t"} == {k: v for k, v in nine["camera"][0].items() if k != "t"}


def _flash(a): a["luz"]["quadros"] = [[0, 0], [1, 0], [1.1, 1], [6.5, 0]]
def _stays_bright(a): a["luz"]["quadros"] = [[0, 0], [3, 1], [7, 1]]
def _late_altar(a): a["obra"]["pedras"][-1]["assenta_s"] = 4.4
def _far_altar(a): a["objetos"]["itens"][1]["lon"] = 35.6


@pytest.mark.parametrize("number,change,reason", [
    (8, _flash, "claridade"), (8, _stays_bright, "claridade"), (9, _late_altar, "última palavra"), (9, _far_altar, "altar longe")])
def test_a_broken_light_or_altar_is_refused(number, change, reason):
    data, test = lote(number)
    change(test["ajustes"])
    assert any(reason in error for error in atlas.check(atlas.join(data, test)))


def test_the_stone_is_carried_without_a_jump():
    scene = atlas.load(S08 / "cena-9.json")
    path, last = atlas.Path_(scene), None
    for n in range(147):
        view = atlas.View(scene, n / 30)
        by = {o["id"]: o for o in atlas.things(scene, view)}
        now = atlas.work(scene, n / 30, by["altar"], by["pedras_soltas"], atlas.walkers(scene, path, view)[0])
        if last:
            assert math.dist(now["mao"], last["mao"]) < .07, n  # a versão com nota 3,8 chegava a 0,23 da altura do corpo por quadro
        if now["troca"]:  # parada enquanto muda de camada
            assert not last or not last["troca"] or math.dist(now["mao"], last["mao"]) < .005, n
        last = now


def test_the_body_bends_from_the_hip_with_the_feet_in_place():
    assert atlas.bend(0, .3, .2) == (0, 0)
    hip, shoulder = atlas.bend(-.46, .3, 0)[0], atlas.bend(-.755, .3, 0)[0]
    assert hip < shoulder * .4
    assert atlas.bend(-.755, 0, .2)[1] - atlas.bend(-.46, 0, .2)[1] == pytest.approx(-.295)  # quem encurta são as pernas


def test_scene_2_carries_the_notice_from_scene_1_without_a_jump():
    first, second = atlas.load(), atlas.load(S08 / "cena-2.json")
    assert atlas.check(second) == [] and second["quadros"] == 105
    notice = second["avisos"][0]
    assert notice["linhas"] == first["avisos"][1]["linhas"]
    assert first["cena_s"] + notice["sai"] == pytest.approx(first["avisos"][1]["sai"], abs=.01)
    assert atlas.shift_at(second, 0) == atlas.shift_at(first, first["cena_s"]) == 112 and atlas.shift_at(second, 3.4) == 0


def test_scene_3_only_changes_tera():
    scene, second = atlas.load(S08 / "cena-3.json"), atlas.load(S08 / "cena-2.json")
    assert atlas.check(scene) == [] and scene["quadros"] == 96
    path = atlas.Path_(scene)
    first, last = (atlas.walkers(scene, path, atlas.View(scene, n / 30)) for n in (0, 95))
    assert [w.get("some") for w in first] == [0, None, None, None] and last[0]["some"] == 1
    ends = {f["id"]: f["percurso"]["fim"] for f in second["figuras"]}
    assert all(f["lugar"]["onde"] == ends[f["id"]] for f in scene["figuras"])  # onde pararam na cena 2
    assert {k: v for k, v in second["camera"][-1].items() if k != "t"} == {k: v for k, v in scene["camera"][0].items() if k != "t"}


def test_scene_4_cuts_instead_of_turning():
    scene = atlas.load(S08 / "cena-4.json")
    assert atlas.check(scene) == [] and scene["quadros"] == 291
    first, second = scene["planos"]
    assert first["trecho"][1] == second["trecho"][0] and (first["trecho"][0], second["trecho"][1]) == (0, 291)
    assert abs(first["trecho"][1] / 30 - scene["legenda"][2][0] / 1000) <= 1 / 30  # o corte entra com a segunda frase
    sides = []
    for shot in (first, second):
        assert shot["rota_oculta"] and shot["rotulos"] == [] and "tera" not in [f["id"] for f in shot["figuras"]]
        path = atlas.Path_(shot)
        rows = [atlas.walkers(shot, path, atlas.View(shot, n / 30))[0] for n in range(*shot["trecho"])]
        assert len({w.get("lado", shot["olhar"]) for w in rows}) == 1  # ninguém muda de lado dentro do plano
        sides.append(rows[0].get("lado", shot["olhar"]))
    assert sides == [1, -1]
    assert [f["lugar"]["onde"] for f in first["figuras"]] == [f["lugar"]["onde"] for f in second["figuras"]]


def _hidden_city(a): a["figuras"]["percurso"]["tera"]["fim"] = [39.10, 36.80]


def test_nobody_may_cover_the_city():
    data, test = lote(2)
    _hidden_city(test["ajustes"])
    assert any("cobre a cidade" in e for e in atlas.check(atlas.join(data, test)))


def test_the_full_step_rolls_from_heel_to_toe_and_never_slides():
    before = atlas.tread(0)
    assert before[2] < 0  # pousa de calcanhar
    for n in range(1, 400):
        now = atlas.tread(n / 400)
        assert abs(now[0] - before[0]) < .05 and abs(now[1] - before[1]) < .01 and abs(now[2] - before[2]) < .05  # sem salto
        if n / 400 < atlas.GROUND:
            assert now[1] == 0 and now[0] - before[0] == pytest.approx(-4 / 400)  # recua o que o corpo avança
        before = now
    assert atlas.tread(.55)[2] > .4  # sai com o calcanhar erguido
    assert all(min(atlas.tread(c / 100)[1], atlas.tread(c / 100 + .5)[1]) == 0 for c in range(100))  # sempre um pé no chão


def test_scene_2_walks_at_the_pace_of_scene_1():
    scene = atlas.load(S08 / "cena-2.json")
    path = atlas.Path_(scene)
    for figure in scene["figuras"]:
        way = atlas.Arrival(scene, path, figure)
        assert .8 < (way.end - way.begin) / way.pace / (way.stop - way.brake / 2) < .95  # a cena 1 tem 0,86; a revisão 1 tinha 1,3


def test_scene_5_draws_equal_families_everywhere_and_then_leaves_them_still():
    scene = atlas.load(S08 / "cena-5.json")
    assert atlas.check(scene) == [] and scene["quadros"] == 243
    assert scene["rota_oculta"] and scene["rotulos"] == [] and [f["id"] for f in scene["figuras"]] == ["abrao"]
    crowd, plan = atlas.families(scene), scene["familias"]
    assert crowd == atlas.families(scene) and len(crowd) > 80  # sempre as mesmas
    assert all(set(q) == {"lon", "lat", "longe", "comeca_s"} for q in crowd)  # nenhuma tem tamanho, cor ou nome próprio
    lon0, lat0 = plan["a_partir_de"]
    assert all(sum((q["lon"] > lon0) == east and (q["lat"] > lat0) == north for q in crowd) >= 8 for east in (0, 1) for north in (0, 1))  # em todas as direções
    last = atlas.View(scene, 8.0)
    spots = [last.at(q["lon"], q["lat"]) for q in crowd]
    assert any(x < 40 for x, _ in spots) and any(x > 1880 for x, _ in spots) and any(y > 1040 for _, y in spots)  # saem pelas bordas


def test_scene_6_marches_where_it_faces_with_the_full_step():
    scene = atlas.load(S08 / "cena-6.json")
    assert atlas.check(scene) == [] and scene["quadros"] == 204
    assert [f["id"] for f in scene["figuras"]] == ["abrao", "sarai", "lo"]
    path = atlas.Path_(scene)
    rows = [atlas.walkers(scene, path, atlas.View(scene, n / 30)) for n in range(204)]
    for before, now in zip(rows, rows[1:]):
        for a, b in zip(before, now):
            assert b["gone"] > a["gone"] and any(p[2] == 0 for p in b["pes"])
            assert all(abs(p[3] - q[3]) < 1e-9 for p, q in zip(a["pes"], b["pes"]) if p[2] == q[2] == 0)
    assert scene["vista"] == "tres_quartos"  # o perfil foi recusado: "personagens anda de lado"
    for before, now in zip(rows, rows[1:]):
        for a, b in zip(before, now):  # no papel do mapa, sempre para baixo e para a esquerda, para onde olham
            (x0, y0), (x1, y1) = (atlas.View(scene, 3).at(*path.at(w["gone"])) for w in (a, b))
            assert x1 < x0 and .7 < (y1 - y0) / (x0 - x1) < 1.6


def _crowded(a): a["familias"]["espaco_graus"] = .5
def _slow_families(a): a["familias"]["termina_s"] = 7.6


@pytest.mark.parametrize("change,reason", [(_crowded, "umas sobre as outras"), (_slow_families, "não terminam")])
def test_bad_families_are_refused(change, reason):
    data, test = lote(5)
    change(test["ajustes"])
    assert any(reason in error for error in atlas.check(atlas.join(data, test)))
