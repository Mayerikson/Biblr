"""Testes de integração/E2E: rodam o pipeline real com LLM fake, ffmpeg real e workspace temporário."""
import json
import subprocess
import time

import pytest

from vbp import approval
from vbp.config import load_config
from vbp.budget import Budget

from conftest import SpyProvider


def _streams(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout.split()
    return sorted(out)


def _statuses(summary):
    return {s["stage"]: s["status"] for s in summary["stages"]}


def test_research_required_policy_is_persisted_before_script_generation(make_pipeline, cfg, episode):
    cfg["research"] = {
        "require_evidence": True,
        "editorial_profile_id": "biblr-biblical",
    }
    p = make_pipeline(config=cfg)
    p.state.add_episode(*episode)

    with pytest.raises(Exception, match="tipo_conteudo=documental"):
        p.stage_script(p.state.episode("EP001"), {})

    marker = p.state.kv_get("research_required:EP001")
    assert marker == {
        "required": True,
        "editorial_profile_id": "biblr-biblical",
        "policy": "grounded-script-v1",
    }


def test_e2e_gate_aprovacao_render_e_idempotencia(make_pipeline, episode):  # E2E-01
    p1 = make_pipeline()
    p1.state.add_episode(*episode)
    s1 = p1.run("EP001")
    assert _statuses(s1) == {"ROTEIRO": "PASS", "STORYBOARD": "PASS", "APROVACAO": "BLOCKED"}
    assert (p1.ep_dir("EP001") / "REVISAO.txt").exists()
    assert (p1.ep_dir("EP001") / "roteiro.json.explain.json").exists()

    approval.approve(p1.state, "EP001", p1.ep_dir("EP001"), "Revisor Teste")
    spy = SpyProvider()
    p2 = make_pipeline(providers=[spy])
    s2 = p2.run("EP001")
    st = _statuses(s2)
    assert st["ROTEIRO"] == "SKIPPED" and st["STORYBOARD"] == "SKIPPED"  # idempotência: nada refeito
    assert st["RENDER"] == "PASS" and st["PUBLICACAO"] == "PASS" and s2["status"] == "PASS"
    assert spy.prompts == [] and s2["metrics"]["llm_calls"] == 0  # nenhum custo na segunda execução
    d = p2.ep_dir("EP001")
    assert _streams(d / "video.mp4") == ["audio", "subtitle", "video"]
    assert (d / "thumbnail.png").exists() and (d / "legendas.srt").read_text().startswith("1\n")
    plan = json.loads((d / "publish_plan.json").read_text())
    assert plan["modo"] == "DRY_RUN" and plan["metadata"]["status"]["privacyStatus"] == "private"
    assert (p2.obs.dir / "run_summary.json").exists()
    render_event = [event for event in p2.state.timeline("EP001") if event["event"] == "render_completed"]
    assert render_event and render_event[-1]["status"] == "PASS"
    explain = json.loads((d / "video.mp4.explain.json").read_text(encoding="utf-8"))
    assert explain["renderer"]["id"] == "ffmpeg" and explain["probe"]["valid"] is True


def test_alterar_conteudo_invalida_aprovacao(make_pipeline, episode):  # TI-01
    p = make_pipeline()
    p.state.add_episode(*episode)
    p.run("EP001")
    d = p.ep_dir("EP001")
    approval.approve(p.state, "EP001", d, "Revisor")
    roteiro = json.loads((d / "roteiro.json").read_text())
    roteiro["conclusao"] += " Frase adicionada depois da aprovação."
    (d / "roteiro.json").write_text(
    json.dumps(roteiro, ensure_ascii=False),
    encoding="utf-8"
)
    ok, why = approval.is_approved(p.state, "EP001", d)
    assert not ok and "hash" in why
    p2 = make_pipeline()
    s = p2.run("EP001")
    assert _statuses(s).get("APROVACAO") == "BLOCKED" and "PUBLICACAO" not in _statuses(s)


def test_aprovacao_vigente_congela_roteiro_e_storyboard(make_pipeline, episode):
    p = make_pipeline()
    p.state.add_episode(*episode)
    p.run("EP001")
    approval.approve(p.state, "EP001", p.ep_dir("EP001"), "Revisor")

    spy = SpyProvider()
    p2 = make_pipeline(providers=[spy])
    p2.stage_script = lambda *_: pytest.fail("roteiro aprovado não pode ser regenerado")
    p2.stage_storyboard = lambda *_: pytest.fail("storyboard aprovado não pode ser regenerado")
    summary = p2.run("EP001", until="STORYBOARD")

    assert _statuses(summary) == {"ROTEIRO": "SKIPPED", "STORYBOARD": "SKIPPED"}
    assert spy.prompts == [] and summary["metrics"]["llm_calls"] == 0


def test_hash_divergente_bloqueia_antes_de_chamar_llm(make_pipeline, episode):
    p = make_pipeline()
    p.state.add_episode(*episode)
    p.run("EP001")
    d = p.ep_dir("EP001")
    approval.approve(p.state, "EP001", d, "Revisor")

    board = json.loads((d / "storyboard.json").read_text(encoding="utf-8"))
    board["cenas"][0]["prompt_imagem"] += " alteração após aprovação"
    (d / "storyboard.json").write_text(json.dumps(board, ensure_ascii=False), encoding="utf-8")

    spy = SpyProvider()
    p2 = make_pipeline(providers=[spy])
    summary = p2.run("EP001")

    assert _statuses(summary) == {"APROVACAO": "BLOCKED"}
    assert spy.prompts == [] and summary["metrics"]["llm_calls"] == 0


def test_ajuste_humano_volta_como_feedback(make_pipeline, episode):  # TI-02
    p = make_pipeline()
    p.state.add_episode(*episode)
    p.run("EP001")
    approval.request_changes(p.state, "EP001", p.ep_dir("EP001"), "Revisor", "Explique melhor o contexto do vale de Elá")
    spy = SpyProvider()
    p2 = make_pipeline(providers=[spy])
    s = p2.run("EP001", until="ROTEIRO")
    assert _statuses(s)["ROTEIRO"] == "PASS"
    assert "Explique melhor o contexto do vale de Elá" in spy.prompts[0]


def test_validacao_falha_bloqueia_com_diagnostico(make_pipeline, episode):  # TI-03
    ruim = SpyProvider(lambda p: json.dumps({"titulo": "x", "secoes": []}))
    p = make_pipeline(providers=[ruim])
    p.state.add_episode(*episode)
    s = p.run("EP001")
    assert _statuses(s)["ROTEIRO"] == "BLOCKED"
    assert len(ruim.prompts) == 2  # limitado a max_tentativas_por_etapa
    assert "CORRIJA OS PROBLEMAS" in ruim.prompts[1]  # 2ª tentativa recebe o feedback da 1ª
    d = p.ep_dir("EP001")
    assert (d / "roteiro.rejeitado.json").exists() and (d / "diagnostico_roteiro.json").exists()


def test_orcamento_estourado_bloqueia(tmp_path, make_pipeline, episode):  # TI-04
    cfg = load_config(path=tmp_path / "x.toml", overrides={"geral": {"workspace": str(tmp_path / "ws2")},
                                                         "orcamento": {"max_chamadas_llm": 0}})
    p = make_pipeline(config=cfg)
    p.state.add_episode(*episode)
    s = p.run("EP001")
    stage = s["stages"][0]
    assert stage["status"] == "BLOCKED" and "orçamento" in stage["reason"]
    assert (p.ep_dir("EP001") / "diagnostico_roteiro.json").exists()


def test_provedor_externo_bloqueia_com_instrucao(tmp_path, make_pipeline, episode, cfg):  # TI-05
    cfg["imagens"]["provedor"] = "externo"
    p = make_pipeline(config=cfg)
    p.state.add_episode(*episode)
    p.run("EP001")
    approval.approve(p.state, "EP001", p.ep_dir("EP001"), "Revisor")
    s = make_pipeline(config=cfg).run("EP001")
    img = next(x for x in s["stages"] if x["stage"] == "IMAGENS")
    assert img["status"] == "BLOCKED" and "prompts.json" in img["reason"]
    assert (p.ep_dir("EP001") / "imagens" / "prompts.json").exists()


@pytest.mark.parametrize("live", [True])
def test_publicacao_live_nunca_sem_aprovacao(make_pipeline, episode, live):  # SEC-01
    p = make_pipeline(live=live)
    p.state.add_episode(*episode)
    s = p.run("EP001")
    assert "PUBLICACAO" not in _statuses(s)
    with pytest.raises(Exception):
        p.stage_publish(p.state.episode("EP001"), {}, None)


def test_wall_clock_budget_blocks_non_llm_stage_after_execution(make_pipeline, episode):
    p = make_pipeline()
    p.state.add_episode(*episode)
    p.budget = Budget(max_seconds=1)

    def local_stage_without_llm(ep, info):
        # Simulate a local operation that consumed the run budget without
        # calling the model (e.g. image processing or rendering).
        p.budget._t0 = time.monotonic() - 2

    p.stage_script = local_stage_without_llm
    summary = p.run("EP001", until="ROTEIRO")
    assert _statuses(summary)["ROTEIRO"] == "BLOCKED"
    assert summary["metrics"]["llm_calls"] == 0
    assert "tempo de execução" in summary["stages"][0]["reason"]
    assert (p.ep_dir("EP001") / "diagnostico_roteiro.json").exists()



def test_live_publish_requires_compliance_after_editorial_approval(make_pipeline, episode):
    from vbp import compliance
    p = make_pipeline(live=True)
    p.state.add_episode(*episode)
    p.run("EP001")
    d = p.ep_dir("EP001")
    approval.approve(p.state, "EP001", d, "Revisor")
    with pytest.raises(Exception):
        p.stage_publish(p.state.episode("EP001"), {}, None)
    assert not (d / "publish_plan.json").exists()


def test_demo_script_matches_one_minute_target():
    from vbp import demo
    from vbp.script import validate_script

    prompt = (
        '=== DADOS DO EPISÓDIO ===\n'
        '{"titulo":"Davi e Golias: a coragem que vem da confiança",'
        '"referencias":"1 Samuel 17:4-11; 1 Samuel 17:32-37; 1 Samuel 17:45-47"}\n'
        '===\naprox. 140 palavras\nUse entre 6 e 8 seções'
    )
    script = json.loads(demo.responder(prompt))
    cfg = load_config(overrides={
        "video": {"duracao_alvo_min": 1, "palavras_por_minuto": 140},
        "roteiro": {"secoes_min": 6, "secoes_max": 8, "tolerancia_palavras": 0.35},
    })
    failures = [item for item in validate_script(script, cfg, ["1 Samuel 17:4-11", "1 Samuel 17:32-37", "1 Samuel 17:45-47"]) if item["status"] == "FAIL"]
    assert failures == []


def test_pipeline_reinicia_retries_em_execucoes_consecutivas(make_pipeline, episode):
    p = make_pipeline()
    p.state.add_episode(*episode)

    client = p.llm
    key = (p.obs.run_id, "EP001", "ROTEIRO")

    p.stage_script = lambda ep, info: None

    for _ in range(2):
        client._stage_retries[key] = 1
        p.run("EP001", until="ROTEIRO")
        assert key not in client._stage_retries


def test_rebuild_storyboard_only_preserves_script_and_gate(make_pipeline, episode):
    p = make_pipeline()
    p.state.add_episode(*episode)
    p.run("EP001", until="ROTEIRO")
    directory = p.ep_dir("EP001")
    original = (directory / "roteiro.json").read_bytes()

    p = make_pipeline()
    result = p.run("EP001", rebuild_storyboard=True)
    assert result["status"] == "PASS"
    assert _statuses(result) == {"STORYBOARD": "PASS"}
    assert (directory / "roteiro.json").read_bytes() == original
    assert p.state.episode("EP001")["status"] == "AGUARDANDO_APROVACAO"
    for output in ("imagens", "audio", "video.mp4", "publish_plan.json"):
        assert not (directory / output).exists()

    p = make_pipeline()
    assert _statuses(p.run("EP001"))["APROVACAO"] == "BLOCKED"
    board = (directory / "storyboard.json").read_bytes()
    approval.approve(p.state, "EP001", directory, "Revisor")
    spy = SpyProvider()
    p = make_pipeline(providers=[spy])
    assert _statuses(p.run("EP001", rebuild_storyboard=True)) == {"STORYBOARD": "BLOCKED"}
    assert (directory / "storyboard.json").read_bytes() == board
    assert (directory / "roteiro.json").read_bytes() == original
    assert approval.is_approved(p.state, "EP001", directory)[0]
    assert spy.prompts == []


@pytest.mark.parametrize("options", [[], ["-e", "EP001", "--tts-live"],
                                      ["-e", "EP001", "--until", "RENDER"]])
def test_cli_rebuild_requires_single_episode_and_refuses_media_options(monkeypatch, cfg, options):
    from vbp import cli

    monkeypatch.setattr(cli, "load_config", lambda *a, **kw: cfg)
    monkeypatch.setattr(cli, "_pipeline", lambda *a, **kw: pytest.fail("pipeline instanciado"))
    assert cli.main(["run", "--rebuild-storyboard", *options]) == 2


def test_cli_cancellation_stops_batch_and_records_event(make_pipeline, episode, cfg, monkeypatch):
    from vbp import cli

    p = make_pipeline()
    p.state.add_episode(*episode)
    p.state.add_episode("EP002", "Segundo episódio", *episode[2:])

    def interrupt(ep, _):
        assert ep["id"] == "EP001"
        raise KeyboardInterrupt

    p.stage_script = interrupt
    monkeypatch.setattr(cli, "load_config", lambda *a, **kw: cfg)
    monkeypatch.setattr(cli, "_pipeline", lambda *a, **kw: p)
    assert cli.main(["run"]) == 130
    summary = json.loads((p.obs.dir / "run_summary.json").read_text())
    assert summary["status"] == "CANCELLED"
    assert _statuses(summary) == {"ROTEIRO": "CANCELLED"}
    assert p.state.timeline("EP001")[-1]["event"] == "run_interrupted"
    assert p.state.timeline("EP002") == []


def test_pipeline_forwards_governed_image_adapter_and_editorial_profile(
    monkeypatch, cfg, episode,
):
    from vbp.pipeline import Pipeline

    cfg["imagens"]["provedor"] = "cloudflare"
    adapter = object()
    captured = {}

    def fake_make_images(board, ep_dir, config, **kwargs):
        captured.update(kwargs)
        return {"geradas": 1, "reaproveitadas": 0, "cenas_selecionadas": [1]}

    monkeypatch.setattr("vbp.pipeline.media.make_images", fake_make_images)
    pipeline = Pipeline(
        cfg,
        images_live=True,
        governed_image_adapter=adapter,
        editorial_profile_id="biblr-biblical",
    )
    pipeline.state.add_episode(*episode)
    pipeline._board = lambda _episode_id: {"cenas": []}

    pipeline.stage_images(pipeline.state.episode("EP001"), {})

    assert captured["allow_paid"] is True
    assert captured["governed_image_adapter"] is adapter
    assert captured["editorial_profile_id"] == "biblr-biblical"

@pytest.mark.parametrize("tts_live", [False, True])
def test_pipeline_forwards_explicit_tts_consent_and_budget(monkeypatch, cfg, episode, tts_live):
    from vbp.pipeline import Pipeline

    captured = {}

    def fake_make_narration(board, ep_dir, config, **kwargs):
        captured.update(kwargs)
        return {"provedor": "gemini", "geradas": 0, "reaproveitadas": 1}

    monkeypatch.setattr("vbp.pipeline.media.make_narration", fake_make_narration)
    pipeline = Pipeline(cfg, tts_live=tts_live)
    pipeline.state.add_episode(*episode)
    pipeline._board = lambda _episode_id: {"cenas": []}

    pipeline.stage_narration(pipeline.state.episode("EP001"), {})

    assert captured["allow_paid"] is tts_live
    assert captured["observer_run_id"] == pipeline.obs.run_id
    assert captured["budget"] is pipeline.budget


def test_selected_scene_sample_never_marks_full_episode_ready(make_pipeline, cfg, episode):
    from vbp.pipeline import Pipeline

    initial = make_pipeline()
    initial.state.add_episode(*episode)
    initial.run("EP001")
    folder = initial.ep_dir("EP001")
    approved = approval.approve(initial.state, "EP001", folder, "synthetic-test-reviewer")
    board = json.loads((folder / "storyboard.json").read_text(encoding="utf-8"))
    scene = board["cenas"][0]["id"]
    sample = Pipeline(cfg, image_scene_ids=[scene], echo=False)
    result = sample.run("EP001", until="RENDER")
    assert _statuses(result)["RENDER"] == "PASS"
    assert not (folder / "video.mp4").exists()
    assert sample.state.episode("EP001")["status"] != "PRONTO"
    assert approval.content_hash(folder) == approved
    assert len(list((folder / "samples").glob("sample-*/video.mp4"))) == 1
    assert len(list((folder / "audio").glob("cena_*.wav"))) == 1
    assert len(list((folder / "imagens").glob("cena_*.png"))) == 1
    with pytest.raises(ValueError, match="seleção de cenas"):
        sample.run("EP001")


def test_selected_scene_sample_without_approval_does_not_generate(make_pipeline, cfg, episode):
    from vbp.pipeline import Pipeline

    pipe = Pipeline(cfg, image_scene_ids=[1], echo=False)
    pipe.state.add_episode(*episode)
    result = pipe.run("EP001", until="RENDER")
    assert _statuses(result) == {"APROVACAO": "BLOCKED"}
    assert not (pipe.ep_dir("EP001") / "imagens").exists()



def test_live_sample_checks_charon_before_images(make_pipeline, cfg, episode, monkeypatch):
    from vbp import voices, media
    from vbp.pipeline import Pipeline

    initial = make_pipeline()
    initial.state.add_episode(*episode)
    initial.run("EP001")
    folder = initial.ep_dir("EP001")
    approval.approve(initial.state, "EP001", folder, "synthetic-test-reviewer")
    scene = json.loads((folder / "storyboard.json").read_text(encoding="utf-8"))["cenas"][0]["id"]
    cfg["narracao"]["provedor"] = "gemini"
    cfg["narracao"]["voice_profile"] = "m-documentario-charon"

    def blocked(*args):
        raise ValueError("synthetic authority unavailable")

    def unexpected(*args, **kwargs):
        pytest.fail("image generation must not start before Charon authorization")

    monkeypatch.setattr(voices, "prepare_selected_voice", blocked)
    monkeypatch.setattr(media, "make_images", unexpected)
    sample = Pipeline(cfg, image_scene_ids=[scene], images_live=True, tts_live=True, echo=False)
    result = sample.run("EP001", until="RENDER")
    assert result["status"] == "BLOCKED"
    assert _statuses(result) == {"PREFLIGHT_CHARON": "BLOCKED"}
    assert not (folder / "samples").exists()


def test_selected_audio_only_never_calls_images_or_marks_full_episode_ready(make_pipeline, cfg, episode, monkeypatch):
    from vbp import media
    from vbp.pipeline import Pipeline

    initial = make_pipeline()
    initial.state.add_episode(*episode)
    initial.run("EP001")
    folder = initial.ep_dir("EP001")
    approved = approval.approve(initial.state, "EP001", folder, "synthetic-test-reviewer")
    scene = json.loads((folder / "storyboard.json").read_text(encoding="utf-8"))["cenas"][0]["id"]
    seen = []
    def narration(board, ep_dir, cfg, **kwargs):
        seen.extend(sc["id"] for sc in board["cenas"])
        assert kwargs["allow_paid"] is True
        return {"geradas": 1, "reaproveitadas": 0}
    monkeypatch.setattr(media, "make_narration", narration)
    monkeypatch.setattr(media, "make_images", lambda *args, **kwargs: pytest.fail("image stage called"))
    sample = Pipeline(cfg, image_scene_ids=[scene], tts_live=True, echo=False)
    result = sample.run("EP001", until="NARRACAO")
    assert _statuses(result)["NARRACAO"] == "PASS"
    assert "IMAGENS" not in _statuses(result)
    assert seen == [scene]
    assert sample.state.episode("EP001")["status"] == "APROVADO"
    assert approval.content_hash(folder) == approved
    assert not (folder / "video.mp4").exists()
    with pytest.raises(ValueError, match="seleção de cenas"):
        Pipeline(cfg, image_scene_ids=[scene], images_live=True, echo=False).run("EP001", until="NARRACAO")
