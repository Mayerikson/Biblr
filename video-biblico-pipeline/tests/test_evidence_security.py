
import json
import zipfile

import pytest

from vbp.evidence import create_bundle


def make_episode(tmp_path):
    ep = tmp_path / "workspace" / "episodios" / "EP_SECURITY"
    ep.mkdir(parents=True)
    (ep / "roteiro.json").write_text(
        '{"title":"security test"}', encoding="utf-8"
    )
    return ep


def make_symlink_or_skip(link, target, target_is_directory=False):
    try:
        link.symlink_to(target, target_is_directory=target_is_directory)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Symlink indisponível neste ambiente: {exc}")


def test_evidence_bundle_does_not_follow_external_asset_symlink(tmp_path):
    ep = make_episode(tmp_path)
    external = tmp_path / "outside-secret.txt"
    external.write_text("MUST_NOT_LEAK", encoding="utf-8")

    assets = ep / "assets"
    assets.mkdir()
    make_symlink_or_skip(assets / "external.txt", external)

    bundle = create_bundle(ep, tmp_path / "runs")

    with zipfile.ZipFile(bundle) as archive:
        assert "assets/external.txt" not in archive.namelist()
        assert b"MUST_NOT_LEAK" not in archive.read(
            "evidence_manifest.json"
        )


def test_evidence_bundle_does_not_follow_external_run_summary_symlink(tmp_path):
    ep = make_episode(tmp_path)

    run = tmp_path / "runs" / "run-1"
    run.mkdir(parents=True)
    (run / "events.jsonl").write_text(
        '{"episode":"EP_SECURITY","event":"test"}\n',
        encoding="utf-8",
    )

    external = tmp_path / "external-summary.json"
    external.write_text(
        '{"secret":"MUST_NOT_LEAK"}', encoding="utf-8"
    )
    make_symlink_or_skip(run / "run_summary.json", external)

    bundle = create_bundle(ep, tmp_path / "runs")

    with zipfile.ZipFile(bundle) as archive:
        assert "runs/run-1/run_summary.json" not in archive.namelist()


def test_evidence_bundle_rejects_symlink_output_directory(tmp_path):
    ep = make_episode(tmp_path)

    external_dir = tmp_path / "outside"
    external_dir.mkdir()

    make_symlink_or_skip(
        ep / "evidence",
        external_dir,
        target_is_directory=True,
    )

    with pytest.raises((ValueError, OSError)):
        create_bundle(ep, tmp_path / "runs")

    assert not (external_dir / "evidence_bundle.zip").exists()


def test_evidence_bundle_rejects_size_limit_exceeded(tmp_path):
    ep = make_episode(tmp_path)

    with pytest.raises(ValueError, match="limite"):
        create_bundle(ep, tmp_path / "runs", max_bytes=1)


def test_evidence_bundle_manifest_hash_matches_original(tmp_path):
    import hashlib

    ep = make_episode(tmp_path)
    original = b"original-content"
    (ep / "roteiro.json").write_bytes(original)

    bundle = create_bundle(ep, tmp_path / "runs")

    with zipfile.ZipFile(bundle) as archive:
        manifest = json.loads(
            archive.read("evidence_manifest.json")
        )
        item = next(
            x for x in manifest["files"]
            if x["path"] == "roteiro.json"
        )

        assert item["sha256"] == hashlib.sha256(original).hexdigest()
        assert archive.read("roteiro.json") == original
