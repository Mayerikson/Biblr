import hashlib
import io
import json
import sys
from types import ModuleType, SimpleNamespace
import wave

import pytest

from vbp import media, voices, voice_benchmark
from vbp.obs import StageResult
from vbp.state import State
from vbp.tts_providers import PROVIDERS, effective_identity


pytestmark = pytest.mark.usefixtures("fish_quote_clock", "voice_authority")



def tariff(rate, end="2099-01-01"):
    return {"estimated_usd_per_1k_units": rate, "pricing_valid_before": end,
            "pricing_version": voices.FISH_PRICE_VERSION, "source": voices.FISH_PRICE_SOURCE}


def settings(provider):
    common = {"enabled": True, "language_code": "pt-BR", "estimated_usd_per_1k_units": .03}
    if provider == "google_cloud":
        return {**common, "model": "chirp3-hd", "format": "LINEAR16", "speaking_rate": 1.15,
                "voice_name": "pt-BR-Chirp3-HD-Achernar", "pricing_unit": "characters"}
    return {**common, "model": "s3-pro", "format": "mp3",
            "reference_id": "authorized-id", "pricing_unit": "utf8_bytes",
            "tariffs": {"s3-pro": tariff(.03)}}


def pcm():
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        wav.writeframes(bytes(4800))
    return output.getvalue()


def write_capture_evidence(sample, identity, *, capture_id="fixture-request"):
    record = {
        "audio_sha256": hashlib.sha256(sample.read_bytes()).hexdigest(), "identity": identity,
        "capture_id": capture_id, "captured_at": "2026-12-11T11:00:00Z", "context": "fixture offline",
    }
    receipt = json.dumps(record).encode()
    sample.with_suffix(sample.suffix + ".receipt.json").write_bytes(receipt)
    sample.with_suffix(sample.suffix + ".origin.json").write_text(json.dumps({
        "receipt_sha256": hashlib.sha256(receipt).hexdigest(), "status": "verified_by_reviewer",
        "reviewer": "fixture",
    }))
    return record


def pin_capture(root, sample, approved):
    receipt = sample.with_suffix(sample.suffix + ".receipt.json").read_bytes()
    receipt_hash = hashlib.sha256(receipt).hexdigest()
    record = json.loads(receipt)
    external = json.dumps({
        **{key: record[key] for key in ("capture_id", "identity", "audio_sha256")},
        "receipt_sha256": receipt_hash, "source": "export externo de fixture",
    }).encode()
    digest = hashlib.sha256(external).hexdigest()
    directory = root / "capture-evidence"
    root.mkdir(parents=True, exist_ok=True)
    from vbp.voice_capture import CAPTURE_AUTHORITY, manage_capture_ledger

    if not (root / CAPTURE_AUTHORITY).exists():
        manage_capture_ledger(root, "initialize", "fixture", "isolated test")
    (directory / (digest + ".json")).write_bytes(external)
    approved[receipt_hash] = digest
    return digest


def test_registry_has_expected_providers_and_chirp_character_price():
    assert set(PROVIDERS) == {"gemini", "elevenlabs", "fish", "google_cloud", "azure"}
    assert not PROVIDERS["google_cloud"].key_env
    assert voices.estimate_selected_voice_cost("áé", {
        "provider": "google_cloud", "settings": settings("google_cloud"),
    }) == pytest.approx(.00006)
    assert voices.estimate_selected_voice_cost("áé", {
        "provider": "fish", "settings": settings("fish"),
    }) == pytest.approx(.00012)
    with pytest.raises(ValueError, match="5.000 bytes"):
        voices.estimate_selected_voice_cost("á" * 2501, {
            "provider": "google_cloud", "settings": settings("google_cloud"),
        })


@pytest.mark.parametrize("changes", [
    {"voice_name": "en-US-Chirp3-HD-Achernar"}, {"format": "OGG_OPUS"},
    {"speaking_rate": float("nan")}, {"pricing_unit": "utf8_bytes"},
])
def test_chirp_rejects_invalid_configuration(changes):
    with pytest.raises(ValueError):
        effective_identity("google_cloud", {**settings("google_cloud"), **changes})


def test_chirp_uses_adc_rest_and_does_not_retry(monkeypatch):
    observed = {}
    google, cloud = ModuleType("google"), ModuleType("google.cloud")
    google.__path__ = []
    cloud.__path__ = []
    def sdk(**kwargs):
        observed["client"] = kwargs
        def synthesize(**request):
            observed["synthesize"] = request
            return SimpleNamespace(audio_content=pcm())
        return SimpleNamespace(synthesize_speech=synthesize)
    cloud.texttospeech = SimpleNamespace(TextToSpeechClient=sdk, AudioEncoding=SimpleNamespace(LINEAR16=1))
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.cloud", cloud)
    with pytest.raises(voices.TTSProductionBlocked):
        voices._dispatch_voice("fala", {"provider": "google_cloud", "settings": settings("google_cloud")})
    assert not observed
    monkeypatch.setattr(voices, "_require_remote_transport", lambda: None)
    assert voices._dispatch_voice("fala", {
        "provider": "google_cloud", "settings": settings("google_cloud"),
    }) == (pcm(), "audio/wav")
    assert observed["client"] == {"transport": "rest",
                                  "client_options": {"api_endpoint": "texttospeech.googleapis.com"}}
    assert observed["synthesize"]["retry"] is None
    assert observed["synthesize"]["request"]["voice"]["language_code"] == "pt-BR"
    assert "speaking_rate" not in observed["synthesize"]["request"]["audio_config"]

    def fail(**kwargs):
        raise RuntimeError("private token")
    cloud.texttospeech.TextToSpeechClient = fail
    with pytest.raises(RuntimeError, match="falha de ADC") as exc:
        voices._google_cloud("fala", settings("google_cloud"))
    assert "private token" not in str(exc.value)


def test_fish_request_reference_id_and_invalid_response(monkeypatch):
    observed = {}
    def response(url, headers, body):
        observed.update(url=url, model=headers["model"], body=json.loads(body))
        return b"ID3valid-fixture"
    monkeypatch.setattr(voices, "_http", response)
    assert voices._fish("teste", settings("fish"), "fake") == (b"ID3valid-fixture", "audio/mpeg")
    assert observed == {"url": "https://api.fish.audio/v1/tts", "model": "s3-pro",
                        "body": {"text": "teste", "format": "mp3", "reference_id": "authorized-id", "language": "pt-BR"}}
    monkeypatch.setattr(voices, "_http", lambda *args: b"<html>erro</html>")
    with pytest.raises(RuntimeError, match="não é MP3"):
        voices._fish("teste", settings("fish"), "fake")


@pytest.mark.parametrize("provider", ["fish", "google_cloud"])
def test_new_provider_uses_rights_audit_cache_and_sqlite(tmp_path, cfg, monkeypatch, provider):
    root = tmp_path / "voices"
    folder = root / "m-documentario-45"
    samples = folder / "amostras"
    samples.mkdir(parents=True)
    sample = samples / "approved.wav"
    sample.write_bytes(pcm())
    configuration = settings(provider)
    binding_key = PROVIDERS[provider].binding
    profile = {"id": folder.name, "sample_text": "Frase", "provider_overrides": {
        provider: {binding_key: configuration[binding_key]},
    }}
    card = folder / "ficha.json"
    card.write_text(json.dumps(profile))
    approved = {}
    monkeypatch.setattr(voices, "_load_provider_config", lambda _: {
        "providers": {provider: configuration}, "capture_trust": {"receipts": approved},
    })
    write_capture_evidence(sample, effective_identity(provider, configuration))
    pin_capture(root, sample, approved)
    voices.score_sample(root, folder.name, provider, naturalness=4, emotion=4, style_match=4,
                        cleanliness=4, reviewer="fixture", source_path=sample)
    voices.select_reference(root, folder.name, provider, "fixture", "fixture", source_path=sample)
    profile = json.loads(card.read_text())
    assert profile["rights"]["confirmed"] is False
    profile["data_processing_acknowledgment"] = {
        "provider": provider, "accepted": True, "accepted_by": "fixture", "accepted_at": "2026-12-11",
    }
    def save():
        content = json.dumps(profile)
        card.write_text(content)
        card.with_suffix(".yaml").write_text(content)
    save()
    with pytest.raises(ValueError, match="direitos"):
        voices.prepare_selected_voice(root, folder.name, provider)
    profile["rights"].update(confirmed=True, reviewer="fixture", evidence="fixture", status="approved")
    save()
    if provider == "fish":
        with pytest.raises(ValueError, match="consentimento"):
            voices.prepare_selected_voice(root, folder.name, provider)
        profile["rights"]["consent_evidence"] = "fixture only"
        save()
        monkeypatch.setenv("FISH_API_KEY", "mock")

    cfg["geral"]["voice_library"] = str(root)
    cfg["narracao"].update(provedor=provider, voice_profile=folder.name)
    ep = cfg.workspace / "episodios" / "EP01"
    board = {"cenas": [{"id": 1, "texto": "Frase"}]}
    calls = []
    def synthesize(text, context):
        calls.append(text)
        return (pcm(), "audio/wav") if provider == "google_cloud" else (b"ID3fixture", "audio/mpeg")
    monkeypatch.setattr(voices, "synthesize_selected_voice", synthesize)
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    monkeypatch.setattr(media, "probe_duration", lambda _: 1)
    def normalize(source, target, *, speaking_rate):
        assert speaking_rate == 1.15
        target.write_bytes(source.read_bytes())
    monkeypatch.setattr(media, "_normalize_gemini_wav", normalize)
    with pytest.raises(StageResult, match="--tts-live"):
        media.make_narration(board, ep, cfg, allow_paid=False)
    assert not calls
    first = media.make_narration(board, ep, cfg, allow_paid=True)
    assert first["geradas"] == 1
    assert media.make_narration(board, ep, cfg, allow_paid=False)["reaproveitadas"] == 1
    assert calls == ["Frase"]
    name = "cena_001" + PROVIDERS[provider].extension
    metadata = json.loads((ep / "audio" / (name + ".json")).read_text())
    assert metadata["reference_sha256"] == hashlib.sha256(pcm()).hexdigest()
    assert metadata["effective_cost_usd"] is None and metadata["latency_ms"] >= 0
    assert metadata["provider_settings"] == effective_identity(provider, configuration)
    with State(cfg.workspace / "estado.sqlite3").conn() as conn:
        assert conn.execute("SELECT status FROM tts_jobs").fetchall()[0][0] == "COMMITTED"
    configuration["model" if provider == "fish" else "speaking_rate"] = "different" if provider == "fish" else 1.2
    with pytest.raises(StageResult, match="vínculo atual"):
        media.make_narration(board, ep, cfg)
    assert len(calls) == 1


def test_benchmark_validates_capture_identity_and_preserves_bytes(tmp_path, monkeypatch):
    root = tmp_path / "voices"
    folder = root / voice_benchmark.PROFILE_ID
    folder.mkdir(parents=True)
    config = settings("google_cloud")
    (folder / "ficha.json").write_text(json.dumps({
        "id": folder.name, "provider_overrides": {"google_cloud": {"voice_name": config["voice_name"]}},
    }))
    monkeypatch.setattr(voices, "_load_provider_config", lambda _: {"providers": {"google_cloud": config}})
    captures = tmp_path / "captures"
    captures.mkdir()
    wav = captures / "google_cloud.wav"
    wav.write_bytes(pcm())
    (captures / "google_cloud.wav.json").write_text(json.dumps({
        "provider": "google_cloud", "model": config["model"], "voice": config["voice_name"],
        "language_code": "pt-BR", "text_sha256": voice_benchmark.TEXT_DIGEST,
        "configuration": effective_identity("google_cloud", config),
        "audio_sha256": hashlib.sha256(pcm()).hexdigest(), "latency_ms": 50,
    }))
    def normalize(args, **kwargs):
        if args[-1] == "-":
            return SimpleNamespace(returncode=0, stderr=b'{"input_i":"-23","input_tp":"-2","input_lra":"0"}')
        from pathlib import Path
        with wave.open(str(Path(args[-1])), "wb") as wav:
            wav.setparams((1, 3, 48000, 0, "NONE", "not compressed"))
            wav.writeframes(bytes(4800 * 3))
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(voice_benchmark.subprocess, "run", normalize)
    output = tmp_path / "results"
    report = voice_benchmark.benchmark(root, captures, output)
    assert report["providers"]["google_cloud"]["status"] == "PASS"
    assert report["providers"]["google_cloud"]["origin"]["status"] == "UNKNOWN"
    assert report["providers"]["google_cloud"]["review"]["naturalidade_ptbr"] is None
    assert report["providers"]["fish"]["status"] == "BLOCKED"
    assert wav.read_bytes() == pcm()
    assert (output / "google_cloud.wav").is_file()
    with pytest.raises(FileExistsError):
        voice_benchmark.benchmark(root, captures, output)


def test_expired_gemini_estimate_requires_review():
    with pytest.raises(ValueError, match="tarifa expirada"):
        voices._estimate_job_cost("teste", {
            "pricing_unit": "audio_seconds", "pricing_valid_before": "2000-01-01",
            "estimated_usd_per_10_seconds": .00225,
        })
