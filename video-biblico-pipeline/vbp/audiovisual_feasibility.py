"""Read-only audiovisual route preview; never dispatches or approves media."""
from dataclasses import replace
from decimal import Decimal
from .asset_preparation import plan_asset_preparation
from .multimodal.contracts import DecisionStatus
from .multimodal.router import decide_route


def preview_audiovisual(request, registry, *, available=(), now=None,
                        workload_seconds=None, deadline_seconds=None):
    if request.capability != "video_production":
        raise ValueError("video_production capability required")
    assets = plan_asset_preparation(request.operation, available)
    policy = replace(request, currency="BRL", require_commercial_use=True,
                     allow_verified_zero_cost=True)
    decision = decide_route(policy, registry, now=now,
                            workload_seconds=workload_seconds,
                            deadline_seconds=deadline_seconds)
    status = decision.status.value
    reason = decision.reason
    if decision.status is DecisionStatus.PASS:
        if decision.currency != "BRL" or decision.estimated_cost != Decimal("0"):
            status, reason = "BLOCKED", "zero_cost_required"
        elif assets["missing"]:
            status, reason = "BLOCKED", "missing_asset_declarations"
        else:
            status = "READY_FOR_HUMAN_REVIEW"
    return {"status": status, "reason": reason,
            "provider_id": decision.provider_id, "model_id": decision.model_id,
            "assets": assets, "quota_status": "NOT_ASSESSED",
            "artistic_status": "NOT_ASSESSED", "dispatch_authorized": False,
            "publication_eligible": False}


def prepare_native_scene(scene, request, registry, episode_dir, relative, *,
                         available=(), now=None, workload_seconds=None,
                         deadline_seconds=None):
    """Prepare a review-only scene proposal; never dispatch or modify a storyboard."""
    from copy import deepcopy
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from .native_clip import stage_native_clip
    from .asset_registry import load_registry

    if request.operation not in ("text_to_video", "image_to_video", "stock_video"):
        raise ValueError("route does not produce a native video clip")
    if any(k in scene for k in ("native_clip", "layered_motion", "character_motion",
                                "character_rigging", "multi_character_rigging")):
        raise ValueError("scene already has an explicit visual mode")
    route = preview_audiovisual(request, registry, available=available, now=now,
                                workload_seconds=workload_seconds,
                                deadline_seconds=deadline_seconds)
    result = {"route": route, "scene": None, "dispatch_authorized": False,
              "publication_eligible": False}
    if route["status"] != "READY_FOR_HUMAN_REVIEW":
        return result
    with TemporaryDirectory(prefix="biblr-native-route-") as staging:
        asset = stage_native_clip(episode_dir, relative, Path(staging) / "native.mp4")
    entries = [entry for entry in load_registry(Path(episode_dir))["assets"]
               if entry.get("file") == relative and entry.get("sha256") == asset["sha256"]]
    if len(entries) != 1:
        raise ValueError("native route provenance changed")
    entry = entries[0]
    if request.operation != "stock_video" and (
        entry.get("rights_status") != "GENERATED"
        or entry.get("generated_by") != route["provider_id"]
        or entry.get("model") != route["model_id"]
    ):
        raise ValueError("native clip does not match selected provider and model")
    proposal = deepcopy(scene)
    proposal["native_clip"] = relative
    result.update(scene=proposal, asset=asset, status="READY_FOR_HUMAN_REVIEW")
    return result


def preview_directed_scene(scene, requests, registry, *, available=(), now=None,
                           workload_seconds=None, deadline_seconds=None):
    """Compare explicit technique candidates without guessing artistic suitability."""
    from .storyboard import apply_cinematic_direction
    direction = scene.get("cinematic_direction")
    if not isinstance(direction, dict):
        raise ValueError("cinematic direction required")
    validated = apply_cinematic_direction({}, {
        k: v for k, v in direction.items() if k != "review_status"
    })["cinematic_direction"]
    if not isinstance(requests, (list, tuple)) or not 1 <= len(requests) <= 9:
        raise ValueError("one to nine technique candidates required")
    operations = [request.operation for request in requests]
    if len(set(operations)) != len(operations):
        raise ValueError("duplicate technique candidate")
    if len({request.task_id for request in requests}) != 1:
        raise ValueError("candidates must describe the same task")
    candidates = []
    for request in requests:
        preview = preview_audiovisual(request, registry, available=available,
            now=now, workload_seconds=workload_seconds, deadline_seconds=deadline_seconds)
        candidates.append({"technique": request.operation, **preview})
    return {"scene_id": scene.get("id"), "direction": validated,
            "candidates": candidates, "selected_technique": None,
            "status": "READY_FOR_HUMAN_REVIEW" if any(
                c["status"] == "READY_FOR_HUMAN_REVIEW" for c in candidates
            ) else "BLOCKED", "artistic_status": "NOT_ASSESSED",
            "dispatch_authorized": False, "publication_eligible": False}


def preview_episode_routes(board, requests_by_scene, registry, *,
                           assets_by_scene=None, now=None):
    """Bounded review plan; no aggregate budget or deadline certification."""
    scenes = board.get("cenas") if isinstance(board, dict) else None
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= 120:
        raise ValueError("invalid episode scenes")
    ids = [scene.get("id") for scene in scenes]
    if any(type(i) is not int or i < 1 for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("invalid or duplicate scene ids")
    if not isinstance(requests_by_scene, dict) or set(requests_by_scene) != set(ids):
        raise ValueError("candidate coverage must match storyboard")
    assets = {} if assets_by_scene is None else assets_by_scene
    if not isinstance(assets, dict) or not set(assets).issubset(ids):
        raise ValueError("unknown scene asset declarations")
    plans = []
    for scene in scenes:
        i = scene["id"]
        plans.append(preview_directed_scene(scene, requests_by_scene[i], registry,
                                           available=assets.get(i, ()), now=now))
    blocked = [p["scene_id"] for p in plans if p["status"] == "BLOCKED"]
    return {"scenes": plans, "blocked_scene_ids": blocked,
            "status": "BLOCKED" if blocked else "READY_FOR_HUMAN_REVIEW",
            "aggregate_budget_status": "NOT_ASSESSED",
            "continuity_status": "NOT_ASSESSED", "deadline_status": "NOT_ASSESSED",
            "dispatch_authorized": False, "publication_eligible": False}
# Narrative recommendation: advisory only.
# Reuses existing feasibility and benchmark policies.

NARRATIVE_TECHNIQUES = {
    "documentary_preservation": (
        "layered_2d",
        "stock_video",
    ),
    "environment_exploration": (
        "image_to_video",
        "stock_video",
        "layered_2d",
        "text_to_video",
    ),
    "character_continuity": (
        "image_to_video",
        "rigged_2d",
        "character_2d",
        "3d",
    ),
    "character_interaction": (
        "image_to_video",
        "multi_rig_2d",
        "3d",
    ),
    "original_environment": (
        "text_to_video",
        "image_to_video",
        "3d",
    ),
    "information_explanation": (
        "motion_graphics",
        "layered_2d",
    ),
}


def recommend_directed_scene(
    scene,
    requests,
    registry,
    *,
    narrative_profile,
    available=(),
    gpu_available=None,
    now=None,
    workload_seconds=None,
    deadline_seconds=None,
):
    """Recommend a technique without authorizing execution."""

    if narrative_profile not in NARRATIVE_TECHNIQUES:
        raise ValueError("unknown narrative profile")

    if gpu_available is not None and type(gpu_available) is not bool:
        raise ValueError("invalid GPU availability")

    preview = preview_directed_scene(
        scene,
        requests,
        registry,
        available=available,
        now=now,
        workload_seconds=workload_seconds,
        deadline_seconds=deadline_seconds,
    )

    priorities = NARRATIVE_TECHNIQUES[narrative_profile]

    candidates = {
        item["technique"]: item
        for item in preview["candidates"]
    }

    preferred = next(
        (op for op in priorities if op in candidates),
        None,
    )

    recommended = None

    for operation in priorities:
        item = candidates.get(operation)

        if item is None:
            continue

        if item["status"] != "READY_FOR_HUMAN_REVIEW":
            continue

        # Conservative policy for the local pilot.
        if operation in ("image_to_video", "text_to_video"):
            if gpu_available is not True:
                continue

        recommended = item
        break

    return {
        **preview,
        "narrative_profile": narrative_profile,
        "preferred_technique": preferred,
        "recommended_technique": (
            recommended["technique"]
            if recommended else None
        ),
        "recommended_provider": (
            recommended["provider_id"]
            if recommended else None
        ),
        "recommended_model": (
            recommended["model_id"]
            if recommended else None
        ),
        "recommendation_status": (
            "READY_FOR_HUMAN_REVIEW"
            if recommended else "NO_ELIGIBLE_RECOMMENDATION"
        ),
        "gpu_available": gpu_available,
        "fallback_used": (
            recommended is not None
            and recommended["technique"] != preferred
        ),
        "automatic_promotion": False,
        "dispatch_authorized": False,
        "production_authorized": False,
        "publication_eligible": False,
    }
