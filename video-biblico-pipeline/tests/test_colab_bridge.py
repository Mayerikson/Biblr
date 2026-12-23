import hashlib

import pytest

from vbp.colab_bridge import (
    build_request,
    validate_request,
    verify_result,
    write_request,
)


@pytest.fixture
def request_data():
    return build_request(
        "PR337-T2V-002",
        "An explorer looks at an ivory robot.",
    )


@pytest.fixture
def artifact(tmp_path, request_data):
    video = tmp_path / "PR337-T2V-002.mp4"

    video.write_bytes(b"synthetic test artifact")

    report = {
        **request_data,
        "sha256": hashlib.sha256(
            video.read_bytes()
        ).hexdigest(),
        "bytes": video.stat().st_size,
    }

    return report, video


def test_request_integrity(request_data):
    assert validate_request(request_data) == request_data


def test_deterministic_request():
    first = build_request("test", "Scene")
    second = build_request("test", "Scene")

    assert first == second


def test_request_tampering(request_data):
    request_data["prompt"] = "Modified prompt"

    with pytest.raises(ValueError):
        validate_request(request_data)


@pytest.mark.parametrize("request_id", [
    "../outside",
    "",
    "folder/file",
    "invalid name",
])
def test_invalid_request_id(request_id):
    with pytest.raises(ValueError):
        build_request(request_id, "Scene")


def test_duplicate_request_blocked(
    tmp_path, request_data
):
    write_request(request_data, tmp_path)

    with pytest.raises(FileExistsError):
        write_request(request_data, tmp_path)


def test_result_integrity(request_data, artifact):
    report, video = artifact

    result = verify_result(
        request_data, report, video
    )

    assert result["status"] == "TRANSFER_INTEGRITY_PASS"
    assert result["technical_status"] == "PENDING_LOCAL_PROBE"
    assert result["production_authorized"] is False
    assert result["publication_eligible"] is False


@pytest.mark.parametrize("field,value", [
    ("model", "unexpected-model"),
    ("revision", "unexpected-revision"),
    ("seed", 123),
    ("prompt", "Modified scene"),
    ("request_sha256", "invalid"),
    ("frames", 120),
    ("width", 512),
])
def test_result_mismatch(
    request_data, artifact, field, value
):
    report, video = artifact
    report[field] = value

    with pytest.raises(ValueError):
        verify_result(request_data, report, video)


def test_corrupted_video(request_data, artifact):
    report, video = artifact

    video.write_bytes(b"corrupted artifact")

    with pytest.raises(ValueError):
        verify_result(request_data, report, video)


def test_publication_blocked(request_data, artifact):
    report, video = artifact

    report["publication_eligible"] = True

    with pytest.raises(PermissionError):
        verify_result(request_data, report, video)
