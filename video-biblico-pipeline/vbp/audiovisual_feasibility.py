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
