"""Formato de retenção: cada regra tem um defeito que a derruba, e o formato desligado não muda nada."""
import copy
import importlib.util
import json

import pytest

from conftest import ROOT
from vbp import retention, script as script_mod, story_facts
from vbp.config import Config

FOLDER = ROOT / "docs" / "mvp7" / "roteiros"
GOOD = json.loads((FOLDER / "exemplo-abraao.roteiro.json").read_text(encoding="utf-8"))
ON = Config({"roteiro": {"formato_retencao": True, "tipo_conteudo": "ficcao", "secoes_min": 2, "secoes_max": 4},
             "video": {"palavras_por_minuto": 140, "duracao_alvo_min": 0.5}})


def bad(script, cfg=ON):
    return {c["check"] for c in retention.check(script, cfg) if c["status"] == "FAIL"}


@pytest.mark.parametrize("path", sorted(FOLDER.glob("*.json")), ids=lambda p: p.name)
def test_every_mvp7_script_follows_the_format(path):
    failures = [c for c in retention.check(json.loads(path.read_text(encoding="utf-8")), ON) if c["status"] == "FAIL"]
    assert failures == []


def change(**fields):
    script = copy.deepcopy(GOOD)
    script.update(fields)
    return script


def first_section(text):
    return change(secoes=[{"titulo": "x", "texto": text}, GOOD["secoes"][1]])


@pytest.mark.parametrize("script, rule", [
    (change(gancho="A viagem de Abraão " + "segue pelo deserto " * 9 + "sem parar."), "retencao_primeira_frase"),
    (change(gancho="O sol nasce sobre as pedras. Um pastor levanta cedo."), "retencao_motivo_do_clique"),
    (change(gancho="Olá! A viagem de Abraão começa com Terá."), "retencao_sem_saudacao"),
    (change(gancho="Neste vídeo, a viagem de Abraão começa com Terá."), "retencao_sem_saudacao"),
    (first_section("Vocês sabem quem saiu de Ur?"), "retencao_uma_pessoa"),
    (first_section("Inscreva-se antes de continuar."), "retencao_convite_so_no_fim"),
    (change(secoes=GOOD["secoes"][:1]), "retencao_etapas"),
    (first_section("O destino é Canaã."), "retencao_sem_repeticao"),
    (change(retencao=None), "retencao_pergunta"),
    (change(retencao={"pergunta": "Quem chegou?", "resposta": ""}), "retencao_pergunta"),
    (change(retencao={**GOOD["retencao"], "resposta": "um trecho que ninguém narrou"}), "retencao_resposta_no_fim"),
    (change(retencao={**GOOD["retencao"], "resposta": "Terá para no meio do caminho"}), "retencao_resposta_no_fim"),
])
def test_each_defect_is_refused(script, rule):
    assert rule in bad(script)


@pytest.mark.parametrize("script", [None, [], {}, change(gancho=3), change(secoes="x"), change(secoes=[None]),
                                    change(titulo="..."), change(secoes=[{"texto": ""}])])
def test_malformed_script_is_refused_not_crashed(script):
    assert bad(script) == {"retencao_formato"}


def test_invitation_in_the_conclusion_is_allowed():
    assert not bad(change(conclusao=GOOD["conclusao"] + " Se inscreva para ver a próxima viagem."))


def test_validator_only_applies_the_format_when_enabled():
    off = Config({**ON, "roteiro": {**ON["roteiro"], "formato_retencao": False}})
    slow = change(gancho="Olá, pessoal!")
    assert not any(c["check"].startswith("retencao") for c in script_mod.validate_script(slow, off))
    assert "retencao_sem_saudacao" in {c["check"] for c in script_mod.failed(script_mod.validate_script(slow, ON))}
    assert retention.prompt_block(off) == "" and "RETENÇÃO" in retention.prompt_block(ON)


def test_prompt_reaches_the_model_only_when_enabled():
    episode = {"id": "E", "titulo": "t", "tema": "t", "referencias": "", "personagens": ""}
    off = Config({**ON, "roteiro": {**ON["roteiro"], "formato_retencao": False}})
    assert "FORMATO DE RETENÇÃO" in script_mod.build_prompt(episode, ON)
    assert "FORMATO DE RETENÇÃO" not in script_mod.build_prompt(episode, off)


def test_spelling_fix_keeps_the_answer_literal():
    fixed = script_mod.replace_words(GOOD, {"aonde": "onde"}, ["aonde"])
    assert fixed["retencao"]["resposta"] in fixed["conclusao"] and not bad(fixed)


def test_fact_list_carries_the_question_and_answer():
    spec = {"fatos": [{"id": i} for i in ("F1", "F2", "F3")], "titulo": "t", "texto_thumbnail": "T", "descricao": "d",
            "retencao": GOOD["retencao"]}
    data = {"frases": [{"fato": i, "texto": "x"} for i in ("F1", "F2", "F3")]}
    assert story_facts.to_script(data, spec)["retencao"] == GOOD["retencao"]


def test_studio_requires_the_format():
    import tomllib
    studio = tomllib.loads((ROOT / "config" / "pipeline.studio.example.toml").read_text(encoding="utf-8"))
    assert retention.enabled(Config(studio))


def test_command_line_exit_code(tmp_path, capsys):
    spec = importlib.util.spec_from_file_location("check_retention", ROOT / "scripts" / "check_retention.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    path = tmp_path / "r.json"
    path.write_text(json.dumps(GOOD), encoding="utf-8")
    assert cli.main([str(path)]) == 0
    path.write_text(json.dumps(change(gancho="Olá, pessoal!")), encoding="utf-8")
    assert cli.main([str(path)]) == 1
    path.write_text("não é json", encoding="utf-8")
    assert cli.main([str(path)]) == 1
    assert "REPROVADO" in capsys.readouterr().out


# ---- no motor: o vídeo não segue com roteiro fora do formato

STORY = change(descricao_youtube="História de ficção criada com IA.", tom="intimo")
SLOW = {**STORY, "gancho": "Olá! " + STORY["gancho"]}


def produce(tmp_path, make_pipeline, answers, facts=None):
    from conftest import SpyProvider
    from vbp.config import load_config
    config = load_config(path=tmp_path / "none.toml", overrides={
        "geral": {"workspace": str(tmp_path / "ws")}, "video": {"duracao_alvo_min": .6},
        "roteiro": {"tipo_conteudo": "ficcao", "secoes_min": 2, "secoes_max": 4, "formato_retencao": True}})
    answers = iter(answers)

    def respond(prompt):
        return json.dumps(next(answers), ensure_ascii=False) if prompt.startswith("ETAPA: roteiro") else "{}"
    spy = SpyProvider(respond)
    pipe = make_pipeline(providers=[spy], config=config)
    pipe.state.add_episode("EP001", "A viagem", "tema", "", "")
    folder = pipe.ep_dir("EP001")
    folder.mkdir(parents=True, exist_ok=True)
    if facts:
        (folder / story_facts.FILE).write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")
    stage = pipe.run("EP001", until="ROTEIRO")["stages"][-1]
    return stage, [p for p in spy.prompts if p.startswith("ETAPA: roteiro")], folder


def test_engine_asks_again_and_accepts_the_corrected_script(tmp_path, make_pipeline):
    stage, prompts, folder = produce(tmp_path, make_pipeline, [SLOW, STORY])
    assert stage["status"] == "PASS" and len(prompts) == 2 and "retencao_sem_saudacao" in prompts[1]
    assert not bad(json.loads((folder / "roteiro.json").read_text(encoding="utf-8")))


def test_engine_stops_when_the_format_never_comes(tmp_path, make_pipeline):
    stage, _, folder = produce(tmp_path, make_pipeline, [SLOW] * 9)
    assert stage["status"] == "BLOCKED" and not (folder / "roteiro.json").exists()


def test_fact_list_without_question_stops_before_the_model(tmp_path, make_pipeline):
    facts = json.loads((ROOT / "docs/mvp3/evidence/s05-roteiro/garrafa.json").read_text(encoding="utf-8"))
    stage, prompts, _ = produce(tmp_path, make_pipeline, [], facts)
    assert stage["status"] == "BLOCKED" and not prompts


def test_fact_list_with_a_late_answer_missing_is_refused(tmp_path, make_pipeline):
    facts = json.loads((ROOT / "docs/mvp3/evidence/s05-roteiro/garrafa.json").read_text(encoding="utf-8"))
    facts["retencao"] = {"pergunta": "Quem escreveu o bilhete?", "resposta": "um trecho que ninguém narrou"}
    told = {"frases": [{"fato": f["id"], "texto": s.strip() + "."} for f in facts["fatos"]
                       for s in f["texto"].split(".") if s.strip()]}
    stage, prompts, folder = produce(tmp_path, make_pipeline, [told] * 9, facts)
    assert stage["status"] == "BLOCKED" and "retencao_resposta_no_fim" in prompts[1]
    assert not (folder / "roteiro.json").exists()
