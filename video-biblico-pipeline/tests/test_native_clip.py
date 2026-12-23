import json
from types import SimpleNamespace

import pytest

from vbp.asset_registry import add_asset
from vbp.native_clip import stage_native_clip


@pytest.fixture
def clip(tmp_path, monkeypatch):
    (tmp_path / "videos").mkdir()
    source = tmp_path / "videos" / "shot.mp4"
    source.write_bytes(b"synthetic fixture")
    add_asset(tmp_path, file="videos/shot.mp4", kind="video",
              license_name="fixture", evidence="fixture", rights_status="GENERATED",
              generated_by="fixture", model="fixture")
    payload = {"streams": [{"codec_type": "video", "codec_name": "h264",
                            "width": 768, "height": 448}], "format": {"duration": "5"}}
    monkeypatch.setattr("vbp.native_clip.subprocess.run",
                        lambda *a, **k: SimpleNamespace(stdout=json.dumps(payload)))
    return source, payload


def test_stages_registered_bytes(tmp_path, clip):
    result = stage_native_clip(tmp_path, "videos/shot.mp4", tmp_path / "staged.mp4")
    assert result["duration_seconds"] == 5
    assert not result["publication_eligible"]
    assert (tmp_path / "staged.mp4").read_bytes() == clip[0].read_bytes()


def test_changed_bytes_blocked(tmp_path, clip):
    clip[0].write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash mismatch"):
        stage_native_clip(tmp_path, "videos/shot.mp4", tmp_path / "staged.mp4")


@pytest.mark.parametrize("relative", ["../shot.mp4", "videos/../shot.mp4", "/shot.mp4"])
def test_invalid_path(tmp_path, clip, relative):
    with pytest.raises(ValueError, match="path"):
        stage_native_clip(tmp_path, relative, tmp_path / "staged.mp4")


def test_audio_stream_blocked(tmp_path, clip):
    clip[1]["streams"].append({"codec_type": "audio"})
    with pytest.raises(ValueError, match="silent"):
        stage_native_clip(tmp_path, "videos/shot.mp4", tmp_path / "staged.mp4")


def test_unconfirmed_rights_blocked(tmp_path, clip):
    registry = tmp_path / "assets_registry.json"
    data = json.loads(registry.read_text())
    data["assets"][0]["rights_status"] = "NOT_CONFIRMED"
    registry.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="provenance"):
        stage_native_clip(tmp_path, "videos/shot.mp4", tmp_path / "staged.mp4")


def test_real_native_clip(tmp_path):
    import shutil
    import subprocess
    from vbp.state import sha256_file

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg tools unavailable")
    (tmp_path / "videos").mkdir()
    source = tmp_path / "videos" / "shot.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=160x96:rate=24", "-t", "1",
                    "-c:v", "libx264", "-threads", "1", "-pix_fmt", "yuv420p",
                    "-an", str(source)], check=True, timeout=30)
    add_asset(tmp_path, file="videos/shot.mp4", kind="video",
              license_name="synthetic test fixture", evidence="local FFmpeg testsrc2",
              rights_status="GENERATED", generated_by="ffmpeg", model="testsrc2")
    staged = tmp_path / "staged.mp4"
    result = stage_native_clip(tmp_path, "videos/shot.mp4", staged)
    assert result["sha256"] == sha256_file(source)
    assert result["duration_seconds"] == pytest.approx(1, abs=0.05)
    assert (result["width"], result["height"]) == (160, 96)
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(staged),
                    "-f", "null", "-"], check=True, timeout=30)


def test_real_corrupt_clip(tmp_path):
    import shutil
    import subprocess

    if not shutil.which("ffprobe"):
        pytest.skip("ffprobe unavailable")
    (tmp_path / "videos").mkdir()
    (tmp_path / "videos" / "shot.mp4").write_bytes(b"not a video")
    add_asset(tmp_path, file="videos/shot.mp4", kind="video",
              license_name="fixture", evidence="fixture", rights_status="OWNED",
              generated_by="fixture")
    with pytest.raises(subprocess.CalledProcessError):
        stage_native_clip(tmp_path, "videos/shot.mp4", tmp_path / "staged.mp4")
