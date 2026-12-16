"""Offline regressions for the final PR #79 audit."""
import hashlib
import json

import pytest

from test_charon_homologation import original, pin_charon_approval
from test_voice_multiprovider import pcm, pin_capture, settings, write_capture_evidence
from vbp import voices
from vbp.tts_providers import effective_identity
from vbp.voice_capture import CAPTURE_AUTHORITY, manage_capture_ledger, trusted_capture

pytestmark = pytest.mark.usefixtures("voice_authority")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def capture(root, pins, content, capture_id):
    sample = root / "fixture.wav"
    sample.write_bytes(content)
    identity = effective_identity("fish", settings("fish"))
    write_capture_evidence(sample, identity, capture_id=capture_id)
    pin_capture(root, sample, pins)
    receipt = sample.with_suffix(".wav.receipt.json").read_bytes()
    return digest(receipt), capture_id, digest(content), identity


def test_missing_ledger_does_not_accept_conflicting_capture(tmp_path):
    pins = {}
    first = capture(tmp_path, pins, pcm(), "existing-id")
    other = capture(tmp_path, pins, pcm() + b"other", "existing-id")
    assert trusted_capture(tmp_path, pins, *first)["status"] == "verified_external"
    ledger = tmp_path / "capture-evidence" / "capture-ledger.sqlite3"
    backup = tmp_path / "backup.sqlite3"
    ledger.rename(backup)
    with pytest.raises(ValueError, match="ledger"):
        trusted_capture(tmp_path, pins, *other)
    assert backup.exists() and not ledger.exists()


@pytest.mark.parametrize("inline_approval", [False, True])
def test_imported_charon_journal_cannot_promote_rights(original, inline_approval):
    root, folder, profile, _ = original
    before = [(folder / name).read_bytes() for name in voices.CARD_NAMES]
    assets = [(folder / name).read_bytes() for name in ("referencia.wav", "referencia.txt")]
    profile["rights"] = {"confirmed": True, "status": "verified", "reviewer": "fixture", "evidence": "claimed"}
    if inline_approval:
        profile["charon_authorization"] = {"approved": True, "reviewer": "fixture"}
    journal = folder / voices.CARD_TRANSACTION
    journal.write_text(json.dumps({"before": list(map(digest, before)), "after": json.dumps(profile)}))
    saved = journal.read_bytes()
    with pytest.raises(ValueError, match="direitos"):
        voices.bind_provider_voice(root, folder.name, "gemini", voice_name="Charon")
    assert [ (folder / name).read_bytes() for name in voices.CARD_NAMES] == before
    assert [ (folder / name).read_bytes() for name in ("referencia.wav", "referencia.txt")] == assets
    assert journal.read_bytes() == saved



def test_capture_restoration_checks_full_history_and_records_recovery(tmp_path):
    from shutil import copy2

    pins = {}
    first = capture(tmp_path, pins, pcm(), "historical-id")
    second = capture(tmp_path, pins, pcm() + b"distinct", "second-id")
    conflicting = capture(tmp_path, pins, pcm() + b"distinct", "alternative-id")
    assert trusted_capture(tmp_path, pins, *first)["status"] == "verified_external"
    ledger = tmp_path / "capture-evidence" / "capture-ledger.sqlite3"
    stale = tmp_path / "stale.sqlite3"
    copy2(ledger, stale)
    for item in (second, second):
        assert trusted_capture(tmp_path, pins, *item)["status"] == "verified_external"
    fresh = tmp_path / "fresh.sqlite3"
    ledger.rename(fresh)
    copy2(stale, ledger)
    with pytest.raises(ValueError, match="histórico do ledger divergente"):
        trusted_capture(tmp_path, pins, *first)
    with pytest.raises(ValueError, match="histórico divergente"):
        manage_capture_ledger(tmp_path, "verify-restored", "fixture", "stale backup")
    ledger.rename(tmp_path / "rejected-backup.sqlite3")
    copy2(fresh, ledger)
    with pytest.raises(ValueError, match="bloqueado"):
        trusted_capture(tmp_path, pins, *second)
    assert manage_capture_ledger(tmp_path, "verify-restored", "fixture", "complete backup")["status"] == "PASS"
    assert trusted_capture(tmp_path, pins, *second)["status"] == "verified_external"
    with pytest.raises(ValueError, match="já vinculado"):
        trusted_capture(tmp_path, pins, *conflicting)
    marker = json.loads((tmp_path / CAPTURE_AUTHORITY).read_bytes())
    assert [e["action"] for e in marker["events"]] == ["initialize", "verify-restored"]


def test_capture_with_no_authority_cannot_infer_fresh_installation(tmp_path):
    pins = {}
    item = capture(tmp_path, pins, pcm(), "existing-id")
    (tmp_path / CAPTURE_AUTHORITY).rename(tmp_path / "authority-backup.json")
    ledger = tmp_path / "capture-evidence" / "capture-ledger.sqlite3"
    ledger.rename(tmp_path / "ledger-backup.sqlite3")
    with pytest.raises(ValueError, match="sem autoridade"):
        trusted_capture(tmp_path, pins, *item)
    with pytest.raises(ValueError, match="ledger já provisionado"):
        manage_capture_ledger(tmp_path, "initialize", "fixture", "ambiguous import")
    with pytest.raises(ValueError, match="não aprovado"):
        trusted_capture(tmp_path, {}, *item)
    assert not ledger.exists()


@pytest.fixture
def reviewed_charon(original, tmp_path, monkeypatch):
    root, folder, profile, save = original
    original_ref = (folder / "referencia.wav").read_bytes()
    profile["rights"] = {"confirmed": True, "status": "verified", "reviewer": "teste", "evidence": "fixture"}
    save()
    config = {"providers": {"gemini": {"enabled": True, "model": voices.CHARON_MODEL, "voice_name": "Charon"}}}
    monkeypatch.setattr(voices, "ROOT", tmp_path)
    monkeypatch.setattr(voices, "_load_provider_config", lambda _: config)
    return root, folder, profile, save, config, original_ref


@pytest.mark.parametrize("changes", [
    {"voice": "Kore"}, {"model": "different-model"}, {"purpose": "benchmark"},
    {"reference_sha256": "0" * 64}, {"reviewer": "different-reviewer"},
    {"approved_at": "2098-01-01T00:00:00+00:00"},
    {"expires_at": "2001-01-01T00:00:00+00:00"},
])
def test_charon_rejects_incompatible_human_approval(reviewed_charon, tmp_path, changes):
    root, folder, profile, _, config, reference = reviewed_charon
    config["charon_authorization"] = pin_charon_approval(tmp_path, profile, **changes)
    with pytest.raises(ValueError, match="aprovação"):
        voices.prepare_selected_voice(root, voices.CHARON_PROFILE, "gemini")
    assert (folder / "referencia.wav").read_bytes() == reference


def test_charon_requires_verifiable_evidence_and_content_scope(reviewed_charon, tmp_path, voice_authority):
    root, folder, profile, _, config, reference = reviewed_charon
    with pytest.raises(ValueError, match="sem aprovação"):
        voices.prepare_selected_voice(root, voices.CHARON_PROFILE, "gemini")
    config["charon_authorization"] = pin_charon_approval(tmp_path, profile, "conteúdo permitido")
    context = voices.prepare_selected_voice(root, voices.CHARON_PROFILE, "gemini")
    calls = []
    def transport(request):
        calls.append(request.text)
        return b"synthetic", "audio/wav"
    voice_authority.transport = transport
    with pytest.raises(voices.TTSProductionBlocked, match="fora do escopo"):
        voices.synthesize_selected_voice("outro conteúdo", context)
    voices.synthesize_selected_voice("conteúdo permitido", context)
    assert calls == ["conteúdo permitido"]
    evidence = next((tmp_path / "config" / "charon-authorizations").glob("*.evidence"))
    evidence.write_bytes(b"altered")
    with pytest.raises(voices.TTSProductionBlocked, match="evidência"):
        voices.synthesize_selected_voice("conteúdo permitido", context)
    assert (folder / "referencia.wav").read_bytes() == reference


@pytest.mark.parametrize("invalidation", ["rights", "pin", "reference"])
def test_charon_rechecks_current_authority_at_dispatch(reviewed_charon, tmp_path, monkeypatch, invalidation):
    root, folder, profile, save, config, _ = reviewed_charon
    config["charon_authorization"] = pin_charon_approval(tmp_path, profile)
    context = voices.prepare_selected_voice(root, voices.CHARON_PROFILE, "gemini")
    if invalidation == "rights":
        profile["rights"]["confirmed"] = False
        save()
    elif invalidation == "pin":
        config["charon_authorization"]["status"] = "revoked"
    else:
        (folder / "referencia.wav").write_bytes(b"synthetic replacement")
    monkeypatch.setattr(voices, "_dispatch_voice", lambda *_: pytest.fail("invalid context dispatched"))
    with pytest.raises(voices.TTSProductionBlocked):
        voices.synthesize_selected_voice("teste", context)
