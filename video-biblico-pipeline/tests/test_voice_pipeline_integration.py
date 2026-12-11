import hashlib
import json
import math
import shutil
import struct
import subprocess
import wave

import pytest

from vbp import media, voices
from vbp.obs import StageResult


def _board():
    return {"cenas": [
        {"id": 1, "texto": "A primeira cena apresenta o contexto histórico."},
        {"id": 2, "texto": "A segunda cena explica as consequências."},
    ]}


def _voice_context():
    return {
        "profile_id": "m-documentario-45",
        "provider": "elevenlabs",
        "settings": {
            "enabled": True,
            "model": "eleven_v4",
            "voice_id": "voice-test-123",
            "output_format": "mp3_44100_128",
            "language_code": "pt",
        },
        "reference_sha256": "a" * 64,
        "api_key": "test-key-not-real",
        "api_key_env": "ELEVENLABS_API_KEY",
        "voice_id": "voice-test-123",
    }


def test_elevenlabs_requires_explicit_paid_tts_opt_in(tmp_path, cfg, monkeypatch):
    cfg["geral"]["voice_library"] = str(tmp_path / "voices")
    cfg["narracao"].update({"provedor": "elevenlabs", "voice_profile": "m-documentario-45"})
    calls = []
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *args: _voice_context())
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda text, context: 0.01)
    monkeypatch.setattr(voices, "synthesize_selected_voice", lambda *args: calls.append(args) or (b"mp3", "audio/mpeg"))
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    monkeypatch.setattr(media, "probe_duration", lambda _path: 2.0)

    with pytest.raises(StageResult, match="--tts-live"):
        media.make_narration(_board(), tmp_path / "EP001", cfg, allow_paid=False)

    assert calls == []
    assert not list((tmp_path / "EP001" / "audio").glob("*.mp3"))


def test_elevenlabs_generates_per_scene_and_reuses_manifest_cache(tmp_path, cfg, monkeypatch):
    cfg["geral"]["voice_library"] = str(tmp_path / "voices")
    cfg["narracao"].update({"provedor": "elevenlabs", "voice_profile": "m-documentario-45"})
    generated = []
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *args: _voice_context())
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda text, context: 0.02)
    monkeypatch.setattr(voices, "synthesize_selected_voice", lambda text, context: generated.append(text) or (b"fake-mp3-audio", "audio/mpeg"))
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    monkeypatch.setattr(media, "probe_duration", lambda _path: 2.0)

    first = media.make_narration(_board(), tmp_path / "EP001", cfg, allow_paid=True)
    assert first["geradas"] == 2
    assert first["chamadas"] == 2
    assert first["custo_estimado_usd"] == 0.04
    assert first["custo_confirmado"] is False
    assert len(generated) == 2
    assert (tmp_path / "EP001" / "audio" / "cena_001.mp3").read_bytes() == b"fake-mp3-audio"
    sidecar = json.loads((tmp_path / "EP001" / "audio" / "cena_001.mp3.json").read_text(encoding="utf-8"))
    assert sidecar["provider"] == "elevenlabs" and sidecar["cost_confirmed"] is False

    second = media.make_narration(_board(), tmp_path / "EP001", cfg, allow_paid=True)
    assert second["geradas"] == 0
    assert second["reaproveitadas"] == 2
    assert second["chamadas"] == 0
    assert len(generated) == 2


def test_elevenlabs_cost_ceiling_blocks_before_any_api_call(tmp_path, cfg, monkeypatch):
    cfg["geral"]["voice_library"] = str(tmp_path / "voices")
    cfg["narracao"].update({"provedor": "elevenlabs", "voice_profile": "m-documentario-45", "max_cost_usd": 0.03})
    calls = []
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *args: _voice_context())
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda text, context: 0.02)
    monkeypatch.setattr(voices, "synthesize_selected_voice", lambda *args: calls.append(args) or (b"mp3", "audio/mpeg"))
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    monkeypatch.setattr(media, "probe_duration", lambda _path: 2.0)

    with pytest.raises(StageResult, match="excede teto"):
        media.make_narration(_board(), tmp_path / "EP001", cfg, allow_paid=True)
    assert calls == []


def test_elevenlabs_call_limit_blocks_before_any_api_call(tmp_path, cfg, monkeypatch):
    cfg["geral"]["voice_library"] = str(tmp_path / "voices")
    cfg["narracao"].update({"provedor": "elevenlabs", "voice_profile": "m-documentario-45", "max_calls": 1})
    calls = []
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *args: _voice_context())
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda text, context: 0.01)
    monkeypatch.setattr(voices, "synthesize_selected_voice", lambda *args: calls.append(args) or (b"mp3", "audio/mpeg"))
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    monkeypatch.setattr(media, "probe_duration", lambda _path: 2.0)

    with pytest.raises(StageResult, match="limite por episódio"):
        media.make_narration(_board(), tmp_path / "EP001", cfg, allow_paid=True)
    assert calls == []


def test_selected_voice_requires_rights_audit_and_existing_reference(tmp_path, monkeypatch):
    root = tmp_path / "voices"
    profile_dir = root / "m-documentario-45"
    profile_dir.mkdir(parents=True)
    (profile_dir / "referencia.wav").write_bytes(b"wav-reference")
    profile = {
        "id": "m-documentario-45",
        "winner": "elevenlabs",
        "reference_audio": "referencia.wav",
        "reference_sha256": hashlib.sha256(b"wav-reference").hexdigest(),
        "rights": {"confirmed": True, "evidence": "Voice license reviewed", "reviewer": "Owner"},
        "audits": {"elevenlabs": {"reviewer": "Owner", "naturalness_ptbr": 5, "emotion": 4,
                                  "style_match": 5, "audio_cleanliness": 5}},
        "provider_overrides": {"elevenlabs": {"voice_id": "voice-test-123"}},
    }
    (profile_dir / "ficha.json").write_text(json.dumps(profile), encoding="utf-8")
    monkeypatch.setattr(voices, "_load_provider_config", lambda _root: {"providers": {"elevenlabs": {
        "enabled": True, "api_key_env": "ELEVENLABS_API_KEY", "model": "eleven_v4",
        "voice_id": "", "pricing_unit": "characters", "estimated_usd_per_1k_units": 0.08,
    }}})
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key-not-real")

    identity = voices.effective_identity("elevenlabs", voices._effective_settings(profile, "elevenlabs"))
    for review in (profile["rights"], profile["audits"]["elevenlabs"]):
        review.update(binding=identity, reference_sha256=profile["reference_sha256"])
    (profile_dir / "ficha.json").write_text(json.dumps(profile), encoding="utf-8")

    context = voices.prepare_selected_voice(root, "m-documentario-45", "elevenlabs")
    assert context["voice_id"] == "voice-test-123"
    assert voices.estimate_selected_voice_cost("texto de teste", context) > 0

    profile["rights"]["confirmed"] = False
    (profile_dir / "ficha.json").write_text(json.dumps(profile), encoding="utf-8")
    with pytest.raises(ValueError, match="direitos da voz"):
        voices.prepare_selected_voice(root, "m-documentario-45", "elevenlabs")


def test_rebinding_provider_voice_invalidates_old_audit_and_rights(tmp_path):
    root = tmp_path / "voices"
    profile_dir = root / "m-documentario-45"
    profile_dir.mkdir(parents=True)
    profile = {
        "id": "m-documentario-45", "winner": "elevenlabs", "reference_audio": "referencia.wav",
        "rights": {"confirmed": True, "evidence": "approved", "reviewer": "Owner"},
        "audits": {"elevenlabs": {"reviewer": "Owner", "naturalness_ptbr": 5}},
        "provider_overrides": {"elevenlabs": {"voice_id": "old-voice"}},
    }
    (profile_dir / "ficha.json").write_text(json.dumps(profile), encoding="utf-8")

    voices.bind_provider_voice(root, "m-documentario-45", "elevenlabs", voice_id="new-voice")
    updated = json.loads((profile_dir / "ficha.json").read_text(encoding="utf-8"))
    assert updated["provider_overrides"]["elevenlabs"]["voice_id"] == "new-voice"
    assert updated["winner"] is None
    assert updated["reference_audio"] is None
    assert updated["rights"]["confirmed"] is False
    assert "elevenlabs" not in updated["audits"]


def test_paid_tts_opt_in_is_independent_from_live_publishing(cfg):
    from vbp.pipeline import Pipeline

    pipeline = Pipeline(cfg, live=False, tts_live=True, echo=False)
    assert pipeline.tts_live is True
    assert pipeline.live is False


def _gemini_context():
    return {
        "profile_id": "m-documentario-charon",
        "provider": "gemini",
        "settings": {
            "enabled": True,
            "model": "gemini-3.8-flash-tts",
            "voice_name": "Charon",
            "pricing_unit": "audio_seconds",
        },
        "reference_sha256": "a" * 64,
        "api_key": "test-key-not-real",
        "api_key_env": "GEMINI_API_KEY",
        "voice_name": "Charon",
        "style": "Narração documental grave, imponente e sóbria.",
    }


def test_gemini_requires_explicit_paid_tts_opt_in(tmp_path, cfg, monkeypatch):
    cfg["geral"]["voice_library"] = str(tmp_path / "voices")
    cfg["narracao"].update({"provedor": "gemini", "voice_profile": "m-documentario-charon"})
    calls = []
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *args: _gemini_context())
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda text, context: 0.01)
    monkeypatch.setattr(voices, "synthesize_selected_voice", lambda *args: calls.append(args) or (b"pcm", "audio/pcm"))

    with pytest.raises(StageResult, match="--tts-live"):
        media.make_narration(_board(), tmp_path / "EP001", cfg, allow_paid=False)

    assert calls == []
    assert not list((tmp_path / "EP001" / "audio").glob("*.wav"))


def test_gemini_generates_documentary_wav_per_scene_and_reuses_cache(tmp_path, cfg, monkeypatch):
    import shutil

    cfg["geral"]["voice_library"] = str(tmp_path / "voices")
    cfg["narracao"].update({"provedor": "gemini", "voice_profile": "m-documentario-charon"})
    generated = []
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *args: _gemini_context())
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda text, context: 0.02)
    monkeypatch.setattr(voices, "synthesize_selected_voice",
                        lambda text, context: generated.append(text) or (b"fake-gemini-pcm", "audio/pcm"))
    monkeypatch.setattr(voices, "_write_gemini_wav",
                        lambda _data, path: path.write_bytes(b"fake-source-wav"))
    monkeypatch.setattr(voices, "_validate_wav", lambda _path: None)
    monkeypatch.setattr(media, "_apply_documentary_mastering",
                        lambda source, target: shutil.copyfile(source, target))
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    monkeypatch.setattr(media, "probe_duration", lambda _path: 2.0)

    first = media.make_narration(_board(), tmp_path / "EP001", cfg, allow_paid=True)
    assert first["geradas"] == 2
    assert first["chamadas"] == 2
    assert first["custo_estimado_usd"] == 0.04
    assert first["audio_preset"] == media.DOCUMENTARY_AUDIO_PRESET
    assert len(generated) == 2
    final_audio = tmp_path / "EP001" / "audio" / "cena_001.wav"
    source_audio = tmp_path / "EP001" / "audio" / "cena_001.source.wav"
    assert final_audio.read_bytes() == b"fake-source-wav"
    assert source_audio.read_bytes() == b"fake-source-wav"
    sidecar = json.loads(final_audio.with_suffix(".wav.json").read_text(encoding="utf-8"))
    assert sidecar["provider"] == "gemini"
    assert sidecar["voice_name"] == "Charon"
    assert sidecar["audio_preset"] == media.DOCUMENTARY_AUDIO_PRESET
    assert sidecar["cost_confirmed"] is False

    second = media.make_narration(_board(), tmp_path / "EP001", cfg, allow_paid=True)
    assert second["geradas"] == 0
    assert second["reaproveitadas"] == 2
    assert second["chamadas"] == 0
    assert len(generated) == 2

    # A direction change changes the performance and must invalidate the cache.
    context = _gemini_context()
    context["style"] = "Leitura mais pausada, solene e contemplativa."
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *args: context)
    third = media.make_narration(_board(), tmp_path / "EP001", cfg, allow_paid=True)
    assert third["geradas"] == 2
    assert third["reaproveitadas"] == 0
    assert third["chamadas"] == 2
    assert len(generated) == 4


def test_gemini_cost_ceiling_blocks_before_any_api_call(tmp_path, cfg, monkeypatch):
    cfg["geral"]["voice_library"] = str(tmp_path / "voices")
    cfg["narracao"].update({"provedor": "gemini", "voice_profile": "m-documentario-charon", "max_cost_usd": 0.03})
    calls = []
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *args: _gemini_context())
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda text, context: 0.02)
    monkeypatch.setattr(voices, "synthesize_selected_voice", lambda *args: calls.append(args) or (b"pcm", "audio/pcm"))

    with pytest.raises(StageResult, match="excede teto"):
        media.make_narration(_board(), tmp_path / "EP001", cfg, allow_paid=True)
    assert calls == []



def test_documentary_mastering_uses_real_ffmpeg_and_preserves_source(tmp_path):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg e ffprobe são necessários para este teste de integração")

    source = tmp_path / "source.wav"
    target = tmp_path / "master.wav"
    sample_rate = 24000
    frames = bytearray()
    for index in range(sample_rate):
        # Sinal de teste determinístico, sem qualquer chamada de serviço externo.
        value = int(5000 * math.sin(2 * math.pi * 220 * index / sample_rate))
        frames.extend(struct.pack("<h", value))

    with wave.open(str(source), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(bytes(frames))

    original_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    media._apply_documentary_mastering(source, target)

    assert source.is_file()
    assert hashlib.sha256(source.read_bytes()).hexdigest() == original_hash
    assert target.is_file() and target.stat().st_size > 44

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=codec_name,sample_rate,channels,bits_per_sample",
         "-of", "default=noprint_wrappers=1", str(target)],
        check=True, capture_output=True, text=True,
    )
    metadata = dict(line.split("=", 1) for line in probe.stdout.splitlines() if "=" in line)
    assert metadata["codec_name"] == "pcm_s24le"
    assert metadata["sample_rate"] == "48000"
    assert metadata["channels"] == "1"
    assert metadata["bits_per_sample"] == "24"
    assert media.probe_duration(target) > 0


def test_documentary_preset_is_scoped_to_charon_profile():
    assert media.DOCUMENTARY_AUDIO_PROFILE_ID == "m-documentario-charon"
    assert media.DOCUMENTARY_AUDIO_PRESET == "charon-documentary-v1"
