
import hashlib
import json
import shutil
import subprocess

import pytest

from vbp.pilot_native import import_native_manifest
from vbp.asset_registry import validate_registry


@pytest.fixture
def native_manifest(tmp_path):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg unavailable")

    clip = tmp_path / "sample.mp4"

    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-f", "lavfi",
        "-i", "testsrc2=size=320x180:rate=25",
        "-t", "4",
        "-an",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        str(clip),
    ], check=True, timeout=60)

    entry = {
        "scene": 2,
        "mp4": clip.name,
        "sha256": hashlib.sha256(clip.read_bytes()).hexdigest(),
        "license_name": "Synthetic test fixture",
        "evidence": "Locally generated FFmpeg test pattern",
        "rights_status": "GENERATED",
        "generated_by": "ffmpeg",
        "model": "testsrc2",
    }

    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps([entry]), encoding="utf-8")

    return manifest, entry


def test_valid_native_import(tmp_path, native_manifest):
    manifest, entry = native_manifest
    episode = tmp_path / "episode"

    result = import_native_manifest(manifest, episode)

    assert set(result) == {2}
    assert result[2]["sha256"] == entry["sha256"]
    assert result[2]["duration_seconds"] >= 4
    assert result[2]["publication_eligible"] is False
    assert result[2]["artistic_status"] == "NOT_ASSESSED"
    assert (episode / result[2]["file"]).is_file()

    registry = json.loads(
        (episode / "assets_registry.json").read_text(encoding="utf-8")
    )
    assert registry["episode_id"] == episode.name

    valid, errors = validate_registry(episode)
    assert valid, errors


@pytest.mark.parametrize("fault", [
    "digest",
    "path",
    "duplicate",
    "rights",
    "model",
    "missing",
    "oversize",
])
def test_invalid_native_import(tmp_path, native_manifest, fault):
    manifest, entry = native_manifest
    entries = [entry]

    if fault == "digest":
        entry["sha256"] = "0" * 64
    elif fault == "path":
        entry["mp4"] = "../sample.mp4"
    elif fault == "duplicate":
        entries.append(dict(entry))
    elif fault == "rights":
        entry["rights_status"] = "NOT_CONFIRMED"
    elif fault == "model":
        entry.pop("model")
    elif fault == "missing":
        entry["mp4"] = "missing.mp4"

    manifest.write_text(
        " " * 16385 if fault == "oversize"
        else json.dumps(entries),
        encoding="utf-8",
    )

    episode = tmp_path / "episode"

    with pytest.raises(ValueError):
        import_native_manifest(manifest, episode)

    assert not episode.exists()
