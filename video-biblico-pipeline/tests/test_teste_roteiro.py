"""O teste de roteiro recusa o que foi combinado e não mostra ao modelo o roteiro escrito antes."""
import copy
import json

import pytest

from scripts import teste_roteiro as t

MATERIAL = json.loads((t.Path(__file__).parents[1] / "docs/mvp7/provas/coruja-para-o-gemma.json").read_text(encoding="utf-8"))
FALAS = ["Texto de mentira, feito só para testar a conferência do programa agora.", "Aqui entra uma pergunta qualquer, sem valor nenhum de roteiro de verdade, só de teste mesmo?", "Banana verde cai do caminhão na rua molhada da cidade pequena.",
         "O relógio da cozinha parou ontem e ninguém da casa percebeu.", "Girou 270 graus a tampa do pote velho de doce antigo.", "Janela aberta deixa entrar vento, folha seca e barulho de moto.", "Quase não se mexe o portão enferrujado do vizinho da esquina."]


def falso():
    steps, facts = ["problema", "duvida", "pista", "pista", "pista", "virada", "fecho"], [[], [], [2], [], [1], [3], []]
    return {"titulo": "x", "cenas": [{"passo": s, "fala": f, "filmagem": c, "fatos": k} for s, f, c, k in zip(steps, FALAS, (2, 4, 7, 13, 14, 16, 20), facts)]}


def test_modelo_certo_passa():
    assert t.conferir(falso(), MATERIAL) == []


@pytest.mark.parametrize("where,change,why", [(2, {"filmagem": 99}, "não existe"), (2, {"filmagem": 2}, "repetida"), (2, {"fala": FALAS[0]}, "repete a fala"), (2, {"fatos": [2, 9]}, "não está na lista"),
    (2, {"fala": "Ela enxerga 40 vezes melhor que qualquer outro bicho da mata fechada."}, "número fora"), (2, {"fala": "Isso ajuda na caça de ratos pequenos no meio do mato alto."}, "fala de 'caca'"),
    (2, {"fatos": [3]}, "antes da virada"), (3, {"fala": "Repare bem nisto aqui: os olhos dela quase não se mexem para os lados."}, "antes da virada"), (5, {"passo": "pista"}, "fora do molde"), (4, {"fatos": []}, "não usou os fatos [1]")])
def test_cada_regra_recusa(where, change, why):
    data = falso()
    data["cenas"][where] |= change
    assert any(why in w for w in t.conferir(data, MATERIAL))


def test_formato_especies_e_tamanho():
    assert t.conferir(None, MATERIAL) == t.conferir({"cenas": ["oi"]}, MATERIAL) == ["resposta fora do formato"]
    data = falso()
    for part, clip in zip(data["cenas"], (1, 2, 6, 8, 11, 15, 27)):
        part["filmagem"] = clip
    assert any("espécies" in w for w in t.conferir(data, MATERIAL))
    data["cenas"] = data["cenas"][:5]
    assert any("5 cenas" in w for w in t.conferir(data, MATERIAL))


def test_pedido_nao_mostra_o_roteiro_anterior():
    old = json.loads((t.Path(__file__).parents[1] / "docs/mvp7/provas/coruja.json").read_text(encoding="utf-8"))
    for start in t.COMECOS:
        prompt = t.pedido(MATERIAL, start)
        assert not [p["fala"] for p in old["trechos"] if p["fala"].rstrip(".?,") in prompt]
        assert len(MATERIAL["filmagens"]) == 28 and all(f["aparece"] in prompt for f in MATERIAL["filmagens"]) and len(prompt) < 9000


def test_recusada_aparece_como_veio():
    data = falso()
    data["cenas"][1]["filmagem"] = 99
    row = {"versao": 1, "recusas": t.conferir(data, MATERIAL), "roteiro": copy.deepcopy(data), "bruto": ""}
    page = t.pagina([row], MATERIAL)
    assert "RECUSADA" in page and "1 de 1" in page and all(f in page for f in FALAS)
