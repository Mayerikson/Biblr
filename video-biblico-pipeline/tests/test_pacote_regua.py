"""MVP12, régua automática: o corpo elimina, a maior nota ganha e o Founder só veta."""
import json
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from test_pacote_escolha import ler, linhas, mudar, pasta, textos  # noqa: E402, F401

from vbp import pacote  # noqa: E402
from vbp.state import sha256_file  # noqa: E402

POLVO = {"kind": "octopus", "body": [100, 400, 900, 900], "eyes": 1, "ears": 0, "muzzle": False, "head": None, "heads": 1, "legs": 5, "tails": 0, "merged": False}
GATO = POLVO | {"kind": "cat", "ears": 2, "muzzle": True, "head": [120, 500, 300, 700], "legs": 4, "tails": 1}
SEM_CABECA = GATO | {"eyes": 0, "ears": 0, "muzzle": False, "head": None}


def olhar(seen, parts=("eye", "nose")):
    return lambda question, _: {"parts": list(parts)} if question.startswith("List") else seen


@pytest.fixture
def capa(tmp_path):
    Image.new("RGB", (1280, 720), (90, 60, 40)).save(tmp_path / "c.jpg")
    return tmp_path / "c.jpg"


@pytest.mark.parametrize("seen, situation", [
    (POLVO, "OK"), (GATO, "OK"), ({"kind": "none"}, "SEM CORPO"), ({"kind": "none", "eyes": 2}, "DEFEITO"), (SEM_CABECA, "DEFEITO"),
    (POLVO | {"legs": 0}, "DEFEITO"), (POLVO | {"legs": 12}, "DEFEITO"),      # massa sem braço; braço a mais
    (GATO | {"legs": 0}, "OK"),                                              # rosto de perto: pata não precisa aparecer
    (None, "NÃO CONFERIDO"),
])
def test_body_check(capa, seen, situation):
    row = pacote.conferir_corpo(capa, olhar(seen))
    assert row["situacao"] == situation and bool(row["motivos"]) == (situation in ("DEFEITO", "NÃO CONFERIDO"))


def test_one_doubtful_look_at_the_head_is_enough_on_a_cover(capa):
    """O caso real do teste de aceite: a IA jurou que havia cabeça, e no pedaço apontado só havia pata e pelo."""
    looks = iter([GATO, {"parts": ["paw", "fur"]}, GATO | {"head": None}])
    row = pacote.conferir_corpo(capa, lambda *_: next(looks))
    assert row["situacao"] == "DEFEITO" and "cabeça" in row["motivos"][0]


def test_explanation_cover_is_checked_in_the_original_scene(pasta, monkeypatch):  # noqa: F811
    seen = []
    monkeypatch.setattr(pacote, "conferir_corpo", lambda path, _: seen.append(path.name) or {"situacao": "OK", "motivos": []})
    julgada(pasta, [], tipo="explicacao")
    assert seen == ["original-1.jpg", "original-2.jpg", "original-3.jpg"]


def julgada(folder, looks, tipo="foco"):
    """Três capas com medidas iguais; a segunda com a maior nota."""
    facts = {"letra_no_celular_px": 14, "assunto_pct": 30, "contraste": 8}
    rows = []
    for n in (1, 2, 3):
        Image.new("RGB", (1280, 720), (n * 60, 40, 90)).save(folder / f"capa-{n}.jpg")
        rows.append({"capa": n, "quadro": float(n), "texto": "Sangue azul", "vetada": False, "avisos": [], "pontos": {}, "tipo": tipo, "original": f"original-{n}.jpg",
                     "horizontal": facts | {"arquivo": f"capa-{n}.jpg", "sha256": sha256_file(folder / f"capa-{n}.jpg")}})
    mudar(folder, "capas.json", capas=rows, rodada=1)
    (folder / "recortes.json").write_text(json.dumps([{"quadro": float(n), "recusada": None} for n in (1, 2, 3)]), encoding="utf-8")
    grades, seen = iter([7, 9, 5]), iter(looks)
    return pacote.julgar(folder, "Por que o polvo tem três corações?", "fala", "m",
                         ask=lambda *_: dict.fromkeys(pacote.JULGADOS, next(grades)), olhar=lambda *_: next(seen))


def test_defect_and_doubt_eliminate_even_the_highest_score(pasta):  # noqa: F811
    data = julgada(pasta, [POLVO, None, POLVO | {"legs": 0}])
    assert [r["vetada"] for r in data["capas"]] == [False, True, True] and data["capas"][1]["pontos"]["total"] > data["capas"][0]["pontos"]["total"]
    assert data["capa_recomendada"] == 1 and not data["nenhuma_passou"]
    pack = ler(pasta)
    assert pack["capas"] == ["capa-1.jpg"] and pack["capa_escolhida"] == "capa-1.jpg" and pack["aprovado_em"] is None
    assert pacote.CONFERIR_CAPA not in pack["pendencias"]      # corpo conferido pela régua
    assert [r["recusada"] is None for r in ler(pasta, "recortes.json")] == [True, False, False]      # a cena ruim não volta


def test_when_none_passes_nothing_is_delivered(pasta):  # noqa: F811
    data = julgada(pasta, [None] * 3)
    assert data["nenhuma_passou"] and data["capa_recomendada"] is None and ler(pasta)["capa_escolhida"] is None


def test_highest_score_wins_and_each_veto_moves_to_the_next(pasta):  # noqa: F811
    data = julgada(pasta, [POLVO] * 3)
    assert data["capa_recomendada"] == 2 and ler(pasta)["capa_escolhida"] == "capa-2.jpg"
    assert "de 100" in pacote.motivo(data["capas"][1])
    for veto, left in ((2, "capa-1.jpg"), (1, "capa-3.jpg"), (3, None)):
        pacote.vetar(pasta, veto)
        assert ler(pasta)["capa_escolhida"] == left
    first = ler(pasta)["titulos"]
    assert pacote.vetar_titulo(pasta) == first[1] == ler(pasta)["titulo_escolhido"]
    with pytest.raises(ValueError, match="não há outro título"):
        pacote.vetar_titulo(pasta)


def test_building_again_is_free_until_the_founder_answers(pasta):  # noqa: F811
    data = julgada(pasta, [POLVO] * 3)
    args = pasta, pasta, textos("x"), data
    assert pacote.montar(*args)["capa_escolhida"] == "capa-2.jpg"
    pacote.montar(*args)      # a escolha da régua não conta como resposta do Founder
    pacote.escolher(pasta, capa=1)
    with pytest.raises(ValueError, match="--refazer"):
        pacote.montar(*args)


@pytest.mark.parametrize("text, points", [("Sangue azul", 20), ("Um para de bater", 18), ("Tem um sensor bem aqui", 15)])
def test_few_words_are_worth_five_points(text, points):
    row = pacote.pontuar({"letra_no_celular_px": 14, "assunto_pct": 30, "contraste": 8}, text, "T", 20, None)
    assert row["criterios"]["leitura"]["medido"] == points


def test_title_says_the_animal_and_the_question_and_then_the_shortest():
    names = ["O sangue do polvo é azulado", "Como funciona o coração do polvo?", "Os três corações do polvo batem sem parar", "Por que o polvo tem três corações?"]
    got = [t["titulo"] for t in pacote.ordenar_titulos([{"titulo": n} for n in names], "Por que o polvo tem três corações?")]
    assert got[0] == names[3] and got[-1] == names[0]


def test_a_vetoed_cover_without_points_does_not_stop_the_rule():
    rows = linhas(2)
    rows[0]["pontos"]["total"], rows[2]["pontos"]["total"] = 60, 70
    assert pacote.recomendar(rows) == 3


def test_cover_without_a_known_animal_or_swapped_still_needs_eyes(pasta):  # noqa: F811
    julgada(pasta, [POLVO, {"kind": "none"}, POLVO])
    assert ler(pasta)["capa_escolhida"] == "capa-2.jpg" and pacote.CONFERIR_CAPA in ler(pasta)["pendencias"]
    pacote.escolher(pasta, capa=1)
    assert pacote.CONFERIR_CAPA not in ler(pasta)["pendencias"]
    (pasta / "capa-3.jpg").write_bytes(b"outra")
    pacote.escolher(pasta, capa=3)
    assert pacote.CONFERIR_CAPA in ler(pasta)["pendencias"]
