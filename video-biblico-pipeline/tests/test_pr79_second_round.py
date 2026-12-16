"""Offline regressions for the five findings of the second PR #79 review."""
from datetime import date
from hashlib import sha256
import json
import sqlite3

import pytest

from test_voice_multiprovider import pcm, pin_capture, settings, tariff, write_capture_evidence
from vbp import media, voice_benchmark, voices
from vbp.local_files import LocalDirectory, lock_episode
from vbp.obs import StageResult
from vbp.state import State
from vbp.tts_providers import effective_identity
from vbp.voice_capture import capture_origin, trusted_capture


pytestmark = pytest.mark.usefixtures("fish_quote_clock", "voice_authority")



def fish(rate=.05):
    return dict(settings("fish"), model="drama-3", tariffs={"drama-3": tariff(rate)})


@pytest.mark.parametrize("edits,day,problem", [
    ({"estimated_usd_per_1k_units": .015}, date(2026, 12, 11), "inferior"),
    ({"pricing_version": "anterior"}, date(2026, 12, 11), "versão"),
    ({"source": "https://unknown.invalid/prices"}, date(2026, 12, 11), "origem"),
    ({"pricing_valid_before": None}, date(2026, 12, 11), "vigente"),
    ({"pricing_valid_before": "2099-01-01"}, date(2027, 1, 1), "expirada"),
    ({}, date(2026, 12, 10), "vigência"),
])
def test_fish_rejects_stale_untrusted_or_out_of_window_authorization(edits, day, problem):
    config = fish()
    config["tariffs"]["drama-3"].update(edits)
    config["tariffs"]["s3-pro"] = tariff(.015)
    with pytest.raises(ValueError, match=problem):
        voices.fish_tariff(config, today=day)


def test_fish_quote_has_immutable_version_window_and_source():
    quote = voices.fish_tariff(fish(), today=date(2026, 12, 31))
    assert (quote["model"], quote["version"], quote["valid_before"]) == (
        "drama-3", voices.FISH_PRICE_VERSION, "2027-01-01")
    assert quote["source"] == voices.FISH_PRICE_SOURCE
    assert quote["estimated_usd_per_1k_units"] == .05


def test_fish_table_changed_between_plan_and_reservation(cfg, monkeypatch):
    from contextlib import nullcontext

    config = fish()
    fresh = fish(.06)
    prepared = {"provider": "fish", "settings": config, "reference_id": "authorized-id",
                "reference_sha256": "a" * 64, "api_key": "fixture"}
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *_: prepared)
    monkeypatch.setattr(voices, "current_voice", lambda ctx: nullcontext(dict(ctx, settings=fresh)))
    monkeypatch.setattr(voices, "synthesize_selected_voice", lambda *_: pytest.fail("nenhum despacho"))
    cfg["narracao"].update(provedor="fish", voice_profile="m-documentario-45")
    with pytest.raises(StageResult, match="tarifa Fish mudou"):
        media.make_narration({"cenas": [{"id": 1, "texto": "texto"}]},
                             cfg.workspace / "episodios" / "ep", cfg, True)
    with State(cfg.workspace / "estado.sqlite3").conn() as conn:
        assert conn.execute("SELECT COUNT(*) FROM tts_runs").fetchone()[0] == 0


def test_capture_registry_persists_immutable_identity(tmp_path):
    sample = tmp_path / "sample.wav"
    library = tmp_path / "library"
    identity = effective_identity("fish", settings("fish"))
    approved = {}

    def material(content, capture_id):
        sample.write_bytes(content)
        write_capture_evidence(sample, identity, capture_id=capture_id)
        receipt = sample.with_suffix(".wav.receipt.json").read_bytes()
        local = sample.with_suffix(".wav.origin.json").read_bytes()
        audio = sha256(content).hexdigest()
        origin = capture_origin(local, receipt, audio, identity)
        assert origin["status"] == "ATTESTED_LOCAL"
        return origin["receipt_sha256"], capture_id, audio, identity

    first = material(pcm(), "exec-1")
    with pytest.raises(ValueError, match="externo não aprovado"):
        trusted_capture(library, approved, *first)
    pin = pin_capture(library, sample, approved)
    assert trusted_capture(library, approved, *first)["status"] == "verified_external"
    assert trusted_capture(library, approved, *first)["external_sha256"] == pin
    second = material(pcm() + b"other", "exec-1")
    pin_capture(library, sample, approved)
    with pytest.raises(ValueError, match="já vinculado"):
        trusted_capture(library, approved, *second)
    same_bytes = material(pcm(), "exec-2")
    pin_capture(library, sample, approved)
    with pytest.raises(ValueError, match="já vinculado"):
        trusted_capture(library, approved, *same_bytes)
    record = library / "capture-evidence" / (pin + ".json")
    record.write_bytes(record.read_bytes() + b" ")
    with pytest.raises(ValueError, match="SHA-256 divergente"):
        trusted_capture(library, approved, *first)
    with State(library / "capture-evidence" / "capture-ledger.sqlite3").conn() as conn:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute("DELETE FROM voice_capture_evidence")


@pytest.fixture
def prepared_voice(tmp_path, monkeypatch):
    root = tmp_path / "voices"
    profile_id = voices.DOCUMENTARY_PROFILE
    profile_dir = root / profile_id
    profile_dir.mkdir(parents=True)
    reference = profile_dir / "referencia.wav"
    reference.write_bytes(pcm())
    digest = sha256(pcm()).hexdigest()
    config = {"enabled": True, "voice_id": "fixture-A", "model": "model-A"}
    monkeypatch.setattr(voices, "_load_provider_config", lambda _: {"providers": {"elevenlabs": config}})
    binding = effective_identity("elevenlabs", config)
    common = {"reference_sha256": digest, "binding": binding, "reviewer": "fixture"}
    card = {
        "winner": "elevenlabs", "reference_audio": reference.name, "reference_sha256": digest,
        "rights": dict(common, confirmed=True, evidence="fixture"),
        "audits": {"elevenlabs": dict(common, naturalness_ptbr=4, emotion=4, style_match=4, audio_cleanliness=4)},
        "sample_text": "fixture",
    }
    (profile_dir / "ficha.json").write_text(json.dumps(card))
    return root, profile_id, reference, config


@pytest.mark.parametrize("change", ["voice", "model", "rights", "reference", "version", "rollback"])
def test_prepared_context_cannot_dispatch_after_invalidation(prepared_voice, monkeypatch, change):
    root, profile_id, reference, config = prepared_voice
    context = voices.prepare_selected_voice(root, profile_id, "elevenlabs")
    monkeypatch.setattr(voices, "_dispatch_voice", lambda *_: pytest.fail("contexto antigo foi despachado"))
    if change == "voice":
        voices.bind_provider_voice(root, profile_id, "elevenlabs", voice_id="fixture-B")
    elif change == "model":
        config["model"] = "model-B"
    elif change == "reference":
        reference.write_bytes(pcm() + b"changed")
    elif change == "version":
        context["profile_version"] = "outdated"
    else:
        card = voices._profile(root, profile_id)
        with voices._edit_voice_profile(root, profile_id) as (profile, _):
            profile["rights"]["confirmed"] = False
        if change == "rollback":
            with voices._edit_voice_profile(root, profile_id) as (profile, _):
                profile.update(card)
    with pytest.raises(voices.TTSProductionBlocked, match="invalidado"):
        voices.synthesize_selected_voice("fixture", context)


def test_current_context_dispatch_is_locked_and_reloaded(prepared_voice, monkeypatch):
    root, profile_id, _, _ = prepared_voice
    context = voices.prepare_selected_voice(root, profile_id, "elevenlabs")

    def inspect_dispatch(text, fresh):
        assert fresh["profile_version"] == context["profile_version"]
        assert text == "fixture"
        from vbp.local_files import pinned_directory
        with pinned_directory(root / profile_id) as directory:
            with pytest.raises(OSError), directory.lock(".fichas.lock", wait=False):
                pytest.fail("ficha estava desbloqueada")
        return b"fixture", "audio/mpeg"

    monkeypatch.setattr(voices, "_dispatch_voice", inspect_dispatch)
    assert voices.synthesize_selected_voice("fixture", context) == (b"fixture", "audio/mpeg")


def test_reference_and_cards_recover_after_interrupted_selection(prepared_voice, monkeypatch):
    root, profile_id, reference, _ = prepared_voice
    samples = reference.parent / "amostras"
    samples.mkdir()
    sample = samples / "elevenlabs.wav"
    sample.write_bytes(pcm() + b"fixture")
    voices.score_sample(root, profile_id, "elevenlabs", naturalness=4, emotion=4, style_match=4,
                        cleanliness=4, reviewer="fixture")
    replace = LocalDirectory.replace

    def interrupt(directory, name, data):
        if name == "ficha.json":
            raise KeyboardInterrupt()
        replace(directory, name, data)

    with monkeypatch.context() as patch:
        patch.setattr(LocalDirectory, "replace", interrupt)
        with pytest.raises(KeyboardInterrupt):
            voices.select_reference(root, profile_id, "elevenlabs", "", "fixture")
    with pytest.raises(ValueError, match="interrompida"):
        voices._profile(root, profile_id)
    with voices._edit_voice_profile(root, profile_id) as (card, _):
        assert card["reference_sha256"] == sha256(reference.read_bytes()).hexdigest()
        assert card["rights"]["confirmed"] is False


@pytest.mark.parametrize("value", [10**400, float("nan"), float("inf"), -1, True, "99", 300_001])
def test_benchmark_rejects_invalid_metric_without_conversion(value):
    with pytest.raises(ValueError, match="latency_ms"):
        voice_benchmark._metric(value, "latency_ms")


def test_benchmark_preserves_valid_rows_after_bad_metric(tmp_path, monkeypatch):
    library = tmp_path / "voices"
    profile = library / voices.DOCUMENTARY_PROFILE
    profile.mkdir(parents=True)
    capture = tmp_path / "capture"
    capture.mkdir()
    settings_by_name = {
        "gemini": {"model": "fixture-gemini", "voice_name": "fixture", "enabled": True,
                   "estimated_usd_per_1k_units": .1},
        "google_cloud": settings("google_cloud"),
    }
    (profile / "ficha.json").write_text(json.dumps({
        "provider_overrides": {key: {"voice_name": conf["voice_name"]} for key, conf in settings_by_name.items()},
    }))
    monkeypatch.setattr(voices, "_load_provider_config", lambda _: {"providers": settings_by_name})
    for provider, conf in settings_by_name.items():
        wav = capture / (provider + ".wav")
        wav.write_bytes(pcm())
        identity = effective_identity(provider, conf)
        wav.with_suffix(".wav.json").write_text(json.dumps({
            "provider": provider, "model": identity["model"], "voice": identity["voice"],
            "language_code": "pt-BR", "configuration": identity, "text_sha256": voice_benchmark.TEXT_DIGEST,
            "audio_sha256": sha256(pcm()).hexdigest(), "latency_ms": 10**400 if provider == "gemini" else None,
        }))
    result = voice_benchmark.benchmark(library, capture, tmp_path / "result")
    assert result["providers"]["gemini"]["status"] == "FAIL"
    assert result["providers"]["google_cloud"]["status"] == "PASS"
    assert result["providers"]["google_cloud"]["latency_ms"] is None


@pytest.mark.parametrize("started", [False, True])
def test_recovery_reopens_abandoned_reservation_and_keeps_uncertain_cost(tmp_path, started):
    db = tmp_path / "state.sqlite"
    state = State(db)
    quote = voices.fish_tariff(fish(), today=date(2026, 12, 11))
    run, status, _ = state.plan_tts("ep", "fish", None, [("cena_001", "input", 25)], 100,
                                    "RESERVED", None, model="drama-3", tariff=quote)
    assert status == "RESERVED"
    if started:
        state.mark_tts_job(run, "cena_001", "RESERVED", "STARTED")
    with lock_episode(tmp_path, "ep"):
        with pytest.raises(OSError):
            State(db).recover_tts(run, "fixture")
    recovered = State(db)
    expected = "RECOVERY_REQUIRED" if started else "RECOVERED"
    assert recovered.recover_tts(run, "fixture")["status"] == expected
    assert State(db).recover_tts(run, "fixture")["status"] == expected
    with recovered.conn() as conn:
        assert json.loads(conn.execute("SELECT quote FROM tts_run_tariffs").fetchone()[0]) == quote
        assert conn.execute("SELECT COUNT(*) FROM tts_transitions WHERE status = ?", (expected,)).fetchone()[0] == 1
    if started:
        assert recovered.plan_tts("ep", "fish", None, [("cena_001", "new", 25)], 100,
                                  "RESERVED", None)[1] == "BLOCKED"
        args = (run, "cena_001", "fish", "drama-3", "fixture-1", 35, "a"*64)
        assert recovered.reconcile_tts(*args) == State(db).reconcile_tts(*args)
        assert State(db).recover_tts(run, "fixture")["status"] == "RECOVERED"
        with recovered.conn() as conn:
            assert conn.execute("SELECT COUNT(*) FROM tts_receipts").fetchone()[0] == 1
    else:
        assert recovered.plan_tts("ep", "fish", None, [("cena_001", "input", 25)], 100,
                                  "RESERVED", None)[1] == "RESERVED"


def test_receipt_insert_and_recovery_transition_share_transaction(tmp_path):
    state = State(tmp_path / "state.sqlite")
    run, _, _ = state.plan_tts("ep", "fish", None, [("scene", "input", 25)], 100,
                               "RESERVED", None, model="drama-3")
    state.mark_tts_job(run, "scene", "RESERVED", "STARTED")
    state.recover_tts(run, "fixture")
    with state.conn() as conn:
        conn.executescript("""
            CREATE TRIGGER abort_confirmation BEFORE UPDATE OF status ON tts_runs
            WHEN NEW.status = 'RECOVERED' BEGIN SELECT RAISE(ABORT, 'fixture interruption'); END;
        """)
    args = (run, "scene", "fish", "drama-3", "fixture", 25, "a"*64)
    with pytest.raises(sqlite3.IntegrityError, match="fixture interruption"):
        state.reconcile_tts(*args)
    with state.conn() as conn:
        assert conn.execute("SELECT COUNT(*) FROM tts_receipts").fetchone()[0] == 0
        conn.execute("DROP TRIGGER abort_confirmation")
    assert state.reconcile_tts(*args)["effective_microusd"] == 25


def test_fish_revalidates_after_opening_transaction(tmp_path, monkeypatch):
    state = State(tmp_path / "state.sqlite")
    config = fish()
    context = {"settings": config, "config_revision": voices._provider_config_revision()}
    quote = voices.fish_tariff(config)
    monkeypatch.setattr(voices, "_fish_today", lambda: date(2027, 1, 1))
    with pytest.raises(ValueError, match="expirada"):
        state.plan_tts("ep", "fish", None, [("scene", "input", 25)], 100, "RESERVED", None,
                       model="drama-3", tariff=quote,
                       validate_tariff=lambda: voices.confirm_fish_tariff(context, quote))
    with state.conn() as conn:
        assert conn.execute("SELECT COUNT(*) FROM tts_runs").fetchone()[0] == 0


def test_context_stays_invalid_after_config_file_rollback(prepared_voice, tmp_path, monkeypatch):
    root, profile_id, _, _ = prepared_voice
    monkeypatch.setattr(voices, "ROOT", tmp_path)
    config = tmp_path / "config" / "voices.toml"
    config.parent.mkdir()
    original = '[providers.elevenlabs]\nenabled=true\nvoice_id="fixture-A"\nmodel="model-A"\n'
    config.write_text(original)
    prepared = voices.prepare_selected_voice(root, profile_id, "elevenlabs")
    modified = config.with_suffix(".new")
    modified.write_text(original.replace("model-A", "model-B"))
    modified.replace(config)
    config.write_text(original)
    monkeypatch.setattr(voices, "_dispatch_voice", lambda *_: pytest.fail("contexto anterior reutilizado"))
    with pytest.raises(voices.TTSProductionBlocked, match="contexto de voz invalidado"):
        voices.synthesize_selected_voice("fixture", prepared)


def test_invalid_external_metadata_cannot_validate_even_with_pin(tmp_path):
    sample = tmp_path / "fixture.wav"
    sample.write_bytes(pcm())
    identity = effective_identity("google_cloud", settings("google_cloud"))
    write_capture_evidence(sample, identity)
    pins = {}
    pin_capture(tmp_path, sample, pins)
    local_hash, external_hash = next(iter(pins.items()))
    external = tmp_path / "capture-evidence" / (external_hash + ".json")
    data = json.loads(external.read_text())
    data["identity"]["voice"] = "pt-BR-Chirp3-HD-Kore"
    raw = json.dumps(data).encode()
    altered = sha256(raw).hexdigest()
    external.with_name(altered + ".json").write_bytes(raw)
    pins[local_hash] = altered
    with pytest.raises(ValueError, match="não corresponde à execução"):
        trusted_capture(tmp_path, pins, local_hash, "fixture-request", sha256(pcm()).hexdigest(), identity)
