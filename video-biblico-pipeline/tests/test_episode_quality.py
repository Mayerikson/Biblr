"""Thumbnail fit, accents, automatic report, titles and repeatability."""

import json
import shutil

import pytest
from PIL import Image, ImageDraw

from tests.conftest import SpyProvider
from vbp import approval, episode_report, media, packaging, thumbnail
from vbp.cli import main
from vbp.demo import responder
from vbp.ptbr import missing_accents


@pytest.mark.parametrize("text", [
    "FÉ", "NÃO PODIA QUEBRAR", "RESPONSABILIDADE", "INCONSTITUCIONALISSIMAMENTE AGORA MESMO",
])
@pytest.mark.parametrize("size", [(1920, 1080), (1080, 1920), (768, 448), (2400, 400)])
def test_text_always_fits_the_safe_area(text, size):
    picture, layout = thumbnail.compose(Image.new("RGB", size, (90, 120, 160)), text)
    assert picture.size == (1280, 720)
    left, top, right, bottom = layout["text_box"]
    assert 60 <= left and right <= 1220 and 0 < top and bottom <= 630
    assert layout["contrast_ratio"] >= 3
    bare, _ = thumbnail.compose(Image.new("RGB", size, (90, 120, 160)), "")
    dark, _ = thumbnail.compose(Image.new("RGB", size, (90, 120, 160)), text)
    gold = [(x, y) for x in (0, 1, 1278, 1279) for y in range(0, 720, 5)
            if dark.getpixel((x, y))[0] > 200 and dark.getpixel((x, y))[2] < 60]
    assert not gold and bare.size == dark.size


def picture(seed, size=(640, 360)):
    image = Image.new("RGB", size, (40, 40, 40))
    draw = ImageDraw.Draw(image)
    for i in range(6):
        x = (seed * 97 + i * 131) % size[0]
        draw.rectangle((x, 20 + i * 30, x + 90, 60 + i * 40), fill=(60 + seed * 40, 200 - i * 20, 90))
    return image


def test_candidates_are_distinct_and_recorded(tmp_path):
    folder = tmp_path / "imagens"
    folder.mkdir()
    cenas = []
    for i, seed in enumerate((1, 1, 2, 3, 4), 1):
        picture(seed).save(folder / f"cena_{i:03d}.png")
        cenas.append({"id": i, "plano": "wide"})
    path = media.make_thumbnail({"cenas": cenas, "texto_thumbnail": "Três palavras aqui"}, tmp_path)
    data = json.loads((tmp_path / "thumbnail.png.explain.json").read_text(encoding="utf-8"))
    chosen = [c["cena"] for c in data["candidatas"]]
    assert len(chosen) == 3 and not {1, 2} <= set(chosen)
    assert data["ctr"] == "NOT_ASSESSED"
    assert (tmp_path / "thumbnails/candidata_1.png").read_bytes() == open(path, "rb").read()


def test_missing_accents_finds_only_certain_errors():
    assert missing_accents("Voce nao viu a criacao") == ["voce", "nao", "criacao"]
    assert missing_accents("Você não viu a criação. Só fé, até lá; Macao e cacau") == []


def test_script_without_accents_is_sent_back(cfg):
    from vbp.script import validate_script
    checks = {c["check"]: c["status"] for c in validate_script(
        {"titulo": "Voce nao sabia", "secoes": [], "gancho": "Ninguem entendeu a criacao."}, cfg)}
    assert checks["acentuacao"] == "FAIL"


@pytest.fixture
def finished(cfg, make_pipeline, episode):
    pipe = make_pipeline()
    pipe.state.add_episode(*episode)
    pipe.run("EP001")
    folder = cfg.workspace / "episodios" / "EP001"
    approval.approve(pipe.state, "EP001", folder, "owner")
    make_pipeline().run("EP001", until="RENDER")
    return pipe.state, folder


def statuses(report):
    return {c["criterio"]: c["status"] for c in report["qualidade"]}


def test_every_render_gets_an_honest_report(finished, cfg):
    _, folder = finished
    report = json.loads((folder / "relatorio.json").read_text(encoding="utf-8"))
    got = statuses(report)
    assert got["decodificacao_integral"] == got["sincronizacao_audio_video"] == "PASS"
    assert got["legendas_iguais_ao_roteiro"] == "PASS"
    assert got["avaliacao_artistica"] == got["direitos_comerciais"] == "NOT_ASSESSED"
    # Test media must never look like a finished production.
    assert report["status"] == "FAIL"
    assert {"imagens_reais", "narracao_real"} <= set(report["falhas_criticas"])
    assert report["custos"]["custo_confirmado"] is None
    assert report["desempenho"]["aprovacoes"] == 1
    assert report["desempenho"]["etapas"]["RENDER"]["segundos"] > 0
    assert report["desempenho"]["llm"]["llm_calls"] > 0
    assert report["publicacao_autorizada"] is False
    assert "| Critério |" in (folder / "relatorio.md").read_text(encoding="utf-8")


def test_report_detects_altered_subtitles_and_media(finished, cfg):
    state, folder = finished
    srt = folder / "legendas.srt"
    srt.write_text(srt.read_text(encoding="utf-8") + "\n999\n00:00:01,000 --> 00:00:02,000\nintruso\n", encoding="utf-8")
    image = next((folder / "imagens").glob("cena_*.png"))
    image.write_bytes(image.read_bytes() + b"x")
    report = episode_report.build("EP001", folder, cfg, state)
    assert statuses(report)["legendas_iguais_ao_roteiro"] == "FAIL"
    assert "procedencia" in report["falhas_criticas"]


def test_report_problem_keeps_the_video(cfg, make_pipeline, episode, monkeypatch):
    pipe = make_pipeline()
    pipe.state.add_episode(*episode)
    pipe.run("EP001")
    folder = cfg.workspace / "episodios" / "EP001"
    approval.approve(pipe.state, "EP001", folder, "owner")
    monkeypatch.setattr(episode_report, "build", lambda *a, **k: 1 / 0)
    pipe = make_pipeline()
    pipe.run("EP001", until="RENDER")
    assert (folder / "video.mp4").is_file()
    assert "episode_report_failed" in pipe.obs.events_path.read_text(encoding="utf-8")


def test_repeatability_needs_three_independent_episodes(tmp_path):
    def store(name, digest, status="READY_FOR_HUMAN_REVIEW"):
        folder = tmp_path / "episodios" / name
        folder.mkdir(parents=True)
        (folder / "relatorio.json").write_text(json.dumps({
            "schema": episode_report.SCHEMA, "episodio": name, "status": status, "conteudo_sha256": digest,
            "custos": {"llm_brl_estimado": 0}, "desempenho": {
                "duracao_video_s": 80, "processamento_por_segundo_de_video": 1, "ajustes_pedidos": 0,
                "etapas": {"RENDER": {"falhas": 0}}}}), encoding="utf-8")
    store("A", "a"), store("B", "b"), store("COPIA", "a")
    assert episode_report.compare(tmp_path)["status"] == "INSUFFICIENT_DATA"
    store("C", "c")
    assert episode_report.compare(tmp_path)["status"] == "PASS"
    store("D", "d", "FAIL")
    assert episode_report.compare(tmp_path)["status"] == "FAIL"


def titled(prompt):
    if "ETAPA: titulos" not in prompt:
        return responder(prompt)
    return json.dumps({"titulos": [
        {"titulo": "Davi desceu ao vale quando todos recuaram", "hipotese": "ação concreta"},
        {"titulo": "VOCE NAO VAI ACREDITAR", "hipotese": "isca"}, {"titulo": ""}, "x"]})


def test_owner_chooses_a_title_before_approval(cfg, make_pipeline, episode):
    cfg["roteiro"]["titulos_alternativos"] = True
    pipe = make_pipeline(providers=[SpyProvider(titled)])
    pipe.state.add_episode(*episode)
    pipe.run("EP001")
    folder = cfg.workspace / "episodios" / "EP001"
    rows = packaging.load(folder)
    assert len(rows) == 3
    weak = {c["criterio"] for c in rows[2]["avaliacao"] if c["status"] == "WARN"}
    assert {"sem_caixa_alta", "acentuacao"} <= weak
    assert "/titulo EP001 2" in approval.review_summary("EP001", folder)
    before = approval.content_hash(folder)
    assert packaging.choose(pipe.state, "EP001", folder, 2) == rows[1]["titulo"]
    assert approval.content_hash(folder) != before
    assert packaging.load(folder)
    with pytest.raises(ValueError):
        packaging.choose(pipe.state, "EP001", folder, 9)
    approval.approve(pipe.state, "EP001", folder, "owner")
    with pytest.raises(ValueError, match="aprovado"):
        packaging.choose(pipe.state, "EP001", folder, 1)
    assert json.loads((folder / "roteiro.json").read_text(encoding="utf-8"))["titulo"] == rows[1]["titulo"]


def test_telegram_title_command(cfg, make_pipeline, episode, monkeypatch):
    cfg["roteiro"]["titulos_alternativos"] = True
    pipe = make_pipeline(providers=[SpyProvider(titled)])
    pipe.state.add_episode(*episode)
    pipe.run("EP001")
    bot = approval.Telegram("t", {7})
    monkeypatch.setattr(bot, "_call", lambda *a: {"result": [
        {"update_id": 1, "message": {"chat": {"id": 7}, "text": "/titulo EP001 2"}},
        {"update_id": 2, "message": {"chat": {"id": 7}, "text": "/titulo EP001 abc"}},
        {"update_id": 3, "message": {"chat": {"id": 8}, "text": "/titulo EP001 1"}}]})
    handled = bot.poll_once(pipe.state, cfg.workspace)
    assert len(handled) == 2 and "Davi desceu" in handled[0] and "inexistente" in handled[1]


def test_image_provider_failure_keeps_its_reason(tmp_path, cfg, monkeypatch):
    cfg["imagens"]["provedor"] = "cloudflare"
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "a")
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "b")

    def fail(*args):
        raise RuntimeError("HTTP 429")
    monkeypatch.setattr(media, "_cloudflare_generate", fail)
    board = {"cenas": [{"id": 1, "plano": "wide", "seed": 1, "prompt_imagem": "x"}]}
    with pytest.raises(media.StageResult, match="HTTP 429") as error:
        media.make_images(board, tmp_path, cfg, allow_paid=True)
    assert error.value.status == "FAIL"


def test_commands(finished, cfg, tmp_path, capsys):
    config = tmp_path / "c.toml"
    config.write_text(f"[geral]\nworkspace = {json.dumps(str(cfg.workspace))}\n", encoding="utf-8")
    assert main(["--config", str(config), "episode-report", "EP001"]) == 1
    assert main(["--config", str(config), "episode-report"]) == 0
    assert "INSUFFICIENT_DATA" in capsys.readouterr().out
    assert main(["--config", str(config), "title", "EP001", "--opcao", "1"]) == 1
