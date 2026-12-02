import json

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
