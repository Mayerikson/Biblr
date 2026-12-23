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
def test_stage_image_first(context, tmp_path):
    import json

    from pathlib import Path

    from vbp.image_first import stage_image_first
    from vbp.colab_bridge import validate_reference_image

    result = stage_image_first(
        **context,
        output_dir=tmp_path / "exchange",
    )

    assert result["status"] == "STAGED_FOR_HUMAN_REVIEW"

    request_path = Path(result["request_file"])
    reference_path = Path(result["reference_file"])
    binding_path = Path(result["binding_file"])

    request = json.loads(
        request_path.read_text(encoding="utf-8")
    )

    validate_reference_image(
        request,
        reference_path,
    )

    binding = json.loads(
        binding_path.read_text(encoding="utf-8")
    )

    assert binding["binding_sha256"] == (
        result["binding_sha256"]
    )

    assert result["dispatch_authorized"] is False
    assert result["production_authorized"] is False
    assert result["publication_eligible"] is False


def test_stage_rejects_duplicate(context, tmp_path):
    from vbp.image_first import stage_image_first

    output = tmp_path / "exchange"

    first = stage_image_first(
        **context,
        output_dir=output,
    )

    with pytest.raises(FileExistsError):
        stage_image_first(
            **context,
            output_dir=output,
        )

    from pathlib import Path

    assert Path(first["request_file"]).is_file()
    assert Path(first["reference_file"]).is_file()


def test_stage_rejects_modified_image(
    context,
    tmp_path,
):
    from vbp.image_first import stage_image_first

    reference = (
        context["episode_dir"] / "reference.png"
    )

    Image.new(
        "RGB",
        (768, 448),
        "red",
    ).save(reference)

    output = tmp_path / "exchange"

    with pytest.raises(ValueError, match="SHA256"):
        stage_image_first(
            **context,
            output_dir=output,
        )

    assert not output.exists()


def test_stage_cleans_failed_transfer(
    context,
    tmp_path,
    monkeypatch,
):
    from vbp.image_first import stage_image_first
    from vbp import colab_bridge

    def fail(*args, **kwargs):
        raise ValueError("Simulated transfer failure")

    monkeypatch.setattr(
        colab_bridge,
        "validate_reference_image",
        fail,
    )

    output = tmp_path / "exchange"

    with pytest.raises(
        ValueError,
        match="Simulated transfer failure",
    ):
        stage_image_first(
            **context,
            output_dir=output,
        )

    assert not (
        output / context["request_id"]
    ).exists()
