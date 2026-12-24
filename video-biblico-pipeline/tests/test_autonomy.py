"""The standing policy narrows the engine; it never becomes the owner's voice."""

import json
import subprocess
import wave
from datetime import datetime, timedelta, timezone

import pytest

from conftest import SpyProvider
from vbp import approval, autonomy, script as script_mod, sound_bed
from vbp.autopilot import one_pass
from vbp.config import load_config
from vbp.demo import responder

NOW = datetime.now(timezone.utc)
STORY = {
    "titulo": "O jarro", "texto_thumbnail": "NÃO QUEBRE",
    "gancho": "O homem segura o jarro com as duas mãos. O vento apaga suas pegadas na areia.",
    "momento_pov": "",
    "secoes": [
        {"titulo": "a", "texto": "Uma rachadura fina corta o barro. Ele cobre a fenda com o próprio lenço."},
        {"titulo": "b", "texto": "Na duna mais alta, seus joelhos cedem. O jarro rola até a beira da pedra."},
    ],
    "conclusao": "Ele alcança a alça no último instante. Diante da porta, uma criança estende a cuia.",
    "descricao_youtube": "História de ficção criada com IA.",
}


SHEET = {"protagonista": "a lean man around forty with a grey linen robe", "objeto": "a small terracotta jar with a chipped rim",
         "lugar": "timeless rocky desert under warm low sun"}


def frames(prompt):
    ids = [int(line.split(" |")[0]) for line in prompt.splitlines() if line[:1].isdigit() and " | " in line]
    return {"ficha": SHEET, "cenas": [
        {"id": i, "descricao": f"O homem segura o jarro no passo {i}",
         "imagem": f"the protagonist lifts the object toward pale light number {i}",
         "protagonista": True, "objeto": i % 2 == 0} for i in ids]}


def fake(prompt):
    if prompt.startswith("ETAPA: ficcao_ideia"):
        return json.dumps({"objeto": "jarro rachado"}, ensure_ascii=False)
    if prompt.startswith("ETAPA: ficcao_revisao"):
        return json.dumps({**STORY, "titulo": "O jarro inteiro"}, ensure_ascii=False)
    if prompt.startswith("ETAPA: storyboard_ficcao"):
        return json.dumps(frames(prompt), ensure_ascii=False)
    return json.dumps(STORY, ensure_ascii=False) if prompt.startswith("ETAPA: roteiro\n") else responder(prompt)


def write_policy(path, technical=True, start=NOW - timedelta(days=1), days=30, extra="", publication="false",
                 revoked="false", images='["placeholder"]', episodes='["*"]', limits=""):
    path.write_text(f'''schema = "{autonomy.SCHEMA}"
id = "teste"
responsavel = "owner"
emitida_em = "{start.isoformat()}"
expira_em = "{(start + timedelta(days=days)).isoformat()}"
revogada = {revoked}
{extra}
[escopo]
episodios = {episodes}
[provedores]
llm = ["fake"]
imagens = {images}
narracao = ["silencio"]
[aprovacao]
tecnica = {str(technical).lower()}
publicacao = {publication}
[limites]
{limits}
''', encoding="utf-8")


@pytest.fixture
def world(tmp_path, make_pipeline):
    policy = tmp_path / "autonomia.toml"
    write_policy(policy)
    cfg = load_config(path=tmp_path / "none.toml", overrides={
        "geral": {"workspace": str(tmp_path / "ws")},
        "video": {"largura": 320, "altura": 180, "fps": 10, "duracao_alvo_min": 0.5, "palavras_por_cena": 14,
                  "continuous_shot_clock": True},
        "roteiro": {"tipo_conteudo": "ficcao", "secoes_min": 2, "secoes_max": 4, "tolerancia_palavras": 0.6},
        "llm": {"cadeia": ["fake"]}, "autonomia": {"enabled": True, "arquivo": str(policy)},
        "imagens": {"provedor": "placeholder"}, "narracao": {"provedor": "silencio"},
    })

    def make():
        return make_pipeline(providers=[SpyProvider(fake)], config=cfg)
    pipe = make()
    pipe.state.add_episode("EP001", "O jarro", "um homem leva um jarro", "", "")
    return {"cfg": cfg, "make": make, "state": pipe.state, "policy": policy,
            "dir": cfg.workspace / "episodios" / "EP001", "go": lambda: one_pass(cfg, pipe.state, make)[-1]}


def test_original_story_reaches_the_video_without_a_human_decision(world):
    assert world["go"]()["situacao"] == "PRONTO"
    assert (world["dir"] / "video.mp4").is_file()
    review = world["state"].kv_get("technical_review:EP001")
    assert review["approved"] and review["human"] is False and review["publication_eligible"] is False
    assert world["state"].latest_approval("EP001") is None
    assert approval.is_approved(world["state"], "EP001", world["dir"])[0] is False


def test_story_is_solved_first_and_a_bad_edit_is_discarded(world, make_pipeline):
    def title(respond):
        spy = SpyProvider(respond)
        make_pipeline(providers=[spy], config=world["cfg"]).run("EP001", until="ROTEIRO")
        return json.loads((world["dir"] / "roteiro.json").read_text(encoding="utf-8"))["titulo"], spy.prompts
    chosen, prompts = title(lambda p: json.dumps({"titulo": "vazio"}) if p.startswith("ETAPA: ficcao_revisao") else fake(p))
    assert chosen == "O jarro" and "jarro rachado" in prompts[1]
    (world["dir"] / "roteiro.json").unlink()
    assert title(fake)[0] == "O jarro inteiro"


def test_technical_approval_never_publishes(world):
    world["go"]()
    summary = world["make"]().run("EP001", until="PUBLICACAO")
    last = summary["stages"][-1]
    assert (last["stage"], last["status"]) == ("PUBLICACAO", "BLOCKED")
    assert "aprovação" in last["reason"]


def test_without_technical_permission_the_owner_is_asked(world):
    write_policy(world["policy"], technical=False)
    assert world["go"]()["situacao"] == "AGUARDANDO_SEU_OK"
    assert not (world["dir"] / "video.mp4").exists()


def test_a_request_for_changes_beats_the_technical_approval(world):
    world["go"]()
    world["state"].record_approval(
        "EP001", "AJUSTE_SOLICITADO", "owner", approval.content_hash(world["dir"]), "mude o final")
    pipe = world["make"]()
    assert pipe._technical_gate("EP001", world["dir"], {}) is False


def test_edited_content_or_policy_drops_the_technical_approval(world):
    world["go"]()
    status = lambda: autonomy.technical_status(world["state"], "EP001", world["dir"], world["cfg"])  # noqa: E731
    assert status()
    write_policy(world["policy"], extra="# renovada")
    assert status() is None


@pytest.mark.parametrize("change, message", [
    ({"start": NOW - timedelta(days=60)}, "validade"),
    ({"start": NOW + timedelta(days=1)}, "validade"),
    ({"days": 400}, "um ano"),
    ({"revoked": "true"}, "revogada"),
    ({"publication": "true"}, "publicação"),
    ({"limits": "custo_brl_dia = -1"}, "limite inválido"),
    ({"limits": "custo_brl_dia = nan"}, "limite inválido"),
    ({"limits": "custo_livre = 1"}, "desconhecido"),
])
def test_invalid_policy_stops_everything(world, change, message):
    write_policy(world["policy"], **change)
    with pytest.raises(autonomy.PolicyError, match=message):
        autonomy.load(world["cfg"])
    last = world["make"]().run("EP001", until="RENDER")["stages"][-1]
    assert (last["stage"], last["status"]) == ("ROTEIRO", "BLOCKED")


@pytest.mark.parametrize("change, message", [
    ({"images": '["cloudflare"]'}, "provedor não autorizado"),
    ({"episodes": '["EP999"]'}, "escopo"),
    ({"limits": "imagens_dia = 0"}, "imagens no dia"),
    ({"limits": "chamadas_llm_dia = 0"}, "chamadas de LLM"),
])
def test_work_outside_the_policy_is_refused(world, change, message):
    write_policy(world["policy"], **change)
    last = world["make"]().run("EP001", until="RENDER")["stages"][-1]
    assert last["status"] == "BLOCKED" and message in last["reason"]


def test_usage_is_counted_per_day_and_month(world):
    world["go"]()
    for key in (NOW.strftime("%Y-%m-%d"), NOW.strftime("%Y-%m")):
        used = autonomy._usage(world["state"], key)
        assert used["llm_calls"] >= 1 and used["images"] >= 4 and used["cost_brl"] == 0


def test_biblical_and_documentary_content_still_need_a_person(world):
    world["go"]()
    for kind in ("biblico", "documental"):
        cfg = load_config(path=world["policy"].parent / "none.toml", overrides={"roteiro": {"tipo_conteudo": kind}})
        checks = {c["criterio"]: c["status"] for c in autonomy.technical_checks(world["dir"], cfg)}
        assert checks["sem_revisao_humana_obrigatoria"] == "FAIL"


def test_voice_follows_the_tone_of_the_story(world):
    from vbp import local_tts
    cfg = load_config(path=world["policy"].parent / "none.toml", overrides={"narracao": {"kokoro_voz": "auto"}})
    assert local_tts.options(cfg, "terno")["voice"] == "pf_dora"
    assert local_tts.options(cfg)["voice"] == "pm_alex"
    checks = script_mod.failed(script_mod.validate_script({**STORY, "tom": "gritado"}, world["cfg"]))
    assert [c["check"] for c in checks] == ["tom_narrativo"]


def test_form_is_tidied_without_touching_the_story():
    from vbp.storyboard import SHOT_PREFIX
    assert script_mod.tidy_fiction({**STORY, "texto_thumbnail": "O preço do cuidado"}) == {
        **STORY, "texto_thumbnail": "PREÇO DO CUIDADO"}
    assert script_mod.tidy_fiction({**STORY, "tom": " Íntimo"})["tom"] == "intimo"
    for given, kept in (("Medium shot, the protagonist kneels", "the protagonist kneels"),
                        ("Close-up on the object in dust", "the object in dust"),
                        ("High angle shot looking down of the dune", "the dune"),
                        ("Low angle of the protagonist", "the protagonist"),
                        ("The protagonist walks", "The protagonist walks")):
        assert SHOT_PREFIX.sub("", given) == kept


def test_only_words_the_dictionary_rejects_are_swapped():
    script = {**STORY, "gancho": "Ele abre a cantilada devagar. A cantiladas fica."}
    fixed = script_mod.replace_words(script, {"cantilada": "cantimplora", "Ele": "Ela", "devagar": "a b"}, ["cantilada"])
    assert fixed["gancho"] == "Ele abre a cantimplora devagar. A cantiladas fica."
    assert script_mod.replace_words(script, "ruim", ["cantilada"])["gancho"] == script["gancho"]


def test_unknown_words_need_a_person(world, monkeypatch):
    monkeypatch.setattr(autonomy, "unknown_words", lambda text: ["cantilada"])
    assert world["go"]()["situacao"] == "AGUARDANDO_SEU_OK"
    monkeypatch.setattr(autonomy, "unknown_words", lambda text: None)
    write_policy(world["policy"], extra="# nova")
    assert world["go"]()["situacao"] == "PRONTO"


@pytest.mark.parametrize("line", ["Ele corta a própria palma.", "O sangue marca a areia.", "Ele sangrava muito."])
def test_injury_never_passes_alone(world, line):
    script = {**STORY, "conclusao": line + " Diante da porta, uma criança estende a cuia."}
    assert "conteudo_para_todos" in {c["check"] for c in script_mod.failed(script_mod.validate_script(script, world["cfg"]))}


def test_injury_in_a_frame_sends_it_back(world):
    from vbp.storyboard import apply_fiction_visuals
    world["go"]()
    board = json.loads((world["dir"] / "storyboard.json").read_text(encoding="utf-8"))
    data = {"ficha": SHEET, "cenas": [
        {"id": s["id"], "descricao": "O homem segura o jarro com cuidado", "protagonista": True, "objeto": True,
         "imagem": f"the protagonist walks past stone number {s['id']} at noon"} for s in board["cenas"]]}
    data["cenas"][1]["imagem"] = "the protagonist ties a bloody knot around the object at dusk"
    assert apply_fiction_visuals(board, data) == [board["cenas"][1]["id"]]


def test_a_frame_without_people_does_not_invent_one():
    from vbp.storyboard import fiction_image_prompt
    glass = {"plano": "medium", "quadro": {"imagem": "glass shards flying across a dark room", "lugar": "old lighthouse"}}
    prompt = fiction_image_prompt(glass, "film still")
    assert "waist" not in prompt and "Nobody in the frame" in prompt
    glass["quadro"]["imagem"] = "an old woman offering a cup"
    prompt = fiction_image_prompt(glass, "film still")
    assert "waist up" in prompt and "Nobody" not in prompt


def test_every_frame_repeats_the_same_visual_sheet(world):
    world["go"]()
    board = json.loads((world["dir"] / "storyboard.json").read_text(encoding="utf-8"))
    for scene in board["cenas"]:
        assert SHEET["protagonista"] in scene["prompt_imagem"] and SHEET["lugar"] in scene["prompt_imagem"]
        assert (SHEET["objeto"] in scene["prompt_imagem"]) == (scene["id"] % 2 == 0)
        assert "historicamente" not in scene["prompt_imagem"]


def test_incomplete_frames_are_asked_again_then_wait_for_a_person(world, make_pipeline):
    asked = []

    def partial(prompt):
        if prompt.startswith("ETAPA: storyboard_ficcao"):
            asked.append(prompt)
            data = frames(prompt)
            data["cenas"].pop()
            return json.dumps(data)
        return fake(prompt)
    summary = make_pipeline(providers=[SpyProvider(partial)], config=world["cfg"]).run("EP001", until="RENDER")
    assert summary["stages"][-1]["stage"] == "APROVACAO" and summary["stages"][-1]["status"] == "BLOCKED"
    assert len(asked) == 2 and "falhou nas cenas" in asked[1]
    failed = [c["criterio"] for c in world["state"].kv_get("technical_review:EP001")["checks"] if c["status"] == "FAIL"]
    assert failed == ["quadros_dirigidos"]


def test_fiction_cannot_claim_sources_and_must_say_it_is_fiction(world):
    def bad(**changes):
        return {c["check"] for c in script_mod.failed(script_mod.validate_script({**STORY, **changes}, world["cfg"]))}
    assert bad() == set()
    assert "ficcao_declarada" in bad(descricao_youtube="Um homem no deserto.")
    cited = [{"titulo": "a", "texto": "Como diz 1 Samuel 17:4, ele andou."}, STORY["secoes"][1]]
    assert "ficcao_sem_fontes" in bad(secoes=cited)
    prompt = script_mod.build_prompt({"id": "E", "titulo": "t", "tema": "x", "referencias": "", "personagens": ""}, world["cfg"])
    assert "referencias" not in prompt and "{" + "PALAVRAS" not in prompt


def test_ambience_follows_the_place_and_stays_under_the_voice(tmp_path):
    desert = {"cenas": [{"texto": "O vento cobre a areia do deserto."}]}
    assert sound_bed.choose(desert) != sound_bed.choose({"cenas": [{"texto": "A onda chega à praia."}]})
    voice = tmp_path / "v.wav"
    # Two seconds of tone, then two of silence: the bed must drop under the tone.
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "aevalsrc='0.25*sin(2*PI*3000*t)*lt(t,3)':s=48000:d=8", "-ac", "1", str(voice)], check=True)
    out = tmp_path / "o.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(voice), "-filter_complex",
                    sound_bed.filter_graph(desert, 8), "-map", "[mix]", "-ar", "48000", "-ac", "1", str(out)], check=True)
    with wave.open(str(out)) as wav:
        assert abs(wav.getnframes() / wav.getframerate() - 8) < 0.02

    def level(start, end):
        text = subprocess.run(["ffmpeg", "-i", str(out), "-af",
                               f"atrim={start}:{end},lowpass=f=500,volumedetect", "-f", "null", "-"],
                              capture_output=True, text=True).stderr
        return float(text.split("mean_volume:")[1].split()[0])
    assert -60 < level(4.5, 5.5) < -20
    assert level(1.5, 2.8) < level(4.5, 5.5) - 2
    with pytest.raises(ValueError):
        sound_bed.filter_graph(desert, 0)
