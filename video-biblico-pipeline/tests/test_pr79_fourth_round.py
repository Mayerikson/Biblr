"""Regression tests for the third PR #79 audit, with local synthetic fixtures."""
import base64
import hashlib
import json
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

from test_voice_multiprovider import pcm, pin_capture, settings, write_capture_evidence
from vbp import voice_benchmark, voices
from vbp.local_files import LocalDirectory
from vbp.state import State
from vbp.tts_providers import effective_identity

pytestmark = pytest.mark.usefixtures("voice_authority")


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _journal(tmp_path, profile_id, assets=None):
    folder = tmp_path / profile_id
    folder.mkdir()
    before = json.dumps({"id": profile_id}).encode()
    (folder / "ficha.json").write_bytes(before)
    after = json.dumps({"id": profile_id, "name": "fixture"})
    pending = folder / voices.CARD_TRANSACTION
    pending.write_text(json.dumps({"before": [_digest(before), None], "after": after, "assets": assets or {}}))
    return folder, pending, before, after.encode()


@pytest.mark.parametrize("name", ["referencia.wav", "referencia.txt"])
@pytest.mark.parametrize("present", [True, False])
def test_charon_bind_rejects_imported_asset_journal(tmp_path, name, present):
    sentinel = pcm() if name.endswith(".wav") else b"canonical transcript"
    assets = {name: {"before": _digest(sentinel) if present else None,
                     "after": base64.b64encode(b"foreign fixture").decode()}}
    folder, pending, before, _ = _journal(tmp_path, voices.CHARON_PROFILE, assets)
    target = folder / name
    if present:
        target.write_bytes(sentinel)
    journal_before = pending.read_bytes()
    with pytest.raises(ValueError, match="Charon"):
        voices.bind_provider_voice(tmp_path, voices.CHARON_PROFILE, "gemini", voice_name="Charon")
    assert target.exists() is present
    if present:
        assert target.read_bytes() == sentinel
    assert (folder / "ficha.json").read_bytes() == before
    assert pending.read_bytes() == journal_before


def _committed(path):
    state = State(path)
    run, status, _ = state.plan_tts("ep", "fish", None, [("scene", "old", 20)], 100,
                                    "RESERVED", None, model="s3-pro")
    assert status == "RESERVED"
    state.mark_tts_job(run, "scene", "RESERVED", "STARTED")
    state.mark_tts_job(run, "scene", "STARTED", "COMMITTED")
    return run


def _replan(path, key):
    return State(path).plan_tts("ep", "fish", None, [("scene", key, 20)], 100,
                                 "RESERVED", None, model="s3-pro")[1]


def test_recovered_commit_blocks_same_scene_with_a_new_hash(tmp_path):
    path = tmp_path / "state.sqlite3"
    run = _committed(path)
    assert State(path).recover_tts(run, "fixture")["status"] == "RECOVERY_REQUIRED"
    assert _replan(path, "different") == "BLOCKED"


def _benchmark_fixture(tmp_path, monkeypatch):
    configs = {
        "gemini": {"enabled": True, "model": "fixture", "voice_name": "fixture", "estimated_usd_per_1k_units": .1},
        "google_cloud": settings("google_cloud"),
    }
    library = tmp_path / "library"
    profile = library / voice_benchmark.PROFILE_ID
    profile.mkdir(parents=True)
    (profile / "ficha.json").write_text(json.dumps({
        "provider_overrides": {name: {"voice_name": cfg["voice_name"]} for name, cfg in configs.items()},
    }))
    captures = tmp_path / "captures"
    captures.mkdir()
    approved = {}
    monkeypatch.setattr(voices, "_load_provider_config", lambda _: {
        "providers": configs, "capture_trust": {"receipts": approved},
    })
    for provider, config in configs.items():
        file = captures / (provider + ".wav")
        # Distinct lengths avoid the benchmark's intentional duplicate check.
        raw = pcm()
        if provider == "google_cloud":
            raw = raw[:44] + b"\x01\x10" * ((len(raw) - 44) // 2)
        file.write_bytes(raw)
        identity = effective_identity(provider, config)
        file.with_suffix(".wav.json").write_text(json.dumps({
            "provider": provider, "model": identity["model"], "voice": identity["voice"],
            "language_code": "pt-BR", "configuration": identity,
            "text_sha256": voice_benchmark.TEXT_DIGEST, "audio_sha256": _digest(raw),
        }))
    first = captures / "gemini.wav"
    record = write_capture_evidence(first, effective_identity("gemini", configs["gemini"]))
    record["text_sha256"] = voice_benchmark.TEXT_DIGEST
    raw = json.dumps(record).encode()
    first.with_suffix(".wav.receipt.json").write_bytes(raw)
    first.with_suffix(".wav.origin.json").write_text(json.dumps({
        "status": "verified_by_reviewer", "reviewer": "fixture", "receipt_sha256": _digest(raw),
    }))
    pin_capture(library, first, approved)
    return library, captures, library / "capture-evidence" / "capture-ledger.sqlite3"


def test_corrupt_ledger_preserves_bytes_and_writes_partial_report(tmp_path, monkeypatch):
    library, captures, ledger = _benchmark_fixture(tmp_path, monkeypatch)
    original = b"not a sqlite database"
    ledger.write_bytes(original)
    report = voice_benchmark.benchmark(library, captures, tmp_path / "out")
    assert report["providers"]["gemini"]["status"] == "FAIL"
    assert report["providers"]["google_cloud"]["status"] == "PASS"
    assert report["completion"] == "PARTIAL"
    assert ledger.read_bytes() == original


def test_metadata_journal_replays_and_survives_restart_for_charon(tmp_path, monkeypatch):
    folder, pending, _, after = _journal(tmp_path, voices.CHARON_PROFILE)
    wav, transcript = folder / "referencia.wav", folder / "referencia.txt"
    wav.write_bytes(pcm())
    transcript.write_bytes(b"canonical transcript")
    journal = pending.read_bytes()
    original = LocalDirectory.replace

    def interrupt(directory, name, data):
        if name == "ficha.yaml":
            raise OSError("fixture interruption")
        return original(directory, name, data)

    with monkeypatch.context() as patch:
        patch.setattr(LocalDirectory, "replace", interrupt)
        with pytest.raises(OSError, match="fixture interruption"):
            voices.bind_provider_voice(tmp_path, voices.CHARON_PROFILE, "gemini", voice_name="Charon")
    assert (folder / "ficha.json").read_bytes() == after
    assert pending.read_bytes() == journal
    # A fresh process and lock complete the partial journal.
    resume = """
from pathlib import Path
import sys
from vbp.local_files import pinned_directory
from vbp.voices import _recover_voice_cards
with pinned_directory(Path(sys.argv[1])) as directory, directory.lock(".fichas.lock"):
    _recover_voice_cards(directory)
"""
    subprocess.run([sys.executable, "-B", "-c", resume, str(folder)], check=True)
    assert not pending.exists()
    # A restored identical journal can also be replayed without changing audio.
    pending.write_bytes(journal)
    subprocess.run([sys.executable, "-B", "-c", resume, str(folder)], check=True)
    assert not pending.exists()
    assert (folder / "ficha.json").read_bytes() == (folder / "ficha.yaml").read_bytes()
    assert wav.read_bytes() == pcm() and transcript.read_bytes() == b"canonical transcript"


@pytest.mark.parametrize("failure", ["foreign-profile", "foreign-reference", "absent-reference", "initialization"])
def test_incompatible_charon_journal_is_preserved(tmp_path, monkeypatch, failure):
    folder, pending, before, _ = _journal(tmp_path, voices.CHARON_PROFILE)
    data = json.loads(pending.read_text())
    card = json.loads(data["after"])
    if failure == "foreign-profile":
        card["id"] = "other-profile"
    elif failure == "foreign-reference":
        card["reference_audio"] = "shadow.wav"
    elif failure == "absent-reference":
        card["reference_audio"] = "referencia.wav"
        card["reference_sha256"] = voices.CHARON_REFERENCE_SHA256
    else:
        data["assets"] = {"referencia.txt": {"before": None, "after": "ZmFrZQ=="}}
    data["after"] = json.dumps(card)
    saved = json.dumps(data).encode()
    pending.write_bytes(saved)
    with pytest.raises(ValueError):
        if failure == "initialization":
            # The Charon profile may be provisioned separately from the normal list.
            monkeypatch.setattr(voices, "PROFILES", [(voices.CHARON_PROFILE, "Charon", "", "", "")])
            voices.init_voice_library(tmp_path)
        else:
            voices.bind_provider_voice(tmp_path, voices.CHARON_PROFILE, "gemini", voice_name="Charon")
    assert pending.read_bytes() == saved
    assert (folder / "ficha.json").read_bytes() == before
    assert not (folder / "referencia.wav").exists()
    assert not (folder / "referencia.txt").exists()


def test_reconciled_commit_still_cannot_be_dispatched_again(tmp_path):
    path = tmp_path / "state.sqlite3"
    run = _committed(path)
    State(path).recover_tts(run, "fixture")
    args = (run, "scene", "fish", "s3-pro", "provider-receipt", 21, "a" * 64)
    assert State(path).reconcile_tts(*args) == State(path).reconcile_tts(*args)
    with pytest.raises(ValueError, match="outro comprovante"):
        State(path).reconcile_tts(run, "scene", "fish", "s3-pro", "provider-receipt", 22, "a" * 64)
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(lambda key: _replan(path, key), ("old", "another"))) == ["BLOCKED", "BLOCKED"]
    with State(path).conn() as conn:
        assert conn.execute("SELECT COUNT(*) FROM tts_jobs").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM tts_receipts").fetchone()[0] == 1
        assert conn.execute("SELECT status FROM tts_runs WHERE id = ?", (run,)).fetchone()[0] == "RECOVERED"


def test_normal_completed_run_requires_matching_previous_artifact(tmp_path):
    path = tmp_path / "state.sqlite3"
    run = _committed(path)
    State(path).finish_tts(run, "PASS", None)
    assert _replan(path, "changed") == "BLOCKED"
    state = State(path)
    costs = [("scene", "changed", 20)]
    for previous in ("stale", "changed"):
        assert state.plan_tts("ep", "fish", None, costs, 100, "DRY_RUN", None,
                              completed_artifacts={"scene": previous})[1] == "BLOCKED"
    assert state.plan_tts("ep", "fish", None, costs, 100, "DRY_RUN", None,
                          completed_artifacts={"scene": "old"})[1] == "DRY_RUN"
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: State(path).plan_tts(
            "ep", "fish", None, costs, 100, "RESERVED", None,
            completed_artifacts={"scene": "old"},
        )[1], range(2)))
    assert sorted(outcomes) == ["BLOCKED", "RESERVED"]


@pytest.mark.parametrize("problem", ["wrong-schema", "damaged-index", "access"])
def test_ledger_failure_modes_are_isolated(tmp_path, monkeypatch, problem):
    import vbp.voice_capture as capture_module

    library, captures, ledger = _benchmark_fixture(tmp_path, monkeypatch)
    if problem == "access":
        State(ledger)

        def unavailable(_):
            raise PermissionError("fixture")

        monkeypatch.setattr(capture_module, "_validate_capture_ledger", unavailable)
    elif problem == "wrong-schema":
        ledger.rename(tmp_path / "original-fixture-ledger.sqlite3")
        with sqlite3.connect(ledger) as conn:
            conn.execute("CREATE TABLE unrelated (a TEXT)")
    else:
        State(ledger)
        with sqlite3.connect(ledger) as conn:
            index_page = conn.execute("SELECT rootpage FROM sqlite_master WHERE "
                                      "name = 'sqlite_autoindex_voice_capture_evidence_2'").fetchone()[0]
            page_size = conn.execute("PRAGMA page_size").fetchone()[0]
        with ledger.open("r+b") as stream:
            stream.seek((index_page - 1) * page_size)
            stream.write(bytes(32))
    original = ledger.read_bytes()
    for name in ("out-one", "out-two"):
        report = voice_benchmark.benchmark(library, captures, tmp_path / name)
        assert report["providers"]["gemini"]["error_code"] == "CAPTURE_LEDGER"
        assert report["rejected"] == ["gemini"]
        assert report["processed"] == ["google_cloud"]
        assert ledger.read_bytes() == original


def test_intact_ledger_reexecutes_without_duplicate_rows(tmp_path, monkeypatch):
    library, captures, ledger = _benchmark_fixture(tmp_path, monkeypatch)
    for name in ("out-one", "out-two"):
        report = voice_benchmark.benchmark(library, captures, tmp_path / name)
        assert report["providers"]["gemini"]["origin"]["status"] == "verified_external"
    with State(ledger).conn() as conn:
        assert conn.execute("SELECT COUNT(*) FROM voice_capture_evidence").fetchone()[0] == 1


def test_normal_revision_with_damaged_previous_audio_cannot_reserve(tmp_path, cfg, monkeypatch):
    from vbp import media
    from vbp.obs import StageResult

    cfg["narracao"].update(provedor="elevenlabs", voice_profile="fixture", max_cost_usd=.50)
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *_: {
        "settings": {"model": "fixture"}, "voice_id": "fixture", "api_key": "fixture",
        "reference_sha256": "a" * 64,
    })
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda *_: .01)
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    monkeypatch.setattr(media, "probe_duration", lambda _: 1)
    calls = []

    def fake_dispatch(text, _):
        calls.append(text)
        return b"fixture audio", "audio/mpeg"

    monkeypatch.setattr(voices, "synthesize_selected_voice", fake_dispatch)
    episode = tmp_path / "ep"
    assert media.make_narration({"cenas": [{"id": 1, "texto": "Antes."}]}, episode, cfg, True)["geradas"] == 1
    (episode / "audio" / "cena_001.mp3").write_bytes(b"damaged fixture")
    with pytest.raises(StageResult, match="sem artefato anterior verificável"):
        media.make_narration({"cenas": [{"id": 1, "texto": "Depois."}]}, episode, cfg, True)
    assert calls == ["Antes."]
