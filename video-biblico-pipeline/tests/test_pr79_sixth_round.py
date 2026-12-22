"""Rollback regressions with an independent synthetic monotonic authority."""
from concurrent.futures import ThreadPoolExecutor
from shutil import copy2, copytree
from threading import Barrier

import pytest

from test_charon_homologation import original, pin_charon_approval
from test_pr79_fifth_round import capture
from test_voice_multiprovider import pcm
from vbp import voice_authority as authority, voice_capture as ledger, voices


pytestmark = pytest.mark.usefixtures("voice_authority")


def _snapshot_files(root):
    return root / "capture-evidence" / ledger.CAPTURE_LEDGER, root / ledger.CAPTURE_AUTHORITY


@pytest.mark.parametrize("restored", [(True, False), (False, True), (True, True)])
def test_old_capture_backup_cannot_restore_conflicting_identity(tmp_path, voice_authority, restored):
    pins = {}
    first = capture(tmp_path, pins, pcm(), "seed")
    latest = capture(tmp_path, pins, pcm() + b"latest", "shared")
    alternate = capture(tmp_path, pins, pcm() + b"alternate", "shared")
    ledger.trusted_capture(tmp_path, pins, *first)
    paths = _snapshot_files(tmp_path)
    old = [path.read_bytes() for path in paths]
    ledger.trusted_capture(tmp_path, pins, *latest)
    latest_files = [path.read_bytes() for path in paths]
    for restore, path, raw in zip(restored, paths, old):
        if restore:
            path.write_bytes(raw)
    with pytest.raises(ledger.CaptureLedgerError, match="divergente"):
        ledger.trusted_capture(tmp_path, pins, *alternate)
    if restored[0]:
        with pytest.raises(ledger.CaptureLedgerError, match="divergente"):
            ledger.manage_capture_ledger(tmp_path, "verify-restored", "fixture", "old backup")
    for path, raw in zip(paths, latest_files):
        path.write_bytes(raw)
    ledger.manage_capture_ledger(tmp_path, "verify-restored", "fixture", "current backup")
    with pytest.raises(ValueError, match="já vinculado"):
        ledger.trusted_capture(tmp_path, pins, *alternate)
    snapshot = voice_authority.snapshot(authority.CAPTURE_STREAM)
    assert snapshot.events[-1].kind == "verify-restored"
    assert any(event.kind == "restore-attempt" for event in snapshot.events)


@pytest.mark.parametrize("fault", ["timeout", "truncated", "regressive"])
def test_capture_refuses_unavailable_or_incomplete_authority(tmp_path, voice_authority, monkeypatch, fault):
    pins = {}
    item = capture(tmp_path, pins, pcm(), "capture")
    ledger.trusted_capture(tmp_path, pins, *item)
    snapshot = voice_authority.snapshot(authority.CAPTURE_STREAM)

    def broken(_):
        if fault == "timeout":
            raise TimeoutError
        if fault == "truncated":
            return authority.Snapshot(snapshot.head, snapshot.events[:-1])
        return authority.Snapshot(snapshot.head, tuple(reversed(snapshot.events)))

    monkeypatch.setattr(voice_authority, "snapshot", broken)
    with pytest.raises(ledger.CaptureLedgerError, match="autoridade"):
        ledger.trusted_capture(tmp_path, pins, *item)


def test_capture_recovers_after_checkpoint_was_anchored_but_not_saved(tmp_path, monkeypatch):
    pins = {}
    item = capture(tmp_path, pins, pcm(), "new")
    with monkeypatch.context() as patch:
        def unavailable(*_):
            raise OSError("fixture crash before replacing local marker")
        patch.setattr(ledger, "_save_authority", unavailable)
        with pytest.raises(ledger.CaptureLedgerError):
            ledger.trusted_capture(tmp_path, pins, *item)
    with pytest.raises(ledger.CaptureLedgerError, match="divergente"):
        ledger.trusted_capture(tmp_path, pins, *item)
    assert ledger.manage_capture_ledger(tmp_path, "verify-restored", "fixture", "anchored SQLite")["status"] == "PASS"
    assert ledger.trusted_capture(tmp_path, pins, *item)["status"] == "verified_external"


def test_concurrent_restored_clients_cannot_both_anchor_conflicting_ids(tmp_path, voice_authority, monkeypatch):
    root = tmp_path / "active"
    root.mkdir()
    pins = {}
    first = capture(root, pins, pcm(), "seed")
    left = capture(root, pins, pcm() + b"left", "shared")
    right = capture(root, pins, pcm() + b"right", "shared")
    ledger.trusted_capture(root, pins, *first)
    clone = tmp_path / "clone"
    copytree(root, clone)
    synchronize = Barrier(2)
    append = voice_authority.append

    def coordinated(stream, head, kind, payload):
        if kind == "capture":
            synchronize.wait(timeout=5)
        return append(stream, head, kind, payload)

    monkeypatch.setattr(voice_authority, "append", coordinated)

    def attempt(args):
        library, item = args
        try:
            return ledger.trusted_capture(library, pins, *item)["status"]
        except ledger.CaptureLedgerError:
            return "blocked"

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, [(root, left), (clone, right)])) == ["blocked", "verified_external"]
    events = voice_authority.snapshot(authority.CAPTURE_STREAM).events
    assert sum(event.kind == "capture" and event.payload["capture_id"] == "shared" for event in events) == 1


@pytest.fixture
def charon_accepted(original, tmp_path, monkeypatch):
    root, folder, profile, save = original
    profile["rights"].update(confirmed=True, status="verified", reviewer="teste", evidence="fixture")
    save()
    pin = pin_charon_approval(tmp_path, profile)["sha256"]
    monkeypatch.setattr(voices, "ROOT", tmp_path)
    cfg = tmp_path / "config" / "voices.toml"
    cfg.write_text(f'[providers.gemini]\nenabled=true\nvoice_name="Charon"\nmodel="{voices.CHARON_MODEL}"'
                   f'\n[charon_authorization]\nstatus="approved"\nsha256="{pin}"\n')
    return root, folder, cfg, pin


@pytest.mark.parametrize("restore_full", [False, True])
def test_revocation_survives_local_backup_restore(charon_accepted, tmp_path, monkeypatch, voice_authority, restore_full):
    root, folder, cfg, pin = charon_accepted
    original_cfg = cfg.read_bytes()
    context = voices.prepare_selected_voice(root, folder.name, "gemini")
    if restore_full:
        copytree(root, tmp_path / "library-backup")
        copytree(cfg.parent, tmp_path / "config-backup")
    authority.record_charon_decision(pin, "revoke", "authenticated synthetic reviewer")
    with pytest.raises(authority.AuthorityError, match="já revogada"):
        authority.record_charon_decision(pin, "approve", "old approval replay")
    cfg.write_text(original_cfg.decode().replace('status="approved"', 'status="revoked"'))
    if restore_full:
        copytree(tmp_path / "library-backup", root, dirs_exist_ok=True)
        copytree(tmp_path / "config-backup", cfg.parent, dirs_exist_ok=True)
    else:
        cfg.write_bytes(original_cfg)
    monkeypatch.setattr(voices, "_dispatch_voice", lambda *_: pytest.fail("revoked dispatch"))
    with pytest.raises(ValueError, match="revogada"):
        voices.prepare_selected_voice(root, folder.name, "gemini")
    with pytest.raises(voices.TTSProductionBlocked, match="revogada"):
        voices.synthesize_selected_voice("teste", context)
    assert [e.kind for e in voice_authority.snapshot(authority.CHARON_STREAM).events] == [
        "approve", "revoke", "denied", "denied",
    ]


@pytest.mark.parametrize("fault", ["unavailable", "missing-event", "wrong-actor"])
def test_charon_fails_closed_without_authoritative_identity(charon_accepted, voice_authority, monkeypatch, fault):
    root, folder, _, pin = charon_accepted
    original_snapshot = voice_authority.snapshot

    if fault == "wrong-actor":
        previous = original_snapshot(authority.CHARON_STREAM).events[0]
        voice_authority.streams[authority.CHARON_STREAM] = [
            authority.Event(1, authority.GENESIS, "approve", "different-reviewer", previous.payload),
        ]
    else:
        def bad_snapshot(stream):
            if fault == "unavailable":
                raise OSError("fixture network failure")
            previous = original_snapshot(stream)
            return authority.Snapshot(previous.head, ())
        monkeypatch.setattr(voice_authority, "snapshot", bad_snapshot)
    with pytest.raises(ValueError, match="autoridade"):
        voices.prepare_selected_voice(root, folder.name, "gemini")


def test_default_authority_has_no_local_fallback(monkeypatch):
    for name in ("BIBLR_VOICE_AUTHORITY_URL", "BIBLR_VOICE_AUTHORITY_TOKEN", "BIBLR_VOICE_REVIEWER_TOKEN", "BIBLR_VOICE_AUTHORITY_TIMEOUT"):
        monkeypatch.delenv(name, raising=False)
    # The original resolver remains the default when the deployment supplies no adapter.
    import importlib
    default = importlib.util.spec_from_file_location("vbp_authority_unconfigured", authority.__file__)
    module = importlib.util.module_from_spec(default)
    default.loader.exec_module(module)
    with pytest.raises(module.AuthorityError, match="indisponível"):
        module.read_authority(module.CAPTURE_STREAM)
