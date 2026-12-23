"""Prepare registered visual references for experimental I2V."""

from pathlib import Path

from .asset_registry import load_registry, RIGHTS
from .colab_bridge import (
    build_i2v_request,
    canonical_sha256,
    file_sha256,
)


def prepare_image_first(
    scene,
    episode_dir,
    reference_file,
    request_id,
    prompt,
    *,
    seed=42,
):
    if not isinstance(scene, dict):
        raise ValueError("Invalid scene")

    scene_id = scene.get("id")

    if type(scene_id) is not int or scene_id < 1:
        raise ValueError("Invalid scene ID")

    episode = Path(episode_dir).resolve()
    relative = Path(reference_file)

    if (
        not reference_file.strip()
        or relative.is_absolute()
        or relative.drive
        or relative.anchor
        or ".." in relative.parts
    ):
        raise ValueError("Invalid reference path")

    candidate = episode / relative
    reference = candidate.resolve()

    if (
        episode not in reference.parents
        or candidate.is_symlink()
        or not reference.is_file()
    ):
        raise ValueError("Invalid reference file")

    registry = load_registry(episode)

    if registry.get("episode_id") != episode.name:
        raise ValueError("Registry episode mismatch")

    matches = [
        asset for asset in registry["assets"]
        if asset.get("file") == relative.as_posix()
    ]

    if len(matches) != 1:
        raise ValueError("Reference must be uniquely registered")

    asset = matches[0]

    if (
        asset.get("kind") != "image"
        or asset.get("rights_status") not in RIGHTS
        or asset.get("rights_status") == "NOT_CONFIRMED"
        or not asset.get("license")
        or not asset.get("evidence")
        or not (
            asset.get("source_url")
            or asset.get("generated_by")
        )
    ):
        raise ValueError("Reference provenance incomplete")

    if asset.get("rights_status") == "GENERATED" and not (
        asset.get("generated_by") and asset.get("model")
    ):
        raise ValueError("Generated reference provenance incomplete")

    digest = file_sha256(reference)

    if digest != asset.get("sha256"):
        raise ValueError("Reference SHA256 mismatch")

    request = build_i2v_request(
        request_id,
        prompt,
        reference,
        seed=seed,
    )

    if request["reference_image"]["sha256"] != digest:
        raise ValueError("Reference changed")

    binding = {
        "episode_id": episode.name,
        "scene_id": scene_id,
        "scene_sha256": canonical_sha256(scene),
        "reference_file": relative.as_posix(),
        "reference_sha256": digest,
        "asset_id": asset["asset_id"],
        "provenance_sha256": canonical_sha256(asset),
        "request_sha256": request["request_sha256"],
    }

    return {
        "status": "PREPARED_FOR_HUMAN_REVIEW",
        "binding": binding,
        "binding_sha256": canonical_sha256(binding),
        "request": request,
        "artistic_status": "NOT_ASSESSED",
        "commercial_status": "PENDING_FULL_VERIFICATION",
        "dispatch_authorized": False,
        "production_authorized": False,
        "publication_eligible": False,
    }

def stage_image_first(
    scene,
    episode_dir,
    reference_file,
    request_id,
    prompt,
    output_dir,
    *,
    seed=42,
):
    """Stage a validated I2V request without executing it."""

    import json
    import shutil

    from .colab_bridge import (
        validate_reference_image,
        write_request,
    )

    prepared = prepare_image_first(
        scene,
        episode_dir,
        reference_file,
        request_id,
        prompt,
        seed=seed,
    )

    request = prepared["request"]

    source = (
        Path(episode_dir).resolve()
        / prepared["binding"]["reference_file"]
    )

    destination = Path(output_dir) / request_id
    destination.mkdir(parents=True, exist_ok=False)

    try:
        reference = (
            destination
            / request["reference_image"]["file"]
        )

        with source.open("rb") as src:
            with reference.open("xb") as dst:
                shutil.copyfileobj(src, dst)

        validate_reference_image(request, reference)

        request_path = write_request(
            request,
            destination,
        )

        binding_path = destination / "scene-binding.json"

        with binding_path.open(
            "x",
            encoding="utf-8",
        ) as stream:
            json.dump(
                prepared,
                stream,
                indent=2,
                ensure_ascii=False,
            )

    except Exception:
        shutil.rmtree(destination)
        raise

    return {
        **prepared,
        "status": "STAGED_FOR_HUMAN_REVIEW",
        "directory": str(destination),
        "request_file": str(request_path),
        "reference_file": str(reference),
        "binding_file": str(binding_path),
    }
