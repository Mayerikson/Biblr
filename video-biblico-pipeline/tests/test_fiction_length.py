"""A story that runs long loses whole sentences by rank; the code counts, never the model."""
import json

import pytest

from conftest import SpyProvider
from test_autonomy import fake, world  # noqa: F401
from vbp import script as script_mod

LONG = {
    "titulo": "A garrafa", "texto_thumbnail": "O SINAL", "tom": "intimo",
    "gancho": "Uma garrafa de vidro grosso sobe nas redes com um papel úmido. Quem ainda escreve para aquela praia?",
    "secoes": [
        {"titulo": "a", "texto": "Elias limpa o convés em movimentos lentos. O papel pergunta se ainda existe alguém ali. "
                                 "No verso, ele desenha o próprio cais. A maresia cobre as tábuas gastas do barco velho."},
        {"titulo": "b", "texto": "A névoa esconde o horizonte inteiro. Ele despeja o último óleo na lanterna do cais. "
                                 "O barco fica no escuro. O vento sopra frio sobre a areia vazia da praia."}],
    "conclusao": "Um motor ecoa na bruma. Uma mulher desembarca na luz com a garrafa na mão.",
    "descricao_youtube": "História de ficção criada com IA."}
CLIMATE = [3, 6, 7, 10, 2]  # weather and repetition first


def spoken(story):
    return script_mod.full_text(story)


def test_only_whole_sentences_leave_and_the_limit_is_met():
    before = [line.split(". ", 1)[1] for line in script_mod.numbered_sentences(LONG)]
    limit = script_mod.word_count(spoken(LONG)) - 15
    short = script_mod.trim_to(LONG, {"ordem": CLIMATE}, limit)
    after = [line.split(". ", 1)[1] for line in script_mod.numbered_sentences(short)]
    assert script_mod.word_count(spoken(short)) <= limit
    assert [s for s in before if s in after] == after and len(after) < len(before)
    assert script_mod.trim_to(LONG, {"ordem": CLIMATE}, 10_000) == LONG


@pytest.mark.parametrize("order", [None, [], {"ordem": "3"}, {"ordem": [True, 0, -2, 99, "4", 3, 3]},
                                   {"ordem": list(range(1, 13))}])
def test_bad_rankings_never_remove_the_ends_or_empty_a_part(order):
    short = script_mod.trim_to(LONG, order, 1)
    assert short["gancho"].startswith("Uma garrafa de vidro") and short["conclusao"].endswith("garrafa na mão.")
    assert short["gancho"] and short["conclusao"] and all(section["texto"] for section in short["secoes"])


def generate(world, make_pipeline, rank):  # noqa: F811
    words = script_mod.word_count(spoken(LONG))
    world["cfg"]["video"].update(duracao_alvo_min=(words - 25) / 140)
    world["cfg"]["roteiro"]["tolerancia_palavras"] = .2

    def respond(prompt):
        if prompt.startswith("ETAPA: roteiro\n"):
            return json.dumps(LONG, ensure_ascii=False)
        if prompt.startswith("ETAPA: ficcao_corte"):
            return rank
        if prompt.startswith("ETAPA: ficcao_revisao"):
            return "{}"
        return fake(prompt)

    spy = SpyProvider(respond)
    summary = make_pipeline(providers=[spy], config=world["cfg"]).run("EP001", until="ROTEIRO")
    return summary["stages"][-1]["status"], spy.prompts


def test_long_story_is_trimmed_instead_of_refused(world, make_pipeline):  # noqa: F811
    status, prompts = generate(world, make_pipeline, json.dumps({"ordem": CLIMATE}))
    assert status == "PASS"
    saved = json.loads((world["dir"] / "roteiro.json").read_text(encoding="utf-8"))
    assert script_mod.word_count(spoken(saved)) <= script_mod.word_limits(world["cfg"])[1]
    assert "desenha o próprio cais" in spoken(saved)
    assert sum(p.startswith("ETAPA: roteiro\n") for p in prompts) == 1
    assert "3. Elias limpa o convés" in next(p for p in prompts if p.startswith("ETAPA: ficcao_corte"))


def test_useless_ranking_keeps_the_refusal(world, make_pipeline):  # noqa: F811
    status, _ = generate(world, make_pipeline, '{"ordem": []}')
    assert status == "BLOCKED" and (world["dir"] / "roteiro.rejeitado.json").is_file()
