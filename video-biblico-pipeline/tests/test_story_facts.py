"""Roteiro preso aos fatos: defeitos provados na sessão 05 do MVP3 e regressão da história da garrafa."""
import copy
import importlib.util
import json

import pytest

from conftest import ROOT, SpyProvider
from vbp import script as script_mod
from vbp import story_facts as facts
from vbp.config import load_config

S01, S05 = (ROOT / "docs" / "mvp3" / "evidence" / n for n in ("s01-roteamento", "s05-roteiro"))


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


ABRAAO, GARRAFA = facts.load(S05 / "abraao.json"), facts.load(S05 / "garrafa.json")
VERSES = read(S05 / "versiculos.json")


def literal(spec):
    """Texto sintético: os próprios fatos. Serve à conferência; não é o roteiro."""
    parts = [(f["id"], s.strip() + ".") for f in spec["fatos"] for s in f["texto"].split(".") if s.strip()]
    return {"frases": [{"fato": i, "texto": t} for i, t in parts]}


def swap(data, fact, text):
    lines = [x for x in data["frases"] if x["fato"] != fact]
    at = next(i for i, x in enumerate(data["frases"]) if x["fato"] == fact)
    return {"frases": [*lines[:at], {"fato": fact, "texto": text}, *lines[at:]]}


@pytest.mark.parametrize("spec", [ABRAAO, GARRAFA])
def test_the_facts_themselves_pass(spec):
    assert facts.check(literal(spec), spec) == []


# ---- defeitos do conferidor da sessão 01, sobre uma resposta real do Gemma 4 12B

def session_01():
    spec = importlib.util.spec_from_file_location("s01_texto", S01 / "texto.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    case = next(c for c in module.DADOS["casos"] if c["id"] == "genesis12")
    rows = read(S01 / "texto-gemma4-12b.json")["linhas"]
    answer = next(x for x in rows if x["tarefa"] == "roteiro" and x["caso"] == "genesis12")["tentativas"][-1]["saida"]
    return module, case, answer


def as_episode(answer):
    ids, lines, last = {"F5": "F6", "F6": "F7", "F7": "F8", "F8": "F9"}, [], "F1"
    for x in answer["frases"]:
        last = last if x["fato"] == "ligacao" else ids.get(x["fato"], x["fato"])
        lines.append({"fato": last, "texto": x["texto"]})
    return {"frases": lines}


def test_link_sentences_no_longer_carry_invented_events():
    module, case, answer = session_01()
    invented = copy.deepcopy(answer)
    invented["frases"][-1]["texto"] = "Uma tempestade cai e os ladrões atacam a caravana."
    assert module.conferir_roteiro(answer, case, v2=True) == module.conferir_roteiro(invented, case, v2=True) == []
    assert any("jornada, fé, continua" in e for e in facts.check(as_episode(answer), ABRAAO))
    assert any("tempestade" in e and "ladrões" in e for e in facts.check(as_episode(invented), ABRAAO))


def test_a_fact_told_twice_or_out_of_order_is_refused():
    module, case, answer = session_01()
    back = copy.deepcopy(answer)
    back["frases"].insert(5, {"fato": "F1", "texto": "Tera sai de Ur dos caldeus."})
    assert module.conferir_roteiro(back, case, v2=True) == []
    data = literal(ABRAAO)
    data["frases"].insert(5, {"fato": "F1", "texto": "Terá sai de Ur dos caldeus."})
    assert "cada fato aparece uma vez" in facts.check(data, ABRAAO)[0]


@pytest.mark.parametrize("old, text, new, gap", [("F6", "Ele chega a Canaã.", "F7", "siquém"),
                                                 ("F1", "Terá sai de Ur dos caldeus rumo a Canaã.", "F1", "sarai")])
def test_a_half_told_fact_is_refused(old, text, new, gap):
    module, case, answer = session_01()
    half = {"frases": [{**x, "texto": text.replace("Terá", "Tera")} if x["fato"] == old else x for x in answer["frases"]]}
    assert module.conferir_roteiro(half, case, v2=True) == []
    assert any(e.startswith(f"{new} incompleto") and gap in e for e in facts.check(swap(literal(ABRAAO), new, text), ABRAAO))


# ---- regras do brief aprovado

@pytest.mark.parametrize("fact, text, reason", [
    ("F6", "Aos setenta e cinco anos, Abrão parte de Harã sem saber o destino, com Sarai e Ló.", "sem saber"),
    ("F4", "Depois que o pai morre, Deus manda Abrão deixar a terra, os parentes e a casa do pai que mostrará.", "morte de Terá"),
    ("F4", "Em Harã, Deus manda Abrão deixar a terra, os parentes e a casa do pai para a terra que mostrará.", "onde Deus deu a ordem"),
    ("F4", "Pela primeira vez, Deus manda Abrão deixar a terra, os parentes e a casa do pai que mostrará.", "primeira vez"),
    ("F3", "Terá morre em Harã aos duzentos e cinco anos.", "idade de Terá"),
    ("F9", "Abraão constrói ali um altar ao Senhor.", "Abrão e Sarai"),
    ("F2", "Eles chegam a Harã e moram ali. Por que pararam?", "sem pergunta"),
    ("F2", "Eles chegam a Harã com medo e moram ali.", "medo"),
])
def test_what_the_brief_forbids_is_refused(fact, text, reason):
    assert any(reason in e for e in facts.check(swap(literal(ABRAAO), fact, text), ABRAAO))


def test_a_short_known_word_does_not_vouch_for_a_long_one():
    assert any("combustível" in e for e in facts.check(swap(literal(GARRAFA), "G5", "Sem combustível, ele devolve a garrafa ao mar."), GARRAFA))


def test_limit_opening_and_form():
    long = literal(ABRAAO)
    long["frases"].append({"fato": "F9", "texto": "Abrão constrói ali um altar ao Senhor."})
    assert any("o máximo é 105" in e for e in facts.check(long, ABRAAO))
    greeting = literal(ABRAAO)
    greeting["frases"].insert(0, {"fato": "F1", "texto": "Eles vão ali."})
    assert any("primeira frase" in e for e in facts.check(greeting, ABRAAO))
    for bad in (None, [], {"frases": []}, {"frases": [{"fato": "F1"}]}, {"frases": [{"fato": "F1", "texto": "..."}]}):
        assert "formato inválido" in facts.check(bad, ABRAAO)[0]


@pytest.mark.parametrize("change", [{"schema": "x"}, {"max_palavras": True}, {"titulo": ""}, {"fatos": []}, {"abertura": [[]]},
                                    {"fatos": [{"id": "F1", "texto": "Um altar.", "chaves": [["navio"]]}] * 3}])
def test_a_broken_list_is_an_error(tmp_path, change):
    path = tmp_path / "f.json"
    path.write_text(json.dumps({**ABRAAO, **change}), encoding="utf-8")
    with pytest.raises(ValueError):
        facts.load(path)


# ---- Bíblia, sem rede

def test_every_fact_matches_two_translations_in_order():
    assert {r["resultado"] for r in facts.check_verses(ABRAAO, VERSES)} == {"CONFERE"}
    assert facts.check_order(ABRAAO) and facts.check_names(literal(ABRAAO), ABRAAO, VERSES) == []


def test_sources_need_robots_read_first_and_an_open_route():
    assert facts.check_sources(VERSES) == []
    closed, unread = copy.deepcopy(VERSES), copy.deepcopy(VERSES)
    closed["traducoes"]["BPM"]["fonte"].append("https://api.midvash.com/v1/versions")
    unread.pop("robots")
    assert len(facts.check_sources(closed)) == 1 and "rota fechada" in facts.check_sources(closed)[0]
    assert facts.check_sources(unread) and all("não registrado" in e for e in facts.check_sources(unread))


def test_missing_verse_is_never_taken_as_right():
    def result(change):
        source = copy.deepcopy(VERSES)
        change(source["traducoes"])
        return facts.check_verses(ABRAAO, source)[8]["resultado"]
    ref = "Gênesis 12:7"
    assert result(lambda t: t["BPM"]["versiculos"].pop(ref)) == "NAO_VERIFICADO"
    assert result(lambda t: t.pop("BPM")) == "NAO_VERIFICADO"
    assert result(lambda t: t["BPM"]["versiculos"].update({ref: "Nada."})) == "DIVERGENCIA"
    assert result(lambda t: [e["versiculos"].update({ref: "Nada."}) for e in t.values()]) == "NAO_CONFERE"


def test_a_name_or_number_from_another_verse_is_flagged():
    data = swap(literal(ABRAAO), "F3", "Terá morre em Harã com cinco filhos.")
    assert {e.split(" não")[0] for e in facts.check_names(data, ABRAAO, VERSES)} == set()  # "cinco" está em 11:32
    data = swap(literal(ABRAAO), "F3", "Terá e Sarai morrem em Harã.")
    assert all("F3: Sarai" in e for e in facts.check_names(data, ABRAAO, VERSES)) and facts.check_names(data, ABRAAO, VERSES)


# ---- a garrafa, dentro do motor

# Reconstrução das falhas registradas em docs/checkpoints/MVP2-CLOSURE-2026-12-24.md (execução 51517242756):
# sem a pergunta do bilhete, sem a devolução da garrafa, com tempestade e falta de combustível. Não é o texto original.
BOTTLE = {
    "titulo": "A garrafa que voltou", "texto_thumbnail": "O SINAL", "tom": "intimo",
    "gancho": "Um pescador solitário puxa a rede e encontra uma garrafa de vidro. Dentro dela há um bilhete dobrado e úmido.",
    "secoes": [
        {"titulo": "a", "texto": "Ele desenha o próprio cais no verso do papel. Uma tempestade fecha o horizonte e o vento empurra o "
                                 "barco para longe. As ondas cobrem o convés e apagam as marcas da rede."},
        {"titulo": "b", "texto": "O combustível acaba antes da praia. Ele rema até sentir a madeira do cais. Pendura a única lanterna "
                                 "do barco na última estaca e fica no escuro, olhando a água."}],
    "conclusao": "Um motor ecoa na névoa. Uma mulher desembarca no cais iluminado com a garrafa na mão.",
    "descricao_youtube": "História de ficção criada com IA."}
FAULTY = {"frases": [{"fato": "G1", "texto": BOTTLE["gancho"]}, {"fato": "G3", "texto": BOTTLE["secoes"][0]["texto"]},
                     {"fato": "G4", "texto": BOTTLE["secoes"][1]["texto"]}, {"fato": "G6", "texto": BOTTLE["conclusao"]}]}


def bottle_config(tmp_path):
    return load_config(path=tmp_path / "none.toml", overrides={
        "geral": {"workspace": str(tmp_path / "ws")}, "video": {"duracao_alvo_min": .8},
        "roteiro": {"tipo_conteudo": "ficcao", "secoes_min": 2, "secoes_max": 4, "tolerancia_palavras": .2}})


def run(tmp_path, make_pipeline, answers, spec=GARRAFA, config=None):
    answers = iter(answers)
    spy = SpyProvider(lambda prompt: json.dumps(next(answers), ensure_ascii=False))
    pipe = make_pipeline(providers=[spy], config=config or bottle_config(tmp_path))
    pipe.state.add_episode("EP001", spec["titulo"], "tema", "", "")
    folder = pipe.ep_dir("EP001")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / facts.FILE).write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    return pipe.run("EP001", until="ROTEIRO")["stages"][-1], spy.prompts, folder


def test_the_old_checks_accept_the_faulty_bottle(tmp_path):
    assert script_mod.failed(script_mod.validate_script(BOTTLE, bottle_config(tmp_path))) == []


def test_the_faulty_bottle_is_refused_with_its_reasons(tmp_path, make_pipeline):
    stage, prompts, folder = run(tmp_path, make_pipeline, [FAULTY, FAULTY])
    assert stage["status"] == "BLOCKED" and len(prompts) == 2 and not (folder / "roteiro.json").exists()
    errors = " ".join(read(folder / "roteiro.rejeitado.json")[-1]["erros"])
    for reason in ("G2 incompleto", "G5 incompleto", "tempestade", "combustível"):
        assert reason in errors and reason in prompts[1]


def test_the_secret_is_not_told_in_the_middle():
    early = swap(literal(GARRAFA), "G3", "Ele desenha o próprio cais no verso do bilhete para uma mulher.")
    assert any("G6 revelado cedo demais, em G3" in e for e in facts.check(early, GARRAFA))


def test_the_faithful_bottle_passes_without_the_invention_step(tmp_path, make_pipeline):
    stage, prompts, folder = run(tmp_path, make_pipeline, [FAULTY, literal(GARRAFA)])
    assert stage["status"] == "PASS" and all(p.startswith("ETAPA: roteiro_fatos") for p in prompts)
    saved = read(folder / "roteiro.json")
    assert facts.check(saved, GARRAFA) == [] and not (folder / "roteiro.rejeitado.json").exists()
    left = script_mod.failed(script_mod.validate_script(saved, bottle_config(tmp_path)))
    assert {c["check"] for c in left} <= {"duracao_estimada"}  # o texto sintético é curto; o formato serve ao motor


def test_a_bible_episode_uses_the_same_path(tmp_path, make_pipeline, cfg):
    stage, _, folder = run(tmp_path, make_pipeline, [literal(ABRAAO)], ABRAAO, cfg)
    saved = read(folder / "roteiro.json")
    assert stage["status"] == "PASS" and saved["titulo"] == "A viagem de Abraão começou com o pai dele"
    assert saved["aviso_tela"] and " ".join(x["texto"] for x in saved["frases"]) == " ".join(script_mod.full_text(saved).split())


def test_a_broken_list_stops_before_the_model(tmp_path, make_pipeline):
    stage, prompts, _ = run(tmp_path, make_pipeline, [], {**GARRAFA, "fatos": []})
    assert stage["status"] == "BLOCKED" and not prompts


# ---- respostas reais do Gemma 4 12B, execução 51794685726

def test_the_generated_answer_differs_from_the_approved_rules_only_in_the_name():
    """O modelo escreveu "Tera", como estava no brief; o Founder escolheu "Terá" depois."""
    text = (S05 / "gemma4-12b" / "abraao" / "roteiro.json").read_text(encoding="utf-8")
    assert any("Terá, com acento" in e for e in facts.check(json.loads(text), ABRAAO))
    assert facts.check(json.loads(text.replace("Tera ", "Terá ")), ABRAAO) == []


def test_the_final_script_keeps_every_fact_inside_the_requested_length():
    final = read(S05 / "roteiro-final.json")
    assert facts.check(final, ABRAAO) == [] and facts.check_names(final, ABRAAO, VERSES) == []
    assert 95 <= len(facts.words(script_mod.full_text(final))) <= 100
    assert "Deus promete fazer dele uma grande nação e abençoar nele todas as famílias da terra." in script_mod.full_text(final)
    assert facts.to_script(final, ABRAAO) == final


def test_the_real_bottle_answers_keep_the_story_but_not_the_word_rule():
    """Sem omissão, invenção de fato ou troca de ordem; a recusa vem só de verbo neutro. Registra o limite conhecido."""
    for attempt in read(S05 / "gemma4-12b" / "garrafa" / "roteiro.rejeitado.json"):
        errors = facts.check(attempt["texto"], GARRAFA)
        assert errors == attempt["erros"] and errors
        assert all(e.startswith("G4 traz palavra") and e.split(": ")[1] in {"coloca", "fica", "serve"} for e in errors)
