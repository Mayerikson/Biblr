"""Prepare registered visual references for experimental I2V."""

from pathlib import Path

from .asset_registry import load_registry, RIGHTS
from .colab_bridge import (
    MODEL_ID,
    MODELS,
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
    model=None,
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
        model=model or MODEL_ID,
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
    model=None,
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
        model=model,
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


STAGED_FILES_LIMIT = 256 * 1024
GPU_TECHNIQUES = ("image_to_video", "text_to_video")


def _blocked(plan, reason):
    return {
        **plan,
        "status": "BLOCKED",
        "reason": reason,
        "technique": None,
        "staged": None,
    }


def plan_scene_execution(
    scene,
    requests,
    registry,
    *,
    narrative_profile,
    episode_dir,
    output_dir,
    reference_file=None,
    request_id=None,
    prompt=None,
    seed=42,
    scene_seconds=None,
    available=(),
    gpu_available=None,
    evidence_root=None,
    evidence_digests=(),
    dataset_version=None,
    now=None,
):
    """Connect the narrative recommendation to a staged, unexecuted request.

    Selection stays in recommend_directed_scene and the existing router. This
    function only proves the inputs, attaches advisory evidence and stages the
    I2V request when that route is the one recommended. It never dispatches.
    """

    from dataclasses import replace
    from datetime import datetime, timezone
    from math import isfinite

    from .audiovisual_feasibility import recommend_directed_scene
    from .colab_bridge import build_request
    from .multimodal.evidence_preview import preview_with_evidence

    if "reference_image" in available:
        raise ValueError("Reference must be supplied as a registered file")

    if scene_seconds is not None and (
        isinstance(scene_seconds, bool)
        or not isinstance(scene_seconds, (int, float))
        or not isfinite(scene_seconds)
        or scene_seconds <= 0
    ):
        raise ValueError("Invalid scene duration")

    # One instant for both routing passes, so they cannot disagree on expiry.
    now = now or datetime.now(timezone.utc)
    declared = tuple(available)

    if reference_file is not None:
        # Raises on missing, altered or unlicensed references.
        prepare_image_first(
            scene, episode_dir, reference_file, request_id, prompt, seed=seed,
        )
        declared += ("reference_image",)

    def recommend(gpu):
        return recommend_directed_scene(
            scene,
            requests,
            registry,
            narrative_profile=narrative_profile,
            available=declared,
            gpu_available=gpu,
            now=now,
        )

    recommendation = recommend(gpu_available)
    rejected = []

    if recommendation["recommended_technique"] in GPU_TECHNIQUES:
        contract = build_request("probe", "probe")
        reason = None

        if recommendation["recommended_technique"] != "image_to_video":
            reason = "scene_binding_requires_reference_image"
        elif (
            recommendation["recommended_provider"] != contract["provider"]
            or recommendation["recommended_model"] not in MODELS
        ):
            reason = "no_operational_executor_for_model"
        elif (
            scene_seconds is not None
            and scene_seconds > contract["frames"] / contract["fps"]
        ):
            reason = "generated_clip_shorter_than_scene"

        if reason:
            rejected.append({
                "technique": recommendation["recommended_technique"],
                "provider_id": recommendation["recommended_provider"],
                "model_id": recommendation["recommended_model"],
                "reason": reason,
            })
            recommendation = recommend(False)

    technique = recommendation["recommended_technique"]

    plan = {
        "scene_id": scene.get("id"),
        "recommendation": recommendation,
        "rejected_routes": rejected,
        "evidence": [],
        "evidence_status": "INSUFFICIENT_DATA",
        "artistic_status": "NOT_ASSESSED",
        "automatic_promotion": False,
        "dispatch_authorized": False,
        "production_authorized": False,
        "publication_eligible": False,
    }

    if technique is None:
        return _blocked(plan, "no_eligible_route")

    if evidence_root is not None:
        selected = next(r for r in requests if r.operation == technique)
        advisory = preview_with_evidence(
            replace(
                selected,
                currency="BRL",
                require_commercial_use=True,
                allow_verified_zero_cost=True,
            ),
            registry,
            evidence_root,
            evidence_digests,
            dataset_version=dataset_version,
            now=now,
        )
        plan["evidence"] = advisory["evidence"]
        plan["evidence_status"] = advisory["evidence_status"]

    if technique != "image_to_video":
        return {
            **plan,
            "status": "LOCAL_ROUTE_READY_FOR_HUMAN_REVIEW",
            "reason": "existing_renderer_route",
            "technique": technique,
            "staged": None,
        }

    return {
        **plan,
        "status": "STAGED_FOR_HUMAN_REVIEW",
        "reason": "manual_execution_required",
        "technique": technique,
        "staged": stage_image_first(
            scene,
            episode_dir,
            reference_file,
            request_id,
            prompt,
            output_dir,
            seed=seed,
            model=recommendation["recommended_model"],
        ),
    }


def _read_staged_json(path):
    import json

    path = Path(path)

    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Invalid staged file: {path.name}")

    with path.open("rb") as stream:
        payload = stream.read(STAGED_FILES_LIMIT + 1)

    if len(payload) > STAGED_FILES_LIMIT:
        raise ValueError(f"Staged file too large: {path.name}")

    return json.loads(payload)


def _extract_return(package, request_id, directory):
    """Extract exactly the MP4 and its report, with bounded sizes."""

    import zipfile

    from .colab_bridge import MAX_VIDEO_BYTES

    limits = {
        request_id + ".mp4": MAX_VIDEO_BYTES,
        request_id + ".json": STAGED_FILES_LIMIT,
    }
    package = Path(package)

    if package.is_symlink() or not package.is_file():
        raise ValueError("Invalid return package")

    try:
        with zipfile.ZipFile(package) as archive:
            names = [item.filename for item in archive.infolist()]

            if len(names) != len(limits) or set(names) != set(limits):
                raise ValueError("Unexpected return package contents")

            for name, limit in limits.items():
                remaining = limit
                with archive.open(name) as src:
                    with (directory / name).open("xb") as dst:
                        while chunk := src.read(1024 * 1024):
                            remaining -= len(chunk)
                            if remaining < 0:
                                raise ValueError("Return file too large")
                            dst.write(chunk)
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        raise ValueError("Corrupted return package") from exc

    return (
        directory / (request_id + ".mp4"),
        directory / (request_id + ".json"),
    )


def accept_image_first_return(
    scene,
    episode_dir,
    stage_dir,
    package,
    *,
    model_license="",
    license_evidence="",
):
    """Validate a returned clip and register it against its original scene.

    Registration is provenance, not approval: the clip still has to pass
    route_binding and human review before the renderer may use it.
    """

    import shutil
    from tempfile import TemporaryDirectory

    from .asset_registry import add_asset
    from .colab_probe import validate_local_video

    episode = Path(episode_dir).resolve()
    stage = Path(stage_dir)
    staged = _read_staged_json(stage / "scene-binding.json")

    try:
        binding = staged["binding"]
        request = staged["request"]
        request_id = request["request_id"]
        expected = prepare_image_first(
            scene,
            episode,
            binding["reference_file"],
            request_id,
            request["prompt"],
            seed=request["seed"],
            model=request["model"],
        )
    except (KeyError, TypeError) as exc:
        raise ValueError("Invalid scene binding") from exc

    # Rebuilding from the current scene and registry detects any change since
    # staging: scene, reference bytes, provenance, prompt, seed or contract.
    if (
        expected["binding"] != binding
        or expected["binding_sha256"] != staged.get("binding_sha256")
        or expected["request"] != request
        or _read_staged_json(stage / (request_id + ".json")) != request
    ):
        raise ValueError("Scene binding no longer matches")

    result = {
        "scene_id": binding["scene_id"],
        "request_id": request_id,
        "binding_sha256": staged["binding_sha256"],
        "artistic_status": "NOT_ASSESSED",
        "automatic_promotion": False,
        "dispatch_authorized": False,
        "production_authorized": False,
        "publication_eligible": False,
    }

    with TemporaryDirectory(prefix="biblr-i2v-return-") as temporary:
        video, report_path = _extract_return(
            package, request_id, Path(temporary),
        )
        report = _read_staged_json(report_path)

        if not isinstance(report, dict):
            raise ValueError("Invalid return report")

        validation = validate_local_video(request, report, video)
        conditioning = report.get("conditioning_evidence")

        if (
            not isinstance(conditioning, dict)
            or conditioning.get("reference_sha256")
            != binding["reference_sha256"]
        ):
            raise ValueError("Return lacks conditioning evidence")

        result.update(
            technical_status=validation["technical_status"],
            video_sha256=validation["video_sha256"],
            duration_seconds=validation["duration"],
            generation_seconds=report.get("generation_seconds"),
            peak_gpu_gib=report.get("peak_gpu_gib"),
        )

        if not model_license.strip() or not license_evidence.strip():
            # Nothing is written, so the same package can be retried.
            return {
                **result,
                "status": "BLOCKED",
                "reason": "model_license_evidence_required",
                "native_clip": None,
                "asset_id": None,
            }

        relative = f"videos/cena_{binding['scene_id']:03d}_{request_id}.mp4"
        target = episode / relative
        target.parent.mkdir(exist_ok=True)

        if target.parent.is_symlink():
            raise ValueError("Invalid episode video directory")

        with video.open("rb") as src, target.open("xb") as dst:
            try:
                shutil.copyfileobj(src, dst)
                dst.flush()
                if file_sha256(target) != validation["video_sha256"]:
                    raise ValueError("Video changed during registration")
                source = next(
                    item for item in load_registry(episode)["assets"]
                    if item["asset_id"] == binding["asset_id"]
                )
                asset = add_asset(
                    episode,
                    file=relative,
                    kind="video",
                    license_name=model_license,
                    evidence=(
                        f"{license_evidence.strip()} | "
                        f"request_sha256={request['request_sha256']} | "
                        f"derived_from={source['asset_id']} "
                        f"({source['license']}; {source['creator']}; "
                        f"{source['source_url'] or source['generated_by']})"
                    ),
                    rights_status="GENERATED",
                    generated_by=request["provider"],
                    model=request["model"],
                )
            except Exception:
                dst.close()
                target.unlink()
                raise

    return {
        **result,
        "status": "REGISTERED_FOR_HUMAN_REVIEW",
        "reason": "route_binding_authorization_required",
        "native_clip": relative,
        "asset_id": asset["asset_id"],
    }
