"""Selection, billing gates and cache integrity without external providers."""
import hashlib
import json
import wave

import pytest

from vbp import media, voices
from vbp.obs import Observer, StageResult


def _wav(path, sample):
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        audio.writeframes(sample * 480)


@pytest.fixture
def selected(tmp_path, cfg, monkeypatch):
    provider = "elevenlabs"
    profile_id = "m-documentario-45"
    root = tmp_path / "voices"
    folder = root / profile_id
    folder.mkdir(parents=True)
    cfg["geral"]["voice_library"] = str(root)
    cfg["narracao"].update(provedor=provider, voice_profile=profile_id)
    card = folder / "ficha.json"
    card.write_text(json.dumps({"sample_text": "texto de teste", "direction": "tom sóbrio"}))
    samples = folder / "amostras"
    samples.mkdir()
    source = samples / "elevenlabs.wav"
    _wav(source, b"\x01\x00")
    monkeypatch.setattr(voices, "_load_provider_config", lambda _: {"providers": {provider: {
        "enabled": True, "model": "test-model", "voice_id": "test-voice",
        "estimated_usd_per_1k_units": 1.0,
    }}})
    voices.score_sample(root, profile_id, provider, naturalness=4, emotion=4, style_match=4,
                        cleanliness=4, reviewer="teste", source_path=source)
    reference = voices.select_reference(root, profile_id, provider, "licença sintética", "teste", source)
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-secret-marker")
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    monkeypatch.setattr(media, "probe_duration", lambda _: 1.0)

    def authorize_fixture():
        profile = json.loads(card.read_text())
        profile["rights"].update(confirmed=True, status="verified")
        card.write_text(json.dumps(profile))

    authorize_fixture()
    return root, profile_id, reference, card, authorize_fixture


@pytest.mark.parametrize("change,reason", [
    ("edit", "SHA-256.*diverge"),
    ("replace", "SHA-256.*diverge"),
    ("missing", "referência selecionado não existe"),
    ("wrong_digest", "SHA-256.*diverge"),
    ("legacy", "sem SHA-256"),
    ("revoked", "direitos da voz"),
    ("incomplete_audit", "auditoria auditiva"),
])
def test_preparation_blocks_drift_and_legacy_profiles(selected, change, reason):
    root, profile_id, reference, card, _ = selected
    profile = json.loads(card.read_text())
    assert profile["reference_sha256"] == hashlib.sha256(reference.read_bytes()).hexdigest()
    if change == "edit":
        reference.write_bytes(reference.read_bytes() + b"modified")
    elif change == "replace":
        replacement = reference.with_name("replacement.wav")
        _wav(replacement, b"\x02\x00")
        replacement.replace(reference)
    elif change == "missing":
        reference.unlink()
    elif change == "wrong_digest":
        profile["reference_sha256"] = "0" * 64
    elif change == "legacy":
        del profile["reference_sha256"]
    elif change == "revoked":
        profile["rights"]["status"] = "revoked"
    else:
        del profile["audits"]["elevenlabs"]["emotion"]
    card.write_text(json.dumps(profile))
    with pytest.raises(ValueError, match=reason):
        voices.prepare_selected_voice(root, profile_id, "elevenlabs")


def test_explicit_reselection_invalidates_cache_and_pending_rights_block_it(
        selected, cfg, tmp_path, monkeypatch):
    root, profile_id, reference, card, authorize_fixture = selected
    board = {"cenas": [{"id": 1, "texto": "Texto de uma cena."}]}
    episode = tmp_path / "ep"
    calls = []

    def synthesize(text, context):
        calls.append(context["reference_sha256"])
        return calls[-1].encode(), "audio/mpeg"

    monkeypatch.setattr(voices, "synthesize_selected_voice", synthesize)
    assert media.make_narration(board, episode, cfg, True)["geradas"] == 1
    assert media.make_narration(board, episode, cfg)["reaproveitadas"] == 1
    old_audio = episode / "audio" / "cena_001.mp3"
    replacement = reference.parent / "amostras" / "replacement.wav"
    _wav(replacement, b"\x02\x00")
    voices.score_sample(root, profile_id, "elevenlabs", naturalness=4, emotion=4, style_match=4,
                        cleanliness=4, reviewer="teste", source_path=replacement)
    voices.select_reference(root, profile_id, "elevenlabs", "revisão", "teste", replacement)
    with pytest.raises(StageResult, match="direitos da voz"):
        media.make_narration(board, episode, cfg, True)
    authorize_fixture()
    with pytest.raises(StageResult, match="--tts-live"):
        media.make_narration(board, episode, cfg)
    assert old_audio.read_bytes() == calls[0].encode()
    assert media.make_narration(board, episode, cfg, True)["geradas"] == 1
    assert len(set(calls)) == 2
    assert (old_audio.parent / "_antigos" / old_audio.name).read_bytes() == calls[0].encode()
    sidecar = json.loads(old_audio.with_suffix(".mp3.json").read_text())
    assert sidecar["reference_sha256"] == calls[1]
    assert sidecar["input_sha256"] == json.loads((old_audio.parent / "manifesto.json").read_text())["cena_001"]["entrada"]


def test_failed_selection_preserves_existing_wav_and_card(selected, tmp_path):
    root, profile_id, reference, card, _ = selected
    original = (reference.read_bytes(), card.read_bytes())
    bad = reference.parent / "amostras" / "bad.wav"
    bad.write_bytes(b"invalid")
    with pytest.raises(ValueError, match="WAV inválido"):
        voices.select_reference(root, profile_id, "elevenlabs", "", "teste", bad)
    assert (reference.read_bytes(), card.read_bytes()) == original


def test_missing_key_budget_and_provider_failure(selected, cfg, tmp_path, monkeypatch):
    episode = tmp_path / "ep"
    board = {"cenas": [{"id": 1, "texto": "Texto de uma cena."}]}
    calls = []

    def fail(*args):
        calls.append(True)
        raise RuntimeError("test-secret-marker")

    monkeypatch.setattr(voices, "_http", fail)
    with monkeypatch.context() as patch:
        patch.delenv("ELEVENLABS_API_KEY")
        with pytest.raises(StageResult, match="ELEVENLABS_API_KEY ausente"):
            media.make_narration(board, episode, cfg, True)
    cfg["narracao"]["max_cost_usd"] = 0.00001
    with pytest.raises(StageResult, match="excede teto"):
        media.make_narration(board, episode, cfg, True)
    assert not calls
    cfg["narracao"]["max_cost_usd"] = 1.0
    observer = Observer(tmp_path / "runs", echo=False)
    with observer.span("NARRACAO", episode="EP001") as stage:
        media.make_narration(board, episode, cfg, True)
    assert stage["status"] == "FAIL"
    assert len(calls) == 1
    assert not list((episode / "audio").glob("*.mp3*"))
    assert not (episode / "audio" / "manifesto.json").exists()
    assert all("test-secret-marker" not in path.read_text()
               for path in (tmp_path / "runs").rglob("*.jsonl"))


@pytest.mark.parametrize("url", [
    "https://generativelanguage.googleapis.com/v1beta/interactions",
    "https://api.elevenlabs.io/v1/text-to-speech/test",
    "https://api.fish.audio/v1/tts",
])
def test_real_transport_is_blocked(url, monkeypatch):
    monkeypatch.setattr(voices.urllib.request, "urlopen", lambda *args, **kwargs: pytest.fail("chamada externa"))
    with pytest.raises(voices.TTSProductionBlocked, match="produção não autorizada"):
        voices._http(url, {"key": "test-secret-marker"}, b"{}")


def test_missing_gemini_processing_consent_blocks_before_provider(selected, cfg, tmp_path, monkeypatch):
    _, _, _, card, _ = selected
    profile = json.loads(card.read_text())
    profile["winner"] = "gemini"
    card.write_text(json.dumps(profile))
    cfg["narracao"]["provedor"] = "gemini"
    monkeypatch.setattr(voices, "_http", lambda *args: pytest.fail("chamada externa"))
    board = {"cenas": [{"id": 1, "texto": "Texto de uma cena."}]}
    with pytest.raises(StageResult, match="aceite das condições"):
        media.make_narration(board, tmp_path / "ep", cfg, True)


def test_provider_switch_preserves_old_audio_outside_render_lookup(selected, cfg, tmp_path, monkeypatch):
    episode = tmp_path / "ep"
    audio = episode / "audio"
    audio.mkdir(parents=True)
    old_wav = audio / "cena_001.wav"
    _wav(old_wav, b"\x01\x00")
    old_bytes = old_wav.read_bytes()
    monkeypatch.setattr(voices, "synthesize_selected_voice", lambda *args: (b"mock mp3", "audio/mpeg"))
    board = {"cenas": [{"id": 1, "texto": "Texto de uma cena."}]}
    assert media.make_narration(board, episode, cfg, True)["geradas"] == 1
    assert media._find(audio, "cena_001", media.AUD_EXT).suffix == ".mp3"
    assert (audio / "_antigos" / old_wav.name).read_bytes() == old_bytes
