"""Review-only binding of audiovisual routes to verified native assets."""

import hashlib
from dataclasses import asdict
from copy import deepcopy

from .action_authorization import (
    action_digest,
    canonical_payload,
)
from .audiovisual_feasibility import prepare_native_scene


TOOL_ID = "biblr.native_scene.bind"


def build_native_binding(
    scene,
    request,
    registry,
    episode_dir,
    relative,
    *,
    available=(),
    now=None,
):
    """Prepare a deterministic binding without dispatch or approval."""

    scene_id = scene.get("id")

    if type(scene_id) is not int or scene_id < 1:
        raise ValueError("Invalid scene id")

    original = deepcopy(scene)

    proposal = prepare_native_scene(
        original,
        request,
        registry,
        episode_dir,
        relative,
        available=available,
        now=now,
    )

    if proposal.get("status") != "READY_FOR_HUMAN_REVIEW":
        return {
            "status": "BLOCKED",
            "route": proposal["route"],
            "dispatch_authorized": False,
            "publication_eligible": False,
        }

    route = proposal["route"]
    asset = proposal["asset"]

    scene_hash = hashlib.sha256(
        canonical_payload(original).encode("utf-8")
    ).hexdigest()

    payload = {
        "schema_version": "1.0",
        "request": asdict(request),
        "available_assets": sorted(set(available)),
        "episode_id": episode_dir.name,
        "scene_id": scene_id,
        "scene_sha256": scene_hash,
        "task_id": request.task_id,
        "editorial_profile_id": request.editorial_profile_id,
        "idempotency_key": request.idempotency_key,
        "technique": request.operation,
        "provider_id": route["provider_id"],
        "model_id": route["model_id"],
        "asset_file": relative,
        "asset_sha256": asset["sha256"],
        "currency": "BRL",
        "estimated_cost": "0",
    }

    target = f"{episode_dir.name}/scene/{scene_id}"

    return {
        "status": "READY_FOR_HUMAN_REVIEW",
        "tool_id": TOOL_ID,
        "target": target,
        "payload": payload,
        "binding_sha256": action_digest(
            TOOL_ID, target, payload
        ),
        "scene": proposal["scene"],
        "asset": asset,
        "approval_status": "NOT_APPROVED",
        "artistic_status": "NOT_ASSESSED",
        "dispatch_authorized": False,
        "publication_eligible": False,
    }

def consume_native_binding(
    store,
    authorization_id,
    scene,
    request,
    registry,
    episode_dir,
    relative,
    *,
    available=(),
):
    """Revalidate a native binding and consume its exact authorization.

    This authorizes only the local binding, not external dispatch,
    production rendering or publication.
    """

    binding = build_native_binding(
        scene,
        request,
        registry,
        episode_dir,
        relative,
        available=available,
    )

    if binding["status"] != "READY_FOR_HUMAN_REVIEW":
        raise PermissionError("Native binding is blocked")

    authorization = store.consume(
        authorization_id,
        episode_id=episode_dir.name,
        tool_id=TOOL_ID,
        target=binding["target"],
        payload=binding["payload"],
    )

    return {
        **binding,
        "status": "BINDING_VERIFIED",
        "approval_status": authorization.status,
        "authorization_id": authorization.authorization_id,
        "approver_subject": authorization.approver_subject,
        "consumed_at": authorization.consumed_at,
        "production_authorized": False,
        "dispatch_authorized": False,
        "publication_eligible": False,
    }
