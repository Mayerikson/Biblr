"""Declaration-level continuity audit for recurring DSS001 entities.

This module detects metadata drift only. It does not inspect pixels, infer identity,
prove historical accuracy, or authorize automatic correction.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

ENTITY_TYPES = ("characters", "locations", "artifacts")
IDENTITY_FIELDS = ("description", "provenance", "inference_basis", "evidence_ref", "reviewer", "approval_ref")


class ContinuityAuditError(ValueError):
    """The Visual Bible cannot be safely audited."""


def audit_continuity(bible: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(bible, Mapping):
        raise ContinuityAuditError("Bíblia Visual deve ser um objeto")
    if bible.get("schema_version") != "biblr.visual_bible.v1":
        raise ContinuityAuditError("schema_version incompatível")
    scenes = bible.get("scenes")
    if not isinstance(scenes, Sequence) or isinstance(scenes, (str, bytes)) or not scenes:
        raise ContinuityAuditError("scenes deve conter ao menos uma cena")

    occurrences: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    seen_scenes: set[int] = set()
    for index, scene in enumerate(scenes):
        if not isinstance(scene, Mapping):
            raise ContinuityAuditError(f"scenes[{index}] deve ser um objeto")
        scene_id = scene.get("scene_id")
        if type(scene_id) is not int or scene_id < 1 or scene_id in seen_scenes:
            raise ContinuityAuditError(f"scenes[{index}]/scene_id inválido ou duplicado")
        seen_scenes.add(scene_id)
        continuity = scene.get("continuity")
        if not isinstance(continuity, Mapping):
            raise ContinuityAuditError(f"scenes[{index}]/continuity deve ser um objeto")
        for entity_type in ENTITY_TYPES:
            entries = continuity.get(entity_type)
            if not isinstance(entries, Sequence) or isinstance(entries, (str, bytes)):
                raise ContinuityAuditError(f"scenes[{index}]/continuity/{entity_type} deve ser uma lista")
            local_ids: set[str] = set()
            for entity_index, entity in enumerate(entries):
                field = f"scenes[{index}]/continuity/{entity_type}[{entity_index}]"
                if not isinstance(entity, Mapping):
                    raise ContinuityAuditError(f"{field} deve ser um objeto")
                entity_id = entity.get("entity_id")
                if not isinstance(entity_id, str) or not entity_id.strip():
                    raise ContinuityAuditError(f"{field}/entity_id inválido")
                if entity_id in local_ids:
                    raise ContinuityAuditError(f"{field}/entity_id duplicado na cena")
                local_ids.add(entity_id)
                provenance = entity.get("provenance")
                if provenance not in {"OBSERVED", "INFERRED", "APPROVED"}:
                    raise ContinuityAuditError(f"{field}/provenance inválida")
                required_provenance_field = {
                    "OBSERVED": "evidence_ref",
                    "INFERRED": "inference_basis",
                    "APPROVED": "reviewer",
                }[provenance]
                if not isinstance(entity.get(required_provenance_field), str) or not entity[required_provenance_field].strip():
                    raise ContinuityAuditError(f"{field}/{required_provenance_field} ausente")
                if provenance == "APPROVED" and (
                    not isinstance(entity.get("approval_ref"), str) or not entity["approval_ref"].strip()
                ):
                    raise ContinuityAuditError(f"{field}/approval_ref ausente")
                description = entity.get("description")
                if not isinstance(description, str) or not description.strip():
                    raise ContinuityAuditError(f"{field}/description inválida")
                occurrences[(entity_type, entity_id)].append({
                    "scene_id": scene_id,
                    **{key: entity.get(key) for key in IDENTITY_FIELDS},
                })

    recurring = []
    findings = []
    for (entity_type, entity_id), records in sorted(occurrences.items()):
        if len(records) < 2:
            continue
        recurring.append({
            "entity_type": entity_type,
            "entity_id": entity_id,
            "scene_ids": [row["scene_id"] for row in records],
            "occurrence_count": len(records),
        })
        drift = {}
        for key in IDENTITY_FIELDS:
            values = [row.get(key) for row in records]
            normalized = [value.strip() if isinstance(value, str) else value for value in values]
            if len({repr(value) for value in normalized}) > 1:
                drift[key] = [
                    {"scene_id": row["scene_id"], "value": row.get(key)}
                    for row in records
                ]
        if drift:
            findings.append({
                "finding_id": f"CONT-{entity_type}-{entity_id}",
                "severity": "REVIEW_REQUIRED",
                "entity_type": entity_type,
                "entity_id": entity_id,
                "scene_ids": [row["scene_id"] for row in records],
                "metadata_drift": drift,
                "message": "A mesma entidade possui declarações divergentes entre cenas; revisar a identidade antes de aprovar continuidade.",
                "automatic_correction_allowed": False,
            })

    status = "REVIEW_REQUIRED" if findings else (
        "DECLARATIONS_CONSISTENT" if recurring else "NOT_ASSESSED"
    )
    return {
        "schema_version": "biblr.continuity_audit.v1",
        "episode_id": bible.get("episode_id"),
        "visual_bible_version": bible.get("version"),
        "status": status,
        "scene_count": len(scenes),
        "recurring_entity_count": len(recurring),
        "finding_count": len(findings),
        "recurring_entities": recurring,
        "findings": findings,
        "visual_inspection_performed": False,
        "historical_accuracy_assessed": False,
        "automatic_correction_allowed": False,
        "production_approval": False,
        "limitations": [
            "A auditoria compara somente metadados declarados na Bíblia Visual.",
            "DECLARATIONS_CONSISTENT não significa continuidade visual aprovada.",
            "A comparação de imagens renderizadas, aparência, iluminação e geografia exige assets reais e revisão visual.",
            "Nenhuma divergência é corrigida automaticamente."
        ],
    }



def audit_storyboard_characters(board: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(board, Mapping) or not isinstance(board.get("cenas"), list) or not board["cenas"]:
        raise ContinuityAuditError("invalid storyboard")
    records = defaultdict(list)
    seen = set()
    for scene in board["cenas"]:
        if not isinstance(scene, Mapping):
            raise ContinuityAuditError("invalid scene")
        sid = scene.get("id")
        if type(sid) is not int or sid < 1 or sid in seen:
            raise ContinuityAuditError("invalid scene id")
        seen.add(sid)
        chars = scene.get("personagens", [])
        if not isinstance(chars, list):
            raise ContinuityAuditError("invalid characters")
        local = set()
        for char in chars:
            if not isinstance(char, Mapping):
                raise ContinuityAuditError("invalid character")
            cid = char.get("id")
            if not isinstance(cid, str) or not cid.strip() or cid in local:
                raise ContinuityAuditError("invalid character id")
            local.add(cid)
            records[cid].append({"scene_id": sid, "description": char.get("descricao"), "seed": char.get("seed")})
    findings = []
    recurring = 0
    for cid, rows in sorted(records.items()):
        recurring += int(len(rows) > 1)
        for field in ("description", "seed"):
            values = [row[field] for row in rows]
            invalid = any(not isinstance(v, str) or not v.strip() for v in values) if field == "description" else any(type(v) is not int or v < 0 for v in values)
            if invalid or len({repr(v) for v in values}) > 1:
                findings.append({"character_id": cid, "field": field, "occurrences": rows, "reason": "missing_or_invalid" if invalid else "identity_drift"})
    return {"status": "REVIEW_REQUIRED" if findings else ("DECLARATIONS_CONSISTENT" if recurring else "NOT_ASSESSED"), "recurring_character_count": recurring, "findings": findings, "visual_inspection_performed": False, "production_approval": False}


def plan_visual_continuity_review(bible: Mapping[str, Any]) -> dict[str, Any]:
    audit = audit_continuity(bible)
    comparisons = []
    for entity in audit["recurring_entities"]:
        scenes = entity["scene_ids"]
        for target in scenes[1:]:
            comparisons.append({"entity_id": entity["entity_id"], "entity_type": entity["entity_type"], "reference_scene_id": scenes[0], "target_scene_id": target, "status": "NOT_ASSESSED"})
    return {"episode_id": audit["episode_id"], "visual_bible_version": audit["visual_bible_version"], "metadata_status": audit["status"], "comparisons": comparisons, "comparison_count": len(comparisons), "visual_inspection_performed": False, "production_approval": False}
