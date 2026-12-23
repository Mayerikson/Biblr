import hashlib
import json
import subprocess

import pytest

from vbp.colab_bridge import build_request
from vbp.colab_probe import validate_local_video


@pytest.fixture
def sample(tmp_path):
    request = build_request(
        "PROBE-001",
        "Cinematic experimental scene",
    )

    video = tmp_path / "PROBE-001.mp4"
    video.write_bytes(b"synthetic-video-fixture")

    report = {
        **request,
        "sha256": hashlib.sha256(
            video.read_bytes()
        ).hexdigest(),
        "bytes": video.stat().st_size,
    }

    metadata = {
        "streams": [{
            "codec_type": "video",
            "codec_name": "h264",
            "pix_fmt": "yuv420p",
            "width": 768,
            "height": 448,
            "avg_frame_rate": "24/1",
            "nb_read_frames": "121",
        }],
        "format": {
            "duration": "5.041667",
        },
    }

    return request, report, video, metadata


def mock_tools(monkeypatch, metadata, fail_decode=False):
    calls = []

    def run(command, **kwargs):
        calls.append(command[0])

        if command[0] == "ffprobe":
            return subprocess.CompletedProcess(
                command, 0,
                stdout=json.dumps(metadata),
            )

        if fail_decode:
            raise subprocess.CalledProcessError(
                1, command
            )

        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(
        "vbp.colab_probe.subprocess.run",
        run,
    )

    return calls


def test_valid_video(sample, monkeypatch):
    request, report, video, metadata = sample

    calls = mock_tools(monkeypatch, metadata)

    result = validate_local_video(
        request, report, video
    )

    assert result["status"] == "LOCAL_TECHNICAL_PASS"
    assert result["technical_status"] == "TECHNICAL_PASS"
    assert result["full_decode"] == "PASS"
    assert result["production_authorized"] is False
    assert result["publication_eligible"] is False
    assert result["artistic_status"] == "NOT_ASSESSED"
    assert calls == ["ffprobe", "ffmpeg"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("codec_name", "hevc"),
        ("pix_fmt", "yuv444p"),
        ("width", 1920),
        ("height", 1080),
        ("avg_frame_rate", "25/1"),
        ("nb_read_frames", "120"),
        ("codec_type", "audio"),
    ],
)
def test_invalid_metadata(
    sample, monkeypatch, field, value
):
    request, report, video, metadata = sample

    metadata["streams"][0][field] = value

    mock_tools(monkeypatch, metadata)

    with pytest.raises(ValueError):
        validate_local_video(
            request, report, video
        )


@pytest.mark.parametrize(
    "duration",
    ["4.0", "6.0", "nan", "inf"],
)
def test_invalid_duration(
    sample, monkeypatch, duration
):
    request, report, video, metadata = sample

    metadata["format"]["duration"] = duration

    mock_tools(monkeypatch, metadata)

    with pytest.raises(ValueError):
        validate_local_video(
            request, report, video
        )


def test_extra_audio_stream(sample, monkeypatch):
    request, report, video, metadata = sample

    metadata["streams"].append({
        "codec_type": "audio"
    })

    mock_tools(monkeypatch, metadata)

    with pytest.raises(ValueError):
        validate_local_video(
            request, report, video
        )


def test_decode_failure(sample, monkeypatch):
    request, report, video, metadata = sample

    mock_tools(
        monkeypatch,
        metadata,
        fail_decode=True,
    )

    with pytest.raises(subprocess.CalledProcessError):
        validate_local_video(
            request, report, video
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("production_authorized", True),
        ("publication_eligible", True),
    ],
)
def test_authorization_blocked(
    sample, monkeypatch, field, value
):
    request, report, video, metadata = sample

    report[field] = value

    calls = mock_tools(monkeypatch, metadata)

    with pytest.raises(PermissionError):
        validate_local_video(
            request, report, video
        )

    assert calls == []


@pytest.mark.parametrize(
    "field,value",
    [
        ("operation", "image_to_video"),
        ("execution_mode", "production"),
        ("max_incremental_cost_brl", "10"),
        ("schema_version", "2.0"),
    ],
)
def test_contract_mismatch(
    sample, monkeypatch, field, value
):
    request, report, video, metadata = sample

    report[field] = value

    calls = mock_tools(monkeypatch, metadata)

    with pytest.raises(ValueError):
        validate_local_video(
            request, report, video
        )

    assert calls == []


def test_corrupted_video(sample, monkeypatch):
    request, report, video, metadata = sample

    video.write_bytes(b"corrupted")

    calls = mock_tools(monkeypatch, metadata)

    with pytest.raises(ValueError):
        validate_local_video(
            request, report, video
        )

    assert calls == []
