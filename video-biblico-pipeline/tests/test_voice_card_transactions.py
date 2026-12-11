"""Reproduce the audit findings with non-audio sentinels in temporary profiles."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Event, current_thread

import pytest

from vbp import voices


@pytest.fixture
def library(tmp_path):
    folder = tmp_path / voices.CHARON_PROFILE
    folder.mkdir()
    card = {
        "id": voices.CHARON_PROFILE, "winner": "gemini", "reference_audio": "referencia.wav",
        "reference_sha256": "b" * 64,
        "provider_overrides": {"gemini": {"voice_name": "Charon"}},
        "rights": {"confirmed": True, "status": "verified"},
        "audits": {"gemini": {"reviewer": "fixture"}},
    }
    for name in ("ficha.json", "ficha.yaml"):
        (folder / name).write_text(json.dumps(card), encoding="utf-8")
    return tmp_path, folder


def _bind(root, voice="Charon", provider="gemini", voice_id=""):
    return voices.bind_provider_voice(root, voices.CHARON_PROFILE, provider,
                                      voice_name=voice, voice_id=voice_id)


@pytest.mark.parametrize("link_kind", ["symlink", "hardlink"])
def test_bind_rejects_link_to_external_sentinel(library, link_kind):
    root, folder = library
    external = root / "sentinel"
    external.write_bytes(b"keep original bytes")
    mirror = folder / "ficha.yaml"
    mirror.unlink()
    try:
        if link_kind == "symlink":
            mirror.symlink_to(external)
        else:
            os.link(external, mirror)
    except OSError as exc:
        pytest.skip(f"filesystem does not support {link_kind}: {exc}")
    with pytest.raises(ValueError, match="simbólico|compartilhado"):
        _bind(root)
    assert external.read_bytes() == b"keep original bytes"
    assert not (folder / ".fichas-pending.json").exists()


def test_bind_rejects_directory_redirect_and_traversal(library):
    root, folder = library
    with pytest.raises(ValueError, match="ID de perfil"):
        voices.bind_provider_voice(root, "../outside", "gemini", voice_name="Charon")
    other = root / "actual"
    folder.rename(other)
    try:
        folder.symlink_to(other, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"filesystem does not support directory symlinks: {exc}")
    before = (other / "ficha.json").read_bytes()
    with pytest.raises((ValueError, OSError)):
        _bind(root, "Kore")
    assert (other / "ficha.json").read_bytes() == before


def test_destination_swap_after_validation_never_writes_through_link(library, monkeypatch):
    root, folder = library
    outside = root / "untouched"
    outside.write_bytes(b"immutable")
    probe = folder / ".symlink-probe"
    try:
        probe.symlink_to(outside)
    except OSError as exc:
        pytest.skip(f"filesystem does not support symlinks: {exc}")
    probe.unlink()

    replace = os.replace

    def swap_at_replace(source, destination, **kwargs):
        if os.path.basename(destination) == "ficha.yaml":
            live = folder / "ficha.yaml"
            live.unlink()
            live.symlink_to(outside)
        replace(source, destination, **kwargs)

    monkeypatch.setattr(os, "replace", swap_at_replace)
    _bind(root, "Kore")
    assert outside.read_bytes() == b"immutable"
    assert not (folder / "ficha.yaml").is_symlink()
    assert (folder / "ficha.yaml").read_bytes() == (folder / "ficha.json").read_bytes()


def test_concurrent_bind_keeps_both_changes_and_never_restores_rights(library, monkeypatch):
    from vbp.local_files import LocalDirectory

    root, folder = library
    original = voices._read_profile_cards
    first_read = Event()
    second_waiting = Event()
    release = Event()
    real_lock = LocalDirectory.lock

    def pause_after_read(directory, profile_id):
        snapshot = original(directory, profile_id)
        if current_thread().name.startswith("first"):
            first_read.set()
            assert release.wait(timeout=5)
        return snapshot

    def signal_lock(directory, *args, **kwargs):
        if current_thread().name.startswith("second"):
            second_waiting.set()
        return real_lock(directory, *args, **kwargs)

    monkeypatch.setattr(voices, "_read_profile_cards", pause_after_read)
    monkeypatch.setattr(LocalDirectory, "lock", signal_lock)
    with ThreadPoolExecutor(1, thread_name_prefix="first") as first_pool, \
            ThreadPoolExecutor(1, thread_name_prefix="second") as second_pool:
        first = first_pool.submit(_bind, root, "Kore")
        try:
            assert first_read.wait(timeout=5)
            second = second_pool.submit(_bind, root, provider="elevenlabs", voice_id="fixture-voice")
            assert second_waiting.wait(timeout=5)
            assert not second.done()
        finally:
            release.set()
        first.result(timeout=5)
        second.result(timeout=5)

    profile = json.loads((folder / "ficha.json").read_bytes())
    assert profile["provider_overrides"] == {
        "gemini": {"voice_name": "Kore"}, "elevenlabs": {"voice_id": "fixture-voice"},
    }
    assert profile["rights"]["confirmed"] is False
    assert "reference_sha256" not in profile
    assert (folder / "ficha.yaml").read_bytes() == (folder / "ficha.json").read_bytes()


def test_interrupted_pair_fails_closed_then_recovers_under_lock(library, monkeypatch):
    from vbp.local_files import LocalDirectory

    root, folder = library
    original = LocalDirectory.replace

    def interrupt_between_cards(directory, name, data):
        if name == "ficha.yaml":
            raise KeyboardInterrupt
        original(directory, name, data)

    with monkeypatch.context() as interrupted:
        interrupted.setattr(LocalDirectory, "replace", interrupt_between_cards)
        with pytest.raises(KeyboardInterrupt):
            _bind(root, "Kore")
    assert (folder / voices.CARD_TRANSACTION).exists()
    assert (folder / "ficha.yaml").read_bytes() != (folder / "ficha.json").read_bytes()
    with pytest.raises(ValueError, match="atualização interrompida"):
        voices._profile(root, voices.CHARON_PROFILE)

    _bind(root, "Kore")
    assert not (folder / voices.CARD_TRANSACTION).exists()
    assert (folder / "ficha.yaml").read_bytes() == (folder / "ficha.json").read_bytes()
    assert voices._profile(root, voices.CHARON_PROFILE)["rights"]["confirmed"] is False


def test_recovery_refuses_to_overwrite_unrelated_manual_edit(library, monkeypatch):
    from vbp.local_files import LocalDirectory

    root, folder = library
    original = LocalDirectory.replace

    def fail_second_write(directory, name, data):
        if name == "ficha.yaml":
            raise OSError("interrupção de escrita")
        original(directory, name, data)

    with monkeypatch.context() as interrupted:
        interrupted.setattr(LocalDirectory, "replace", fail_second_write)
        with pytest.raises(OSError, match="interrupção"):
            _bind(root, "Kore")
    mirror = folder / "ficha.yaml"
    manual = json.loads(mirror.read_bytes())
    manual["name"] = "edição humana posterior"
    external = json.dumps(manual).encode()
    mirror.write_bytes(external)
    with pytest.raises(ValueError, match="alteradas fora"):
        _bind(root, "Kore")
    assert mirror.read_bytes() == external
    assert (folder / voices.CARD_TRANSACTION).exists()
