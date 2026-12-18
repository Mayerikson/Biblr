import hashlib
import json
import os

import pytest

from vbp import assets
from vbp.assets import Manifest


def _existing_pair(folder):
    image = folder / "cena_001.png"
    image.write_bytes(b"previous-image")
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    sidecar = image.with_suffix(".png.json")
    sidecar_data = {
        "provider": "cloudflare_workers_ai",
        "model": "@cf/test/model",
        "reservation_id": "old-reservation",
        "reservation_status": "SETTLED",
        "width": 1024,
        "height": 576,
        "seed": 1,
        "prompt_sha256": "a" * 64,
        "generated_at": "2026-12-18T00:00:00+00:00",
        "image_sha256": digest,
    }
    sidecar_bytes = json.dumps(sidecar_data, ensure_ascii=False, indent=2).encode("utf-8")
    sidecar.write_bytes(sidecar_bytes)
    manifest = Manifest(folder)
    manifest.data["cena_001"] = {
        "arquivo": image.name,
        "entrada": "old-input",
        "arquivo_hash": digest,
        "proveniencia_sha256": hashlib.sha256(sidecar_bytes).hexdigest(),
        "gerado": True,
        "proveniencia": "cloudflare_workers_ai",
    }
    manifest.save()
    return image, sidecar, manifest


def _sidecar():
    return {
        "provider": "cloudflare_workers_ai",
        "model": "@cf/test/model",
        "reservation_id": "reservation-1",
        "reservation_status": "SETTLED",
        "width": 1024,
        "height": 576,
        "seed": 7,
        "prompt_sha256": "b" * 64,
        "generated_at": "2026-12-18T00:00:00+00:00",
    }


def test_cloudflare_publication_commits_image_sidecar_and_manifest(tmp_path):
    image, sidecar, manifest = _existing_pair(tmp_path)
    new_bytes = b"new-image"
    manifest.publish_cloudflare("cena_001", image, "new-input", new_bytes, _sidecar())

    digest = hashlib.sha256(new_bytes).hexdigest()
    provenance = json.loads(sidecar.read_text(encoding="utf-8"))
    entry = manifest.data["cena_001"]
    assert image.read_bytes() == new_bytes
    assert provenance["image_sha256"] == digest
    assert entry["arquivo_hash"] == digest
    assert entry["entrada"] == "new-input"
    assert entry["proveniencia"] == "cloudflare_workers_ai"
    assert manifest.cloudflare_provenance_valid("cena_001", image)


def test_manifest_replace_failure_restores_previous_complete_pair(tmp_path, monkeypatch):
    image, sidecar, manifest = _existing_pair(tmp_path)
    old_image = image.read_bytes()
    old_sidecar = sidecar.read_bytes()
    old_manifest = manifest.path.read_bytes()
    real_replace = os.replace
    failed = False

    def fail_manifest_once(source, destination):
        nonlocal failed
        if not failed and os.fspath(destination) == os.fspath(manifest.path):
            failed = True
            raise OSError("simulated manifest publication failure")
        return real_replace(source, destination)

    monkeypatch.setattr(assets.os, "replace", fail_manifest_once)
    with pytest.raises(OSError, match="simulated manifest"):
        manifest.publish_cloudflare("cena_001", image, "new-input", b"new-image", _sidecar())

    assert failed
    assert image.read_bytes() == old_image
    assert sidecar.read_bytes() == old_sidecar
    assert manifest.path.read_bytes() == old_manifest
    assert manifest.data["cena_001"]["entrada"] == "old-input"


def test_staging_failure_leaves_previous_pair_and_manifest_untouched(tmp_path, monkeypatch):
    image, sidecar, manifest = _existing_pair(tmp_path)
    old_image = image.read_bytes()
    old_sidecar = sidecar.read_bytes()
    old_manifest = manifest.path.read_bytes()
    real_mkstemp = assets.tempfile.mkstemp
    calls = 0

    def fail_second_stage(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 3:
            raise OSError("simulated sidecar staging failure")
        return real_mkstemp(*args, **kwargs)

    monkeypatch.setattr(assets.tempfile, "mkstemp", fail_second_stage)
    with pytest.raises(OSError, match="sidecar staging"):
        manifest.publish_cloudflare("cena_001", image, "new-input", b"new-image", _sidecar())

    assert image.read_bytes() == old_image
    assert sidecar.read_bytes() == old_sidecar
    assert manifest.path.read_bytes() == old_manifest


def test_cache_validation_rejects_missing_or_hash_mismatched_sidecar(tmp_path):
    image, sidecar, manifest = _existing_pair(tmp_path)
    assert manifest.cloudflare_provenance_valid("cena_001", image)

    sidecar.unlink()
    assert not manifest.cloudflare_provenance_valid("cena_001", image)

    sidecar.write_text(json.dumps({
        "provider": "cloudflare_workers_ai",
        "image_sha256": "not-the-image-hash",
    }), encoding="utf-8")
    assert not manifest.cloudflare_provenance_valid("cena_001", image)


def test_cache_validation_rejects_sidecar_metadata_tampering(tmp_path):
    image, sidecar, manifest = _existing_pair(tmp_path)
    assert manifest.cloudflare_provenance_valid("cena_001", image)

    provenance = json.loads(sidecar.read_text(encoding="utf-8"))
    provenance["model"] = "@cf/attacker/altered-model"
    sidecar.write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")

    assert not manifest.cloudflare_provenance_valid("cena_001", image)
    assert not manifest.reusable("cena_001", image, "old-input")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("width", 0),
        ("height", -1),
        ("generated_at", "2026-12-18T00:00:00"),
        ("generated_at", "not-a-timestamp"),
    ],
)
def test_cache_validation_rejects_invalid_dimensions_or_timestamp(tmp_path, field, value):
    image, sidecar, manifest = _existing_pair(tmp_path)
    provenance = json.loads(sidecar.read_text(encoding="utf-8"))
    provenance[field] = value
    sidecar_bytes = json.dumps(provenance, ensure_ascii=False, indent=2).encode("utf-8")
    sidecar.write_bytes(sidecar_bytes)
    manifest.data["cena_001"]["proveniencia_sha256"] = hashlib.sha256(sidecar_bytes).hexdigest()
    manifest.save()

    assert not manifest.cloudflare_provenance_valid("cena_001", image)


def test_cache_validation_fails_closed_on_non_object_sidecar_or_manifest(tmp_path):
    image, sidecar, manifest = _existing_pair(tmp_path)

    sidecar.write_text("[]", encoding="utf-8")
    assert not manifest.cloudflare_provenance_valid("cena_001", image)

    manifest.data["cena_001"] = []
    assert not manifest.cloudflare_provenance_valid("cena_001", image)


@pytest.mark.parametrize("replacement_count", [2, 3, 4])
def test_process_crash_recovers_previous_complete_pair(tmp_path, replacement_count):
    import subprocess
    import sys
    from pathlib import Path

    image, sidecar, manifest = _existing_pair(tmp_path)
    old_image = image.read_bytes()
    old_sidecar = sidecar.read_bytes()
    old_manifest = manifest.path.read_bytes()
    script = r"""
import os
import sys
from pathlib import Path
from vbp.assets import Manifest

folder = Path(sys.argv[1])
crash_after = int(sys.argv[2])
manifest = Manifest(folder)
real_replace = os.replace
calls = 0

def crash_after_replace(source, destination):
    global calls
    real_replace(source, destination)
    calls += 1
    if calls == crash_after:
        os._exit(77)

os.replace = crash_after_replace
manifest.publish_cloudflare(
    "cena_001",
    folder / "cena_001.png",
    "new-input",
    b"new-image",
    {
        "provider": "cloudflare_workers_ai",
        "model": "@cf/test/model",
        "reservation_id": "reservation-2",
        "reservation_status": "SETTLED",
        "width": 1024,
        "height": 576,
        "seed": 8,
        "prompt_sha256": "c" * 64,
        "generated_at": "2026-12-18T00:00:00+00:00",
    },
)
"""
    project_root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path), str(replacement_count)],
        cwd=project_root,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 77
    assert (tmp_path / ".manifesto.json.cloudflare-txn").exists()

    recovered = Manifest(tmp_path)
    assert image.read_bytes() == old_image
    assert sidecar.read_bytes() == old_sidecar
    assert recovered.path.read_bytes() == old_manifest
    assert recovered.data["cena_001"]["entrada"] == "old-input"
    assert not (tmp_path / ".manifesto.json.cloudflare-txn").exists()


@pytest.mark.parametrize("image_name", ["../outside.png", r"..\\outside.png", "manifesto.json"])
def test_recovery_rejects_unsafe_journal_destination_names(tmp_path, image_name):
    journal = {
        "version": 1,
        "image_name": image_name,
        "sidecar_name": f"{image_name}.json",
        "files": [
            {"name": image_name, "previous_b64": None},
            {"name": f"{image_name}.json", "previous_b64": None},
            {"name": "manifesto.json", "previous_b64": None},
        ],
    }
    (tmp_path / ".manifesto.json.cloudflare-txn").write_text(
        json.dumps(journal), encoding="utf-8"
    )

    with pytest.raises(RuntimeError, match="unsafe destination names"):
        Manifest(tmp_path)


def test_recovery_validates_entire_journal_before_mutating_any_file(tmp_path):
    image, sidecar, manifest = _existing_pair(tmp_path)
    old_image = image.read_bytes()
    journal = {
        "version": 1,
        "image_name": image.name,
        "sidecar_name": sidecar.name,
        "files": [
            {"name": image.name, "previous_b64": None},
            {"name": sidecar.name, "previous_b64": "%%%invalid%%%"},
            {"name": "manifesto.json", "previous_b64": None},
        ],
    }
    (tmp_path / ".manifesto.json.cloudflare-txn").write_text(
        json.dumps(journal), encoding="utf-8"
    )

    with pytest.raises(RuntimeError, match="payload is corrupt"):
        Manifest(tmp_path)
    assert image.read_bytes() == old_image
    assert sidecar.exists()
    assert (tmp_path / ".manifesto.json.cloudflare-txn").exists()


def test_publish_rejects_destination_outside_manifest_folder(tmp_path):
    _, _, manifest = _existing_pair(tmp_path)
    outside = tmp_path.parent / "outside.png"

    with pytest.raises(ValueError, match="inside the manifest folder"):
        manifest.publish_cloudflare("cena_001", outside, "new-input", b"image", _sidecar())


def test_recovery_rejects_oversized_journal_before_parsing(tmp_path):
    from vbp.assets import MAX_CLOUDFLARE_JOURNAL_BYTES

    journal_path = tmp_path / ".manifesto.json.cloudflare-txn"
    with journal_path.open("wb") as stream:
        stream.truncate(MAX_CLOUDFLARE_JOURNAL_BYTES + 1)

    with pytest.raises(RuntimeError, match="exceeds the recovery size limit"):
        Manifest(tmp_path)
    assert journal_path.exists()


def test_recovery_rejects_reserved_journal_filename(tmp_path):
    journal_name = ".manifesto.json.cloudflare-txn"
    journal = {
        "version": 1,
        "image_name": journal_name,
        "sidecar_name": f"{journal_name}.json",
        "files": [
            {"name": journal_name, "previous_b64": None},
            {"name": f"{journal_name}.json", "previous_b64": None},
            {"name": "manifesto.json", "previous_b64": None},
        ],
    }
    (tmp_path / journal_name).write_text(json.dumps(journal), encoding="utf-8")

    with pytest.raises(RuntimeError, match="unsafe destination names"):
        Manifest(tmp_path)


def test_crash_leftover_image_cannot_be_reclassified_as_external_asset(tmp_path):
    image, sidecar, manifest = _existing_pair(tmp_path)
    image.write_bytes(b"new-image-before-manifest-commit")
    assert not manifest.reusable("cena_001", image, "new-input")
    assert manifest.data["cena_001"]["gerado"] is True
    assert manifest.data["cena_001"]["proveniencia"] == "cloudflare_workers_ai"
