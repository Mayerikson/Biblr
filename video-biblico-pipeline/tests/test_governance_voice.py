import json
import wave
import zipfile

import pytest

from vbp import compliance, voices
from vbp.contracts import EVENT_CONTRACT_VERSION, validate_event


pytestmark = pytest.mark.usefixtures("fish_quote_clock")



def test_event_contract_requires_version_and_bounds_payload():
    event = {
        "schema_version": EVENT_CONTRACT_VERSION, "event_id": "evt-001",
        "ts": "2026-12-02T10:00:00-03:00", "run_id": "run-001",
        "mode": "DRY_RUN", "event": "stage_start", "status": "PASS",
    }
    validate_event(event)
    with pytest.raises(ValueError, match="obrigatórios"):
        validate_event({"event": "x"})
    with pytest.raises(ValueError, match="64 KiB"):
        validate_event({**event, "data": {"blob": "x" * 70000}})


def test_voice_library_initializes_ten_profiles(tmp_path):
    root = voices.init_voice_library(tmp_path / "voices")
    assert (root / "catalogo.yaml").exists()
    assert len(voices.PROFILES) == 11
    for profile_id, *_ in voices.PROFILES:
        assert (root / profile_id / "ficha.json").exists()
        assert (root / profile_id / "ficha.yaml").exists()
        assert (root / profile_id / "amostras").is_dir()


def test_voice_generate_dry_run_blocks_without_provider_pricing(tmp_path, monkeypatch):
    voices.init_voice_library(tmp_path / "voices")
    monkeypatch.setattr(voices, "ROOT", tmp_path)
    config = tmp_path / "config"
    config.mkdir()
    (config / "voices.toml").write_text(
        """[providers.gemini]
enabled=true
api_key_env="GEMINI_API_KEY"
model="gemini-3.8-flash-tts"
pricing_unit="characters"
estimated_usd_per_1k_units=0.0
""",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="preço"):
        voices.generate_samples(tmp_path / "voices", ["m-documentario-45"], ["gemini"], 5.0, dry_run=True)


def test_compliance_requires_evidence_and_invalidates_on_content_change(tmp_path):
    ep = tmp_path / "EP1"
    ep.mkdir()
    (ep / "roteiro.json").write_text('{"title":"one"}', encoding="utf-8")
    from vbp import asset_registry
    asset_file = ep / "assets" / "cover.txt"
    asset_file.parent.mkdir()
    asset_file.write_text("asset fixture", encoding="utf-8")
    asset_registry.init_registry(ep)
    asset_registry.add_asset(ep, file="assets/cover.txt", kind="image", license_name="Test license",
                     evidence="Fixture only", rights_status="GENERATED",
                     generated_by="test-suite", model="fixture-v1")
    compliance.init_checklist(ep)
    with pytest.raises(ValueError, match="evidência"):
        compliance.set_check(ep, "originality_value", "PASS", "")
    for key in compliance.CHECKS:
        compliance.set_check(ep, key, "PASS", "Revisado em teste; evidência fictícia")
    compliance.approve(ep, "Revisor de teste")
    assert compliance.is_approved(ep)[0]
    (ep / "roteiro.json").write_text('{"title":"changed"}', encoding="utf-8")
    assert not compliance.is_approved(ep)[0]


def test_evidence_bundle_includes_hashes_and_excludes_secrets(tmp_path):
    ep = tmp_path / "workspace" / "episodios" / "EP9"
    ep.mkdir(parents=True)
    (ep / "roteiro.json").write_text('{"title":"sample"}', encoding="utf-8")
    (ep / "video.mp4").write_bytes(b"fake-video")
    (ep / ".env").write_text("API_KEY=must-not-leak", encoding="utf-8")
    runs = tmp_path / "workspace" / "runs" / "run-1"
    runs.mkdir(parents=True)
    (runs / "events.jsonl").write_text(
        '{"episode":"EP9","run_id":"run-1","event":"render","status":"PASS"}\n'
        '{"episode":"EP10","run_id":"run-1","event":"other"}\n', encoding="utf-8")
    (runs / "run_summary.json").write_text('{"run_id":"run-1","status":"PASS"}', encoding="utf-8")
    from vbp.evidence import create_bundle
    bundle = create_bundle(ep, tmp_path / "workspace" / "runs")
    with zipfile.ZipFile(bundle) as z:
        names = set(z.namelist())
        assert "roteiro.json" in names and "video.mp4" in names
        assert "evidence_manifest.json" in names
        assert ".env" not in names
        events = z.read("runs/run-1/events.jsonl").decode()
        assert "EP9" in events and "EP10" not in events


def test_voice_selection_requires_listening_audit_and_rights(tmp_path):
    voices.init_voice_library(tmp_path / "voices")
    profile_id = "m-documentario-45"
    sample = tmp_path / "voices" / profile_id / "amostras" / "gemini.wav"
    with wave.open(str(sample), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(b"\x00\x00" * 240)
    with pytest.raises(ValueError, match="auditoria auditiva"):
        voices.select_reference(tmp_path / "voices", profile_id, "gemini", "licença", "revisor")
    voices.score_sample(tmp_path / "voices", profile_id, "gemini", naturalness=5, emotion=4,
                        style_match=5, cleanliness=5, reviewer="Revisor")
    # Seleção de áudio não deve confirmar direitos nem exigir evidência de licença.
    target = voices.select_reference(tmp_path / "voices", profile_id, "gemini", "", "Revisor")
    assert target.exists()
    ficha = __import__("json").loads((target.parent / "ficha.json").read_text(encoding="utf-8"))
    assert ficha["rights"]["confirmed"] is False
    assert ficha["rights"]["status"] == "pending_verification"

    # Mesmo quando uma evidência é registrada, a seleção não a transforma em licença confirmada.
    target = voices.select_reference(tmp_path / "voices", profile_id, "gemini",
                                     "Termos comerciais a verificar", "Revisor")
    ficha = __import__("json").loads((target.parent / "ficha.json").read_text(encoding="utf-8"))
    assert ficha["rights"]["confirmed"] is False
    assert ficha["rights"]["evidence"] == "Termos comerciais a verificar"
    assert (target.parent / "ficha.yaml").exists()
    assert (target.parent / "referencia.txt").read_text(encoding="utf-8")


def test_voice_init_is_idempotent_and_preserves_reference(tmp_path):
    root = voices.init_voice_library(tmp_path / "voices")
    reference = root / "m-documentario-45" / "referencia.txt"
    reference.write_text("texto preservado", encoding="utf-8")
    voices.init_voice_library(tmp_path / "voices")
    assert reference.read_text(encoding="utf-8") == "texto preservado"


def test_voice_dry_run_estimates_cost_before_any_provider_call(tmp_path, monkeypatch):
    voices.init_voice_library(tmp_path / "voices")
    monkeypatch.setattr(voices, "ROOT", tmp_path)
    config = tmp_path / "config"
    config.mkdir()
    (config / "voices.toml").write_text(
        """[providers.gemini]
enabled=true
api_key_env="GEMINI_API_KEY"
model="gemini-3.8-flash-tts"
pricing_unit="characters"
estimated_usd_per_1k_units=1.0
""",
        encoding="utf-8",
    )
    result = voices.generate_samples(tmp_path / "voices", ["m-documentario-45"], ["gemini"], 5.0, dry_run=True)
    assert result["status"] == "DRY_RUN"
    assert result["calls_planned"] == 1
    assert 0 < result["estimated_cost_usd"] < 5
    with pytest.raises(ValueError, match="max_cost_usd"):
        voices.generate_samples(tmp_path / "voices", ["m-documentario-45"], ["gemini"], float("nan"), dry_run=True)



def test_multi_profile_batch_requires_distinct_provider_voice_ids(tmp_path, monkeypatch):
    voices.init_voice_library(tmp_path / "voices")
    monkeypatch.setattr(voices, "ROOT", tmp_path)
    config = tmp_path / "config"
    config.mkdir()
    (config / "voices.toml").write_text(
        """[providers.gemini]
enabled=true
api_key_env="GEMINI_API_KEY"
model="gemini-3.8-flash-tts"
voice_name="Kore"
pricing_unit="characters"
estimated_usd_per_1k_units=1.0
""",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="voice bind individual"):
        voices.generate_samples(tmp_path / "voices", ["m-documentario-45", "f-didatica-35"], ["gemini"], 5.0, dry_run=True)
    voices.bind_provider_voice(tmp_path / "voices", "m-documentario-45", "gemini", voice_name="Kore")
    voices.bind_provider_voice(tmp_path / "voices", "f-didatica-35", "gemini", voice_name="Aoede")
    result = voices.generate_samples(tmp_path / "voices", ["m-documentario-45", "f-didatica-35"], ["gemini"], 5.0, dry_run=True)
    assert result["calls_planned"] == 2



def test_gemini_adapter_uses_interactions_tts_and_style_metadata(monkeypatch):
    import base64
    payload = {
        "steps": [{
            "type": "model_output",
            "content": [{"type": "audio", "data": base64.b64encode(b"RIFFfake").decode(),
                         "mime_type": "audio/wav"}],
        }]
    }
    captured = {}
    def fake_http(url, headers, body):
        captured["url"] = url
        captured["body"] = json.loads(body.decode())
        return json.dumps(payload).encode()
    monkeypatch.setattr(voices, "_http", fake_http)
    data, mime = voices._gemini("Texto falado.", "narração documental sóbria",
                                {"model": "gemini-3.8-flash-tts", "voice_name": "Kore"}, "secret")
    assert data == b"RIFFfake"
    assert mime == "audio/wav"
    assert captured["url"].endswith("/v1beta/interactions")
    assert captured["body"]["input"][0]["content"][0]["text"] == "Texto falado."
    assert captured["body"]["input"][0]["content"][0]["annotations"][0]["style"] == "narração documental sóbria"



def test_asset_registry_detects_changed_file_hash(tmp_path):
    from vbp import asset_registry
    ep = tmp_path / "EP-ASSET"
    (ep / "media").mkdir(parents=True)
    media = ep / "media" / "image.bin"
    media.write_bytes(b"original")
    asset_registry.init_registry(ep)
    asset_registry.add_asset(ep, file="media/image.bin", kind="image", license_name="CC BY 4.0",
                     evidence="Source and attribution recorded", rights_status="CC_BY",
                     source_url="https://example.org/image", creator="Creator")
    assert asset_registry.validate_registry(ep)[0]
    media.write_bytes(b"changed")
    valid, errors = asset_registry.validate_registry(ep)
    assert not valid and any("hash mudou" in item for item in errors)


def test_gemini_cost_estimate_uses_audio_duration_and_text_tokens():
    settings = {
        "pricing_unit": "audio_seconds",
        "estimated_usd_per_10_seconds": 0.00225,
        "estimated_words_per_minute": 150,
        "estimated_usd_per_1m_text_tokens": 0.50,
    }
    cost = voices._estimate_job_cost("um dois três quatro cinco seis sete oito nove dez", settings)
    assert cost > 0
    expected_audio_component = (10 / 150 * 60 / 10) * 0.00225
    assert cost >= expected_audio_component
    with pytest.raises(ValueError, match="preço por 1.000 unidades"):
        voices._estimate_job_cost("teste", {"pricing_unit": "characters", "estimated_usd_per_1k_units": 0})


def test_full_voice_cast_dry_run_respects_thirty_call_and_five_dollar_caps(tmp_path, monkeypatch):
    root = tmp_path / "voices"
    voices.init_voice_library(root)
    monkeypatch.setattr(voices, "ROOT", tmp_path)
    config = tmp_path / "config"
    config.mkdir()
    (config / "voices.toml").write_text(
        '''[providers.gemini]
enabled=true
api_key_env="GEMINI_API_KEY"
model="gemini-3.8-flash-tts"
pricing_unit="audio_seconds"
estimated_usd_per_10_seconds=0.00225
estimated_words_per_minute=150
estimated_usd_per_1m_text_tokens=0.50
[providers.fish]
enabled=true
api_key_env="FISH_API_KEY"
model="drama-3"
[providers.fish.tariffs.drama-3]
pricing_valid_before="2099-01-01"
pricing_version="fish-list-5e76ddb-2026-12"
source="https://github.com/fishaudio/docs/blob/5e76ddb42fa2cc0f7e0cf1989f253ddf31053e93/developer-guide/models-pricing/pricing-and-rate-limits.mdx"
estimated_usd_per_1k_units=0.05
[providers.elevenlabs]
enabled=true
api_key_env="ELEVENLABS_API_KEY"
model="eleven_v4"
pricing_unit="characters"
estimated_usd_per_1k_units=0.08
''', encoding="utf-8")
    gemini_voices = ["Zephyr", "Puck", "Charon", "Kore", "Fenrir", "Leda", "Orus", "Aoede", "Callirrhoe", "Autonoe", "CharonTestVoice11"]
    for index, (profile_id, *_rest) in enumerate(voices.PROFILES):
        voices.bind_provider_voice(root, profile_id, "gemini", voice_name=gemini_voices[index])
        voices.bind_provider_voice(root, profile_id, "fish", voice_id=f"fish-dry-{index:02d}")
        voices.bind_provider_voice(root, profile_id, "elevenlabs", voice_id=f"eleven-dry-{index:02d}")
    ids = [profile_id for profile_id, *_rest in voices.PROFILES]
    with pytest.raises(ValueError, match="lote teria 33 chamadas; limite atual é 30"):
        voices.generate_samples(root, ids, ["gemini", "fish", "elevenlabs"], 5.0, max_calls=30, dry_run=True)
    batch_ids = ids[:10]
    result = voices.generate_samples(root, batch_ids, ["gemini", "fish", "elevenlabs"], 5.0, max_calls=30, dry_run=True)
    assert result["status"] == "DRY_RUN"
    assert result["calls_planned"] == 30
    assert result["estimated_cost_usd"] < 5.0
    with pytest.raises(ValueError, match="limite atual é 29"):
        voices.generate_samples(root, batch_ids, ["gemini", "fish", "elevenlabs"], 5.0, max_calls=29, dry_run=True)


def test_compliance_init_discards_old_checks_when_artifact_changes(tmp_path):
    from vbp import compliance

    path = tmp_path / "storyboard.json"
    path.write_text("{}", encoding="utf-8")
    compliance.init_checklist(tmp_path)
    old = compliance.set_check(tmp_path, "full_playback_review", "NOT_APPLICABLE", "fixture")
    assert compliance.init_checklist(tmp_path) == old

    path.write_text('{"cenas":[]}', encoding="utf-8")
    new = compliance.init_checklist(tmp_path)
    assert new["content_hash"] != old["content_hash"]
    assert new["approval"] is None
    assert all(item["status"] == "NOT_RUN" and item["evidence"] == "" for item in new["checks"].values())
    assert compliance.load_checklist(tmp_path) == new
