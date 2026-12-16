"""Reproduce the PR #79 audit findings without access to providers or original voices."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import hashlib
import json
import shutil
import wave

import pytest

from test_voice_multiprovider import pcm, pin_capture, settings, tariff, write_capture_evidence
from vbp import media, voice_benchmark, voices
from vbp.obs import StageResult
from vbp.state import State
from vbp.tts_providers import effective_identity


pytestmark = pytest.mark.usefixtures("fish_quote_clock", "voice_authority")



def test_fish_model_switch_reloads_tariff_and_returns_to_original(tmp_path, monkeypatch):
    config = tmp_path / "config"
    config.mkdir()
    (config / "voices.toml").write_text("""
[providers.fish]
enabled = true
reference_id = "fixture-voice"
model = "s3-pro"
estimated_usd_per_1k_units = 0.001
[providers.fish.tariffs.s3-pro]
estimated_usd_per_1k_units = 0.015
pricing_valid_before = "2099-01-01"
pricing_version = "fish-list-5e76ddb-2026-12"
source = "https://github.com/fishaudio/docs/blob/5e76ddb42fa2cc0f7e0cf1989f253ddf31053e93/developer-guide/models-pricing/pricing-and-rate-limits.mdx"
[providers.fish.tariffs.drama-3]
estimated_usd_per_1k_units = 0.050
pricing_valid_before = "2099-01-01"
pricing_version = "fish-list-5e76ddb-2026-12"
source = "https://github.com/fishaudio/docs/blob/5e76ddb42fa2cc0f7e0cf1989f253ddf31053e93/developer-guide/models-pricing/pricing-and-rate-limits.mdx"
""")
    monkeypatch.setattr(voices, "ROOT", tmp_path)
    expected = {"s3-pro": 0.015, "drama-3": 0.050}
    for model in ("s3-pro", "drama-3", "s3-pro"):
        profile = {"provider_overrides": {"fish": {
            "model": model, "tariffs": {"drama-3": {"estimated_usd_per_1k_units": 0.001}},
        }}}
        effective = voices._effective_settings(profile, "fish")
        assert voices.estimate_selected_voice_cost("á" * 500, {"provider": "fish", "settings": effective}) == pytest.approx(expected[model])


@pytest.mark.parametrize("model,tariff,error", [
    ("unknown", None, "tarifa vigente"),
    ("bad model", {}, "modelo inválido"),
    ("s3-pro", {"estimated_usd_per_1k_units": .015, "pricing_valid_before": "2000-01-01"}, "expirada"),
    ("s3-pro", {"estimated_usd_per_1k_units": .015}, "tarifa vigente"),
    ("s3-pro", tariff(True), "tarifa vigente"),
])
def test_fish_rejects_unpriced_expired_and_invalid_models(model, tariff, error):
    effective = dict(settings("fish"), model=model, tariffs={model: tariff})
    with pytest.raises(ValueError, match=error):
        voices.estimate_selected_voice_cost("texto", {"provider": "fish", "settings": effective})


def test_fish_changed_model_reservation_uses_its_tariff(tmp_path, cfg, monkeypatch):
    effective = settings("fish")
    effective["tariffs"] = {model: tariff(rate)
                            for model, rate in {"s3-pro": .015, "drama-3": .050}.items()}
    effective["model"] = "drama-3"
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *_: {
        "provider": "fish", "settings": effective, "config_revision": voices._provider_config_revision(),
        "reference_id": "authorized-id", "reference_sha256": "0" * 64,
        "api_key": "fixture",
    })
    monkeypatch.setattr(voices, "current_voice", lambda ctx: nullcontext(ctx))
    monkeypatch.setattr(voices, "synthesize_selected_voice", lambda *_: pytest.fail("chamada indevida"))
    cfg["narracao"].update(provedor="fish", voice_profile="m-documentario-45", max_cost_usd=.03)
    ep = cfg.workspace / "episodios" / "TEST001"
    with pytest.raises(StageResult, match="excede teto"):
        media.make_narration({"cenas": [{"id": 1, "texto": "x" * 1000}]}, ep, cfg, True)
    with State(cfg.workspace / "estado.sqlite3").conn() as conn:
        assert tuple(conn.execute("""
            SELECT status, estimated_microusd, model FROM tts_runs JOIN tts_run_models ON run_id = id
        """).fetchone()) == ("BLOCKED", 50000, "drama-3")
        assert conn.execute("SELECT count(*) FROM tts_jobs").fetchone()[0] == 0


@pytest.mark.parametrize("provider", ["fish", "google_cloud"])
def test_capture_requires_evidence_of_identity_and_exact_bytes(tmp_path, monkeypatch, provider):
    root = tmp_path / "voices"
    profile_id = "m-documentario-45"
    folder = root / profile_id / "amostras"
    folder.mkdir(parents=True)
    sample = folder / "approved.wav"
    sample.write_bytes(pcm())
    config = settings(provider)
    identity = effective_identity(provider, config)
    voice_key = voices.PROVIDERS[provider].binding
    profile = {"provider_overrides": {provider: {voice_key: config[voice_key]}}, "sample_text": "fixture"}
    card = folder.parent / "ficha.json"
    card.write_text(json.dumps(profile))
    approved = {}
    monkeypatch.setattr(voices, "_load_provider_config", lambda _: {
        "providers": {provider: config}, "capture_trust": {"receipts": approved},
    })

    def score():
        return voices.score_sample(root, profile_id, provider, naturalness=4, emotion=4, style_match=4,
                                   cleanliness=4, reviewer="fixture", source_path=sample)

    with pytest.raises(ValueError, match="procedência desconhecida"):
        score()
    write_capture_evidence(sample, dict(identity, voice="not-the-configured-voice"))
    with pytest.raises(ValueError, match="identidade configurada"):
        score()
    write_capture_evidence(sample, identity)
    pin_capture(root, sample, approved)
    origin = score()["capture_origin"]
    assert origin["identity"] == identity
    receipt = sample.with_suffix(".wav.receipt.json")
    receipt.write_bytes(receipt.read_bytes().replace(b"fixture-request", b"another-request"))
    with pytest.raises(ValueError, match="atestação"):
        score()
    write_capture_evidence(sample, identity, capture_id="different-execution")
    pin_capture(root, sample, approved)
    with pytest.raises(ValueError, match="já vinculado"):
        voices.select_reference(root, profile_id, provider, "fixture", "fixture", sample)
    sample.write_bytes(pcm() + b"other")
    with pytest.raises(ValueError, match="identidade configurada"):
        score()
    sample.write_bytes(pcm())
    write_capture_evidence(sample, identity)
    new_voice = "other-id" if provider == "fish" else "pt-BR-Chirp3-HD-Kore"
    voices.bind_provider_voice(root, profile_id, provider, **{
        "voice_id" if provider == "fish" else "voice_name": new_voice,
    })
    with pytest.raises(ValueError, match="identidade configurada"):
        score()
    assert voices._profile(root, profile_id)["review_history"][0]["audit"]["capture_origin"] == origin


@pytest.fixture
def legacy(tmp_path, monkeypatch):
    root = tmp_path / "voices"
    profile_id = "m-documentario-45"
    sample = root / profile_id / "amostras" / "elevenlabs.wav"
    sample.parent.mkdir(parents=True)
    sample.write_bytes(pcm())
    provider = "elevenlabs"
    config = {"enabled": True, "voice_id": "voice-A", "model": "model-A"}
    card = sample.parent.parent / "ficha.json"
    card.write_text(json.dumps({"sample_text": "fixture"}))
    monkeypatch.setattr(voices, "_load_provider_config", lambda _: {"providers": {provider: config}})
    voices.score_sample(root, profile_id, provider, naturalness=4, emotion=4, style_match=4,
                        cleanliness=4, reviewer="fixture")
    voices.select_reference(root, profile_id, provider, "license fixture", "fixture")
    with voices._edit_voice_profile(root, profile_id) as (profile, _):
        profile["rights"].update(confirmed=True, status="approved")
    return root, profile_id, provider, config


@pytest.mark.parametrize("change", [{"voice_id": "voice-B"}, {"model": "model-B"},
                                    {"voice_id": "voice-B", "model": "model-B"}])
def test_legacy_direct_config_edit_invalidates_old_reviews(legacy, change):
    root, profile_id, provider, config = legacy
    assert voices.prepare_selected_voice(root, profile_id, provider)["voice_id"] == "voice-A"
    prior = voices._profile(root, profile_id)
    config.update(change)
    with pytest.raises(ValueError, match="vínculo atual"):
        voices.prepare_selected_voice(root, profile_id, provider)
    with pytest.raises(ValueError, match="divergem da auditoria"):
        voices.select_reference(root, profile_id, provider, "", "fixture")
    assert voices._profile(root, profile_id) == prior

    voices.score_sample(root, profile_id, provider, naturalness=4, emotion=4, style_match=4,
                        cleanliness=4, reviewer="fixture")
    with pytest.raises(ValueError, match="vínculo atual"):
        voices.prepare_selected_voice(root, profile_id, provider)
    voices.select_reference(root, profile_id, provider, "", "fixture")
    current = voices._profile(root, profile_id)
    assert current["rights"]["confirmed"] is False
    assert current["rights"]["evidence"] == ""
    assert prior["rights"] in [entry["rights"] for entry in current["review_history"]]


def test_legacy_card_without_binding_needs_reaudit(legacy):
    root, profile_id, provider, _ = legacy
    with voices._edit_voice_profile(root, profile_id) as (profile, _):
        profile["audits"][provider].pop("binding")
        profile["rights"].pop("binding")
    with pytest.raises(ValueError, match="vínculo atual"):
        voices.prepare_selected_voice(root, profile_id, provider)
    assert voices._profile(root, profile_id)["rights"]["confirmed"] is True


def test_reconciliation_is_atomic_idempotent_and_retains_price_floor(tmp_path):
    path = tmp_path / "state.sqlite3"
    state = State(path)
    run, status, _ = state.plan_tts("ep", "fish", None, [("scene", "hash", 15)], 100,
                                    "RESERVED", None, model="s3-pro")
    assert status == "RESERVED"
    state.mark_tts_job(run, "scene", "RESERVED", "STARTED")
    with state.conn() as conn:
        assert conn.execute("SELECT effective_microusd FROM tts_job_costs").fetchone()[0] is None
    state.finish_tts(run, "FAIL", "uncertain")
    assert state.plan_tts("ep", "fish", None, [("scene", "changed-hash", 1)], 100,
                          "RESERVED", None, model="s3-pro")[1] == "BLOCKED"
    with pytest.raises(ValueError, match="provedor/modelo"):
        state.reconcile_tts(run, "scene", "fish", "drama-3", "receipt-1", 90, "a" * 64)

    def reconcile():
        return State(path).reconcile_tts(run, "scene", "fish", "s3-pro", "receipt-1", 90, "a" * 64)

    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(lambda _: reconcile(), range(2)))
    assert result[0] == result[1] and result[0]["delta_microusd"] == 75
    assert state.plan_tts("ep", "fish", None, [("scene-2", "hash2", 15)], 100,
                          "RESERVED", None, model="s3-pro")[1] == "BLOCKED"
    other, status, _ = state.plan_tts("ep", "fish", None, [("scene-2", "hash2", 10)], 100,
                                      "RESERVED", None, model="s3-pro")
    assert status == "RESERVED"
    state.mark_tts_job(other, "scene-2", "RESERVED", "STARTED")
    state.finish_tts(other, "FAIL", "uncertain")
    with pytest.raises(ValueError, match="outra tentativa"):
        state.reconcile_tts(other, "scene-2", "fish", "s3-pro", "receipt-1", 0, "b" * 64)
    with pytest.raises(ValueError, match="outra tentativa"):
        state.reconcile_tts(other, "scene-2", "fish", "s3-pro", "receipt-2", 0, "a" * 64)
    state.reconcile_tts(other, "scene-2", "fish", "s3-pro", "receipt-2", 0, "b" * 64)
    with state.conn() as conn:
        assert [row[0] for row in conn.execute("SELECT effective_microusd FROM tts_job_costs ORDER BY scene")] == [90, 0]
    assert state.plan_tts("ep", "fish", None, [("scene-3", "hash3", 1)], 100,
                          "RESERVED", None, model="s3-pro")[1] == "BLOCKED"


@pytest.mark.parametrize("limit", ["normal", "seconds", "bytes", "duplicate"])
def test_benchmark_bounds_and_preserves_verified_captures(tmp_path, monkeypatch, limit):
    assert shutil.which("ffmpeg")
    capture = tmp_path / "captures"
    output = tmp_path / "result"
    capture.mkdir()
    output.mkdir()
    provider = "google_cloud"
    identity = effective_identity(provider, settings(provider))
    sample = capture / "google_cloud.wav"
    sample.write_bytes(pcm())
    raw = sample.read_bytes()
    fields = {"provider": provider, "model": identity["model"], "voice": identity["voice"],
              "language_code": "pt-BR", "configuration": identity, "text_sha256": voice_benchmark.TEXT_DIGEST,
              "audio_sha256": hashlib.sha256(raw).hexdigest()}
    sample.with_suffix(".wav.json").write_text(json.dumps(fields))
    record = write_capture_evidence(sample, identity)
    record["text_sha256"] = voice_benchmark.TEXT_DIGEST
    receipt = json.dumps(record).encode()
    sample.with_suffix(".wav.receipt.json").write_bytes(receipt)
    sample.with_suffix(".wav.origin.json").write_text(json.dumps({
        "receipt_sha256": hashlib.sha256(receipt).hexdigest(), "status": "verified_by_reviewer",
        "reviewer": "fixture",
    }))
    approved = {}
    library = tmp_path / "voices"
    pin_capture(library, sample, approved)
    monkeypatch.setattr(voices, "_load_provider_config", lambda _: {"capture_trust": {"receipts": approved}})
    accepted = []
    if limit == "bytes":
        monkeypatch.setattr(voice_benchmark, "MAX_BATCH_BYTES", len(raw) - 1)
    elif limit == "seconds":
        monkeypatch.setattr(voice_benchmark, "MAX_BATCH_SECONDS", 0.01)
    elif limit == "duplicate":
        accepted = [{"input_bytes": len(raw), "original_sha256": fields["audio_sha256"]}]
    if limit == "normal":
        report = voice_benchmark._read_capture(capture, provider, identity, output, accepted, voice_root=library)
        assert report["origin"]["status"] == "verified_external"
        with wave.open(str(output / "google_cloud.wav"), "rb") as wav:
            assert (wav.getnchannels(), wav.getframerate(), wav.getsampwidth()) == (1, 48000, 3)
    else:
        with pytest.raises(ValueError, match="duração|tamanho|duplicada"):
            voice_benchmark._read_capture(capture, provider, identity, output, accepted, voice_root=library)
        assert not list(output.iterdir())
    assert sample.read_bytes() == raw


def test_reconcile_cli_uses_local_evidence_and_reports_zero(cfg, tmp_path, capsys):
    from argparse import Namespace
    from vbp.cli import cmd_voice

    state = State(cfg.workspace / "estado.sqlite3")
    run, status, _ = state.plan_tts("ep", "fish", None, [("scene", "hash", 15)], 100,
                                    "RESERVED", None, model="s3-pro")
    assert status == "RESERVED"
    state.mark_tts_job(run, "scene", "RESERVED", "STARTED")
    state.finish_tts(run, "FAIL", "uncertain")
    evidence = tmp_path / "evidence.json"
    evidence.write_text(json.dumps({
        "run_id": run, "scene": "scene", "provider": "fish", "model": "s3-pro", "receipt_id": "rec-1",
        "effective_microusd": 0,
    }))
    assert cmd_voice(cfg, Namespace(action="reconcile", evidence=evidence)) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["effective_microusd"] == 0 and report["delta_microusd"] == -15
    assert report["evidence_sha256"] == hashlib.sha256(evidence.read_bytes()).hexdigest()
    evidence.write_text(evidence.read_text().replace("s3-pro", "drama-3"))
    assert cmd_voice(cfg, Namespace(action="reconcile", evidence=evidence)) == 1
