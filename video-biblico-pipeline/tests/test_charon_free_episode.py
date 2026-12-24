"""Owner-approved Charon narration on the free route, end to end with a synthetic gateway."""
import hashlib
import io
import json
import runpy
import sys
import tomllib
import wave
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from test_charon_homologation import original  # noqa: F401  (disposable voice profile)
from vbp import approval, cli, media, voices
from vbp.assets import check_licenses
from vbp.obs import StageResult
from vbp.pipeline import Pipeline
from vbp.voice_authority import DispatchUncertain

TOOL = Path(__file__).resolve().parents[1] / "scripts" / "prepare-charon-approval.py"
SCENES = ["O farol ainda acende às seis.", "Ninguém sabe quem troca a lâmpada."]
FLAGS = ["--reviewer", "teste", "--decision", "AVP PR de teste", "--confirm-original-text",
         "--confirm-audited-reference", "--accept-free-data-use"]


def spoken(seconds=1.0):
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(int(6000 * ((i // 40) % 2 * 2 - 1)).to_bytes(2, "little", signed=True)
                                 for i in range(int(24000 * seconds))))
    return out.getvalue(), "audio/wav"


@pytest.fixture
def studio(tmp_path, cfg, original, voice_authority, monkeypatch):  # noqa: F811
    root, _, profile, save = original
    profile["rights"] = {"confirmed": False, "status": "pending_verification"}
    save()
    config = tmp_path / "projeto" / "config"
    config.mkdir(parents=True)
    (config / "voices.toml").write_text(
        '[providers.gemini]\nenabled = false # manter\nmodel = "gemini-3.8-flash-tts"\nvoice_name = "Kore"\n', encoding="utf-8")
    monkeypatch.setattr(voices, "ROOT", config.parent)
    monkeypatch.setattr(media, "FREE_CHARON_INTERVAL_S", 0)
    cfg["geral"]["voice_library"] = str(root)
    cfg["narracao"].update(provedor="gemini", voice_profile=voices.CHARON_PROFILE, max_cost_usd=0, max_calls=5)
    folder = cfg.workspace / "episodios" / "FAROL01"
    folder.mkdir(parents=True)

    def write(texts):
        (folder / "roteiro.json").write_text(json.dumps({"titulo": "Farol"}), encoding="utf-8")
        (folder / "storyboard.json").write_text(json.dumps({"titulo": "Farol", "cenas": [
            {"id": i, "texto": text, "plano": "medium", "movimento": "static"} for i, text in enumerate(texts, 1)]}),
            encoding="utf-8")
        approval.approve(pipe().state, "FAROL01", folder, "teste")

    def pipe(**options):
        return Pipeline(cfg, providers=[], echo=False, **options)

    pipe().state.add_episode("FAROL01", "Farol", "ficção", "", "")
    write(SCENES)

    def authorize(*extra, episode="FAROL01"):
        tool = runpy.run_path(str(TOOL))
        tool["main"].__globals__.update(ROOT=config.parent, load_config=lambda: cfg)
        monkeypatch.setattr(sys, "argv", ["tool", "--episode", episode, *FLAGS, *extra])
        return tool["main"]()

    # The production gateway stores the record it receives; the fixture does the same.
    monkeypatch.setattr(voice_authority, "register_charon_approval",
                        lambda pin, record, evidence: voice_authority.add_approval(pin, record), raising=False)
    voice_authority.config, voice_authority.write, voice_authority.pipe = config, write, pipe
    voice_authority.authorize, voice_authority.folder = authorize, folder
    return voice_authority


def narrate(studio, **options):
    summary = studio.pipe(tts_live=True, **options).run("FAROL01", until="NARRACAO") if options else None
    if summary:
        return summary["stages"][-1]
    board = json.loads((studio.folder / "storyboard.json").read_text(encoding="utf-8"))
    return media.make_narration(board, studio.folder, studio.pipe().cfg, True)


def test_authorized_episode_is_narrated_at_zero_cost(studio):
    sent = []
    studio.transport = lambda request: sent.append(request) or spoken()
    with pytest.raises(StageResult, match="aprovação humana ativa|direitos"):
        narrate(studio)
    assert studio.authorize() == 0
    assert narrate(studio)["geradas"] == 2
    assert [r.text for r in sent] == SCENES
    assert {(r.route, r.voice) for r in sent} == {("developer-free", "Charon")}
    sidecar = json.loads(next((studio.folder / "audio").glob("cena_001.wav.json")).read_text(encoding="utf-8"))
    assert sidecar["estimated_cost_usd"] == 0
    # Internal assessment only: the live-publication gate still refuses this audio.
    assert any("audio/cena_001.wav" in p for p in check_licenses(studio.folder)[0])
    settings = tomllib.loads((studio.config / "voices.toml").read_text(encoding="utf-8"))
    assert settings["providers"]["gemini"]["enabled"] is True and settings["charon_authorization"]["status"] == "approved"


def test_changed_text_is_outside_the_authorization(studio):
    studio.transport = lambda request: pytest.fail("texto não autorizado foi enviado")
    studio.authorize()
    studio.write([SCENES[0], "Uma fala nova que ninguém autorizou."])
    with pytest.raises(StageResult, match="fora do escopo"):
        narrate(studio)


def test_tool_refuses_long_or_unapproved_episodes(studio):
    studio.write(["palavra " * 700])
    with pytest.raises(ValueError, match="60 s"):
        studio.authorize()
    (studio.folder / "storyboard.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="aprovação editorial"):
        studio.authorize()


def test_valid_authorization_is_never_replaced_but_an_expired_one_is(studio):
    studio.authorize()
    before = (studio.config / "voices.toml").read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="vigente"):
        studio.authorize()
    assert (studio.config / "voices.toml").read_text(encoding="utf-8") == before
    pin = tomllib.loads(before)["charon_authorization"]["sha256"]
    old = json.loads((studio.config / "charon-authorizations" / f"{pin}.json").read_text(encoding="utf-8"))
    old["expires_at"] = (datetime.now(timezone.utc) - timedelta(days=4)).isoformat()
    raw = json.dumps(old).encode()
    expired = hashlib.sha256(raw).hexdigest()
    (studio.config / "charon-authorizations" / f"{expired}.json").write_bytes(raw)
    (studio.config / "voices.toml").write_text(before.replace(pin, expired), encoding="utf-8")
    assert studio.authorize() == 0
    after = (studio.config / "voices.toml").read_text(encoding="utf-8")
    assert expired not in after and after.count("[charon_authorization]") == 1 and "# manter" in after


def test_uncertain_scene_gets_one_reviewed_retry(studio):
    studio.authorize()

    def unstable(request):
        if request.text == SCENES[1]:
            raise OSError("cota")
        return spoken()

    studio.transport = unstable
    with pytest.raises((StageResult, DispatchUncertain)):
        narrate(studio)
    for operation, status in list(studio.operations.items()):
        if status == "STARTED":
            studio.operations[operation] = "UNCERTAIN"  # what the real gateway records
    studio.transport = lambda request: spoken()
    with pytest.raises(StageResult, match="interrompida"):
        narrate(studio)  # never repeated on its own
    assert narrate(studio, retry_charon=(2, "outra pessoa"))["status"] == "BLOCKED"
    assert narrate(studio, retry_charon=(2, "teste"))["status"] == "PASS"
    assert narrate(studio)["reaproveitadas"] == 2


def test_free_calls_are_spaced(studio, monkeypatch):
    waits = []
    monkeypatch.setattr(media, "FREE_CHARON_INTERVAL_S", 20)
    monkeypatch.setattr(media.time, "sleep", waits.append)
    studio.transport = lambda request: spoken()
    studio.authorize()
    narrate(studio)
    assert waits.count(20) == 1  # between two scenes, not before the first


@pytest.mark.parametrize("missing", [["--reviewer"], ["--tts-live"], ["--until"], ["--episode"]])
def test_retry_command_needs_every_explicit_choice(missing, cfg, monkeypatch, capsys):
    options = {"--episode": ["FAROL01"], "--reviewer": ["teste"], "--until": ["NARRACAO"], "--tts-live": []}
    monkeypatch.setattr(cli, "load_config", lambda *a: cfg)
    argv = ["run", "--retry-charon-scene", "2"]
    for name, value in options.items():
        if name not in missing:
            argv += [name, *value]
    assert cli.main(argv) == 2
    assert "--retry-charon-scene exige" in capsys.readouterr().err
