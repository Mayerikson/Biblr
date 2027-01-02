import importlib.util
import json
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("calendario", ROOT / "scripts" / "calendario.py")
cal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cal)
D = date


def q(n, area="a", tipo="constante", **x):
    return {"pergunta": n, "area": area, "tipo": tipo, **x}


def cfg(**x):
    return {"a_partir": D(2027, 2, 1), "semanas": 4, "reserva": 1, "dia": 1, "preparo": 5, "epocas": [], "fila": [q("R"), q("A"), q("B", "b"), q("C"), q("D", "b"), q("E")], **x}


def temas(p):
    return [p["datas"][s]["tema"] for s in p["slots"]]


def test_reserva_sai_primeiro_e_area_nao_se_repete_em_seguida():
    p = cal.plan(cfg())
    assert [i["pergunta"] for i in p["reserva"]] == ["R"] and temas(p) == ["A", "B", "C", "D"] and [i["pergunta"] for i in p["sobra"]] == ["E"]
    assert all(s.weekday() == 1 for s in p["slots"])


def test_epoca_sai_antes_do_prazo_e_quente_passa_na_frente_sem_perder_tema():
    epoca = {"nome": "Eclipse", "tema": "Sol", "avisar": D(2027, 1, 1), "limite": D(2027, 2, 6)}
    assert temas(cal.plan(cfg(epocas=[epoca]))) == ["Sol", "A", "B", "C"]
    hot = {"tema": "Quente", "porque": "x", "a_partir": D(2027, 2, 9), "limite": D(2027, 2, 12)}
    assert temas(cal.plan(cfg(epocas=[epoca], quentes=[hot]))) == ["Sol", "Quente", "A", "B"]
    tarde = cal.plan(cfg(quentes=[{**hot, "limite": D(2027, 2, 8)}], epocas=[{**epoca, "limite": D(2027, 1, 20)}]))
    assert {t for t, _ in tarde["fora"]} == {"Quente", "Sol"}


def test_duas_epocas_na_mesma_semana_a_de_prazo_menor_ganha():
    a, b = ({"nome": n, "tema": n, "avisar": D(2027, 1, 1), "limite": D(2027, 2, d)} for n, d in (("cedo", 9), ("tarde", 15)))
    p = cal.plan(cfg(a_partir=D(2027, 2, 9), epocas=[b, a]))
    assert temas(p)[0] == "cedo" and p["fora"] == [("tarde", "não coube antes do prazo")]


def test_sazonal_so_entra_no_mes_dele():
    p = cal.plan(cfg(semanas=6, fila=[q("R"), q("Mar", "s", "sazonal", meses=["mar"]), *[q(f"c{n}", f"{n}") for n in range(6)]]))
    assert p["datas"][D(2027, 3, 2)]["tema"] == "Mar" and temas(p).count("Mar") == 1


def test_fila_vazia_avisa_em_vez_de_inventar():
    p = cal.plan(cfg(fila=[q("R"), q("A")]))
    assert len(p["datas"]) == 1


def test_mede_e_compara_com_as_outras():
    class Wiki:
        def fetch(self, url):
            if "Falta" in url:
                raise ValueError("HTTP 404")
            return SimpleNamespace(data=json.dumps({"items": [{"views": 50 if "Cai" in url and n >= 108 else 100} for n in range(120)]}).encode())
    got = cal.measure(["Fica", "Igual", "Cai", "Falta"], D(2027, 1, 1), Wiki(), 0)
    assert got["Falta"] is None and got["Fica"]["tipo"] == "constante" and got["Cai"]["contra_as_outras"] == -50


def test_calendario_de_verdade_esta_em_dia(capsys):
    data = cal.load("turma-do-polvo")
    p = cal.plan(data)
    assert len(p["datas"]) == data["semanas"] and len(set(temas(p))) == data["semanas"] and len(p["reserva"]) == data["reserva"]
    assert all(s <= e["limite"] for s, d in p["datas"].items() for e in data["epocas"] if e["tema"] == d["tema"])
    assert all(i["en"] and i["es"] for i in data["fila"]) and cal.main(["--check"]) == 0
    with pytest.raises(SystemExit):
        cal.main(["--medir"])


def test_formato_nunca_repete_o_da_semana_anterior():
    lines = [l.split(" | ") for l in cal.page(cal.load("turma-do-polvo")).splitlines() if l[:3] in ("| 0", "| 1", "| 2", "| 3") and l.count(" | ") == 4]
    formats = [l[2] for l in lines]
    assert len(formats) == 13 and set(formats) == set(cal.FORMATOS) and all(a != b for a, b in zip(formats, formats[1:]))
