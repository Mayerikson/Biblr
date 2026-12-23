"""The engine must go from an approved script to a finished video on its own."""

import json
import wave

import pytest

from vbp import approval, local_tts, media
from vbp.autopilot import MAX_FAILURES, one_pass
from vbp.cli import main
from vbp.config import load_config
from vbp.demo import responder
from vbp.obs import StageResult
from vbp.state import State


class Voice:
    """Stands in for the local model: one tone per call."""

    def __init__(self):
        self.calls = []

    def create(self, text, voice, speed, lang):
        import numpy as np
        self.calls.append((text, voice, speed, lang))
        return np.sin(np.arange(12000) / 9).astype("float32") * .02, 24000


@pytest.fixture
def world(cfg, make_pipeline, episode):
    state = State(cfg.workspace / "estado.sqlite3")
    make_pipeline().state.add_episode(*episode)
    sent, now = [], [1000.0]

    def go(**changes):
        options = {"notify": sent.append, "clock": lambda: now[0], **changes}
        make = options.pop("make", make_pipeline)
        return one_pass(cfg, state, make, **options)[-1]
    return {"cfg": cfg, "state": state, "go": go, "sent": sent, "now": now,
            "dir": cfg.workspace / "episodios" / "EP001"}


def approve(world):
    approval.approve(world["state"], "EP001", world["dir"], "owner")


def test_stops_for_approval_then_finishes_alone(world):
    assert world["go"]()["situacao"] == "AGUARDANDO_SEU_OK"
    assert not (world["dir"] / "video.mp4").exists()
    runs = len(list((world["cfg"].workspace / "runs").iterdir()))
    assert world["go"]()["situacao"] == "AGUARDANDO_SEU_OK"
    assert len(world["sent"]) == 1 and "/aprovar EP001" in world["sent"][0]
    assert len(list((world["cfg"].workspace / "runs").iterdir())) == runs

    approve(world)
    result = world["go"]()
    assert result["situacao"] == "PRONTO"
    assert (world["dir"] / "video.mp4").is_file()
    assert world["state"].episode("EP001")["status"] == "PRONTO"
    assert world["go"]()["situacao"] == "PRONTO"
    assert len(world["sent"]) == 2


def test_requested_change_is_rewritten_and_reviewed_again(world):
    world["go"]()
    first = approval.content_hash(world["dir"])
    approval.request_changes(world["state"], "EP001", world["dir"], "owner", "mais curto")

    def make():
        from tests.conftest import SpyProvider
        from vbp.pipeline import Pipeline
        return Pipeline(world["cfg"], providers=[SpyProvider(
            lambda p: responder(p).replace("coragem", "bravura"))], echo=False)
    result = world["go"](make=make)
    if approval.content_hash(world["dir"]) != first:
        assert result["situacao"] == "AGUARDANDO_SEU_OK"
        assert len(world["sent"]) == 2
    assert not (world["dir"] / "video.mp4").exists()


def test_blocked_step_waits_and_a_config_fix_retries_now(world):
    world["go"]()
    approve(world)
    world["cfg"]["imagens"]["provedor"] = "cloudflare"
    result = world["go"]()
    assert result["situacao"] == "BLOCKED" and "Cloudflare" in result["detalhe"]
    assert world["go"]()["situacao"] == "AGUARDANDO_NOVA_TENTATIVA"
    world["now"][0] += 3601
    assert world["go"]()["situacao"] == "BLOCKED"
    assert len(world["sent"]) == 2  # review + one problem notice
    world["cfg"]["imagens"]["provedor"] = "placeholder"
    assert world["go"]()["situacao"] == "PRONTO"


def test_repeated_failure_stops(world, monkeypatch):
    world["go"]()
    approve(world)

    def broken(*args, **kwargs):
        raise OSError("disk")
    monkeypatch.setattr(media, "make_images", broken)
    for _ in range(MAX_FAILURES):
        result = world["go"]()
        world["now"][0] += 10_000
    assert result["situacao"] == "PARADO"
    monkeypatch.undo()
    assert world["go"]()["situacao"] == "PARADO"
    assert world["sent"][-1].startswith("EP001: parado")


def test_notice_failure_does_not_stop_production(world):
    def offline(text):
        raise OSError("offline")
    assert world["go"](notify=offline)["situacao"] == "AGUARDANDO_SEU_OK"
    world["go"]()
    assert len(world["sent"]) == 1


def test_changed_content_after_approval_is_never_rendered(world):
    world["go"]()
    approve(world)
    path = world["dir"] / "roteiro.json"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert world["go"]()["situacao"] == "AGUARDANDO_SEU_OK"
    assert not (world["dir"] / "video.mp4").exists()


def test_command_never_publishes(tmp_path, capsys):
    config = tmp_path / "c.toml"
    config.write_text(
        f'[geral]\nworkspace = {json.dumps(str(tmp_path / "ws"))}\n', encoding="utf-8")
    base = ["--config", str(config)]
    assert main([*base, "add", "EP001", "--titulo", "Davi e Golias", "--tema", "coragem",
                 "--referencias", "1 Samuel 17:4-11"]) == 0
    assert main([*base, "autopilot", "--intervalo", "5"]) == 2
    with pytest.raises(SystemExit):
        main([*base, "autopilot", "--uma-vez", "--live"])
    assert main([*base, "autopilot", "--uma-vez", "--fake-llm"]) in (0, 1)
    assert "EP001" in capsys.readouterr().out


# --- local voice -----------------------------------------------------------

BOARD = {"cenas": [{"id": 1, "texto": "Uma frase."}, {"id": 2, "texto": "Outra frase."}]}


def test_local_voice_writes_levelled_scenes_and_reuses_them(tmp_path, cfg, monkeypatch):
    np = pytest.importorskip("numpy")
    voice = Voice()
    monkeypatch.setattr(local_tts, "prepare", lambda opts: voice)
    cfg["narracao"].update(provedor="kokoro", kokoro_pausa_s=.5)
    result = media.make_narration(BOARD, tmp_path, cfg)
    assert result["geradas"] == 2
    assert voice.calls[0] == ("Uma frase.", "pm_alex", .9, "pt-br")
    with wave.open(str(tmp_path / "audio/cena_001.wav")) as wav:
        assert wav.getparams()[:3] == (1, 2, 24000)
        assert wav.getnframes() == 24000
        data = np.frombuffer(wav.readframes(12000), "<i2") / 32768
    assert abs(20 * np.log10(np.sqrt(np.mean(data ** 2))) + 17) < .3
    assert media.make_narration(BOARD, tmp_path, cfg)["reaproveitadas"] == 2
    cfg["narracao"]["kokoro_voz"] = "pf_dora"
    assert media.make_narration(BOARD, tmp_path, cfg)["geradas"] == 2


def test_local_voice_blocks_when_not_installed_or_invalid(tmp_path, cfg):
    cfg["narracao"]["provedor"] = "kokoro"
    with pytest.raises(StageResult, match="setup-kokoro"):
        media.make_narration(BOARD, tmp_path, cfg)
    cfg["narracao"]["kokoro_voz"] = "outra"
    with pytest.raises(StageResult, match="kokoro_voz"):
        media.make_narration(BOARD, tmp_path, cfg)


def test_installer_rejects_altered_files_and_skips_valid_ones(tmp_path, monkeypatch):
    import hashlib
    import io

    good = b"model"
    monkeypatch.setattr(local_tts, "FILES", {
        "m.onnx": (len(good), hashlib.sha256(good).hexdigest())})
    with pytest.raises(local_tts.LocalVoiceUnavailable, match="SHA-256"):
        local_tts.install(tmp_path, lambda *a, **k: io.BytesIO(b"wrong"))
    assert not list(tmp_path.iterdir())
    assert local_tts.install(tmp_path, lambda *a, **k: io.BytesIO(good)) == ["m.onnx"]
    assert local_tts.install(tmp_path, lambda *a, **k: 1 / 0) == []


# --- Azure Speech ----------------------------------------------------------

AZURE = {"model": "neural", "region": "brazilsouth", "voice_name": "pt-BR-AntonioNeural",
         "language_code": "pt-BR", "pricing_unit": "characters"}


def test_azure_request_and_existing_block(monkeypatch):
    from vbp import voices
    sent = {}

    def http(url, headers, body, **kwargs):
        sent.update(url=url, headers=headers, body=body.decode("utf-8"))
        return b"RIFF" + bytes(60)
    with pytest.raises(voices.TTSProductionBlocked):
        voices._azure("Olá", AZURE, "key")
    monkeypatch.setattr(voices, "_http", http)
    assert voices._azure("Sal & <luz>", AZURE, "key")[1] == "audio/wav"
    assert sent["url"].startswith("https://brazilsouth.tts.speech.microsoft.com/")
    assert "Sal &amp; &lt;luz&gt;" in sent["body"]
    assert "key" not in sent["url"] + sent["body"].replace("speak", "")


@pytest.mark.parametrize("change", [
    {"region": "evil.example/x"}, {"voice_name": "en-US-GuyNeural"},
    {"voice_name": "pt-BR-X'/><"}, {"pricing_unit": "audio_seconds"},
])
def test_azure_rejects_unsafe_settings(change):
    from vbp.tts_providers import PROVIDERS
    with pytest.raises(ValueError):
        PROVIDERS["azure"].validate("azure", {**AZURE, **change})


# --- cinematic direction ---------------------------------------------------

FIELDS = ("narrative_intent", "subject_action", "emotion", "gaze", "reaction", "camera_motivation")


def test_llm_direction_reaches_the_image_prompt(cfg, make_pipeline, episode):
    from tests.conftest import SpyProvider

    def answer(prompt):
        if "ETAPA: direcao" not in prompt:
            return responder(prompt)
        good = {"id": 1, **{key: "Luz sobre a pedra" for key in FIELDS}}
        return json.dumps({"cenas": [good, {**good, "id": 2, "gaze": ""}, {**good, "id": 999}]})
    cfg["storyboard"].update(direcao_cinematografica=True, camera_suave=True)
    pipe = make_pipeline(providers=[SpyProvider(answer)])
    pipe.state.add_episode(*episode)
    pipe.run("EP001", until="STORYBOARD")
    folder = cfg.workspace / "episodios" / "EP001"
    scenes = json.loads((folder / "storyboard.json").read_text(encoding="utf-8"))["cenas"]
    assert "DIRECAO CINEMATOGRAFICA" in scenes[0]["prompt_imagem"]
    assert "cinematic_direction" not in scenes[1]
    assert any(scene["movimento"].endswith("_smooth") for scene in scenes)
    explain = json.loads((folder / "storyboard.json.explain.json").read_text(encoding="utf-8"))
    assert explain["direcao_cinematografica"]["cenas_dirigidas"] == 1


def test_autopilot_example_fits_the_image_limit():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    cfg = load_config(root / "config/pipeline.autopilot.example.toml")
    words = cfg.get_path("video.duracao_alvo_min") * cfg.get_path("video.palavras_por_minuto")
    most = words * (1 + cfg.get_path("roteiro.tolerancia_palavras"))
    assert most / cfg.get_path("video.palavras_por_cena") <= cfg.get_path(
        "imagens.cloudflare_max_calls_episode")
