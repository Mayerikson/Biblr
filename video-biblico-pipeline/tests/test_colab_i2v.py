import pytest

from PIL import Image

from vbp.colab_bridge import (
    build_i2v_request,
    build_request,
    canonical_sha256,
    file_sha256,
    validate_request,
    validate_reference_image,
    verify_result,
)


@pytest.fixture
def reference(tmp_path):
    path = tmp_path / "TEST-I2V-reference.png"

    Image.new(
        "RGB",
        (768, 448),
        (40, 80, 120),
    ).save(path)

    return path


@pytest.fixture
def request_i2v(reference):
    return build_i2v_request(
        "TEST-I2V",
        "Slow cinematic camera movement",
        reference,
    )


def resign(request):
    request.pop("request_sha256", None)
    request["request_sha256"] = canonical_sha256(request)
    return request


def test_t2v_contract_preserved():
    request = build_request("TEST-T2V", "Test prompt")

    assert request["schema_version"] == "1.0"
    assert request["operation"] == "text_to_video"
    assert "reference_image" not in request
    assert validate_request(request) == request


def test_i2v_contract(request_i2v, reference):
    assert request_i2v["schema_version"] == "1.1"
    assert request_i2v["operation"] == "image_to_video"
    assert request_i2v["reference_image"]["sha256"] == (
        file_sha256(reference)
    )
    assert request_i2v["production_authorized"] is False
    assert request_i2v["publication_eligible"] is False
    assert validate_request(request_i2v) == request_i2v


def test_reference_validation(request_i2v, reference):
    assert validate_reference_image(
        request_i2v,
        reference,
    ) == reference


def test_modified_reference(request_i2v, reference):
    Image.new(
        "RGB",
        (768, 448),
        "red",
    ).save(reference)

    with pytest.raises(ValueError, match="SHA256"):
        validate_reference_image(
            request_i2v,
            reference,
        )


def test_wrong_reference_filename(
    request_i2v,
    reference,
    tmp_path,
):
    other = tmp_path / "other.png"
    other.write_bytes(reference.read_bytes())

    with pytest.raises(ValueError, match="filename"):
        validate_reference_image(request_i2v, other)


def test_reference_path_traversal(request_i2v):
    request_i2v["reference_image"]["file"] = "../image.png"

    with pytest.raises(ValueError, match="filename"):
        validate_request(resign(request_i2v))


def test_invalid_reference_digest(request_i2v):
    request_i2v["reference_image"]["sha256"] = "invalid"

    with pytest.raises(ValueError, match="SHA256"):
        validate_request(resign(request_i2v))


def test_wrong_image_dimensions(tmp_path):
    path = tmp_path / "wrong.png"
    Image.new("RGB", (512, 512)).save(path)

    with pytest.raises(ValueError, match="768x448"):
        build_i2v_request("TEST", "Prompt", path)


def test_invalid_image_content(tmp_path):
    path = tmp_path / "fake.png"
    path.write_bytes(b"not an image")

    with pytest.raises(ValueError):
        build_i2v_request("TEST", "Prompt", path)


def test_reference_format_mismatch(tmp_path):
    path = tmp_path / "fake.png"

    Image.new("RGB", (768, 448)).save(
        path,
        format="JPEG",
    )

    with pytest.raises(ValueError, match="format mismatch"):
        build_i2v_request("TEST", "Prompt", path)


def test_non_rgb_reference(tmp_path):
    path = tmp_path / "alpha.png"
    Image.new("RGBA", (768, 448)).save(path)

    with pytest.raises(ValueError, match="RGB"):
        build_i2v_request("TEST", "Prompt", path)


def test_i2v_result_binding(request_i2v, tmp_path):
    video = tmp_path / "TEST-I2V.mp4"
    video.write_bytes(b"synthetic video fixture")

    report = {
        **request_i2v,
        "sha256": file_sha256(video),
        "bytes": video.stat().st_size,
    }

    result = verify_result(
        request_i2v,
        report,
        video,
    )

    assert result["status"] == "TRANSFER_INTEGRITY_PASS"


def test_missing_reference_in_report(request_i2v, tmp_path):
    video = tmp_path / "TEST-I2V.mp4"
    video.write_bytes(b"synthetic video fixture")

    report = {
        **request_i2v,
        "sha256": file_sha256(video),
        "bytes": video.stat().st_size,
    }

    report.pop("reference_image")

    with pytest.raises(ValueError, match="reference_image"):
        verify_result(request_i2v, report, video)
def test_i2v_conditioning_contract(request_i2v):
    assert request_i2v["scheduler_mode"] == (
        "i2v_custom_timesteps"
    )

    assert request_i2v["conditioning"] == {
        "frame_index": 0,
        "strength": 1.0,
        "image_cond_noise_scale": 0.025,
        "timesteps": [
            1000, 993, 987, 981,
            975, 909, 725, 0.03,
        ],
    }


@pytest.mark.parametrize(
    "field,value",
    [
        ("frame_index", 120),
        ("strength", 0.5),
        ("image_cond_noise_scale", 0.5),
        ("timesteps", [1000, 500]),
    ],
)
def test_reject_modified_conditioning(
    request_i2v,
    field,
    value,
):
    request_i2v["conditioning"][field] = value

    with pytest.raises(
        ValueError,
        match="integrity",
    ):
        validate_request(resign(request_i2v))


def test_reject_modified_conditioning_report(
    request_i2v,
    tmp_path,
):
    video = tmp_path / "TEST-I2V.mp4"
    video.write_bytes(b"synthetic video fixture")

    report = {
        **request_i2v,
        "sha256": file_sha256(video),
        "bytes": video.stat().st_size,
    }

    report["conditioning"] = {
        **request_i2v["conditioning"],
        "strength": 0.5,
    }

    with pytest.raises(
        ValueError,
        match="conditioning",
    ):
        verify_result(request_i2v, report, video)
