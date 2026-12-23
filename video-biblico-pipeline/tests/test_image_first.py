import pytest

from PIL import Image

from vbp.asset_registry import add_asset
from vbp.image_first import prepare_image_first
from vbp.colab_bridge import validate_request


@pytest.fixture
def context(tmp_path):
    episode = tmp_path / "episode-001"
    episode.mkdir()

    reference = episode / "reference.png"
    Image.new("RGB", (768, 448)).save(reference)

    add_asset(
        episode,
        file="reference.png",
        kind="image",
        license_name="Synthetic fixture",
        evidence="Local test image",
        rights_status="OWNED",
        generated_by="pytest",
    )

    return {
        "scene": {"id": 1},
        "episode_dir": episode,
        "reference_file": "reference.png",
        "request_id": "I2V-TEST-001",
        "prompt": "Explorer approaches robot",
    }


def test_valid_reference(context):
    result = prepare_image_first(**context)

    request = validate_request(result["request"])

    assert request["operation"] == "image_to_video"
    assert result["binding"]["reference_sha256"] == (
        request["reference_image"]["sha256"]
    )
    assert result["dispatch_authorized"] is False
    assert result["production_authorized"] is False
    assert result["publication_eligible"] is False


def test_deterministic_binding(context):
    assert prepare_image_first(**context) == (
        prepare_image_first(**context)
    )


def test_changed_scene(context):
    original = prepare_image_first(**context)

    context["scene"] = {"id": 2}

    changed = prepare_image_first(**context)

    assert original["binding_sha256"] != (
        changed["binding_sha256"]
    )


def test_changed_prompt(context):
    original = prepare_image_first(**context)

    context["prompt"] = "Robot turns its head"

    changed = prepare_image_first(**context)

    assert original["binding_sha256"] != (
        changed["binding_sha256"]
    )


def test_modified_reference(context):
    path = context["episode_dir"] / "reference.png"

    Image.new(
        "RGB",
        (768, 448),
        "red",
    ).save(path)

    with pytest.raises(ValueError, match="SHA256"):
        prepare_image_first(**context)


def test_unregistered_reference(context):
    path = context["episode_dir"] / "other.png"

    Image.new("RGB", (768, 448)).save(path)

    context["reference_file"] = "other.png"

    with pytest.raises(ValueError, match="registered"):
        prepare_image_first(**context)


def test_unconfirmed_rights(context):
    episode = context["episode_dir"]

    Image.new(
        "RGB",
        (768, 448),
    ).save(episode / "unknown.png")

    add_asset(
        episode,
        file="unknown.png",
        kind="image",
        license_name="",
        evidence="",
        rights_status="NOT_CONFIRMED",
        generated_by="pytest",
    )

    context["reference_file"] = "unknown.png"

    with pytest.raises(ValueError, match="provenance"):
        prepare_image_first(**context)


@pytest.mark.parametrize(
    "path",
    ["../outside.png", "", "/outside.png"],
)
def test_invalid_path(context, path):
    context["reference_file"] = path

    with pytest.raises(ValueError):
        prepare_image_first(**context)
