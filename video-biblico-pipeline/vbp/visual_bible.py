"""Versioned Visual Bible and per-scene continuity quality gate.

This module validates declared visual decisions and provenance. It does not
infer historical truth, generate assets, or authorize automatic correction.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from .storyboard import SHOT_MOTION, SUPPORTED_MOTIONS

SCHEMA_VERSION = "biblr.visual_bible.v1"
PROVENANCE = {"OBSERVED", "INFERRED", "APPROVED"}
CHECK_STATUSES = {"PASS", "WARN", "FAIL", "NOT_ASSESSED"}
REQUIRED_CHECKS = (
    "visual_identity",
    "scene_composition",
    "continuity",
    "historical_accuracy",
    "rights",
)
VISUAL_CATEGORIES = {
    "visualizacao_geografica",
    "representacao_de_conservacao",
    "representacao_de_artefato",
    "reconstrucao_artistica",
    "paisagem_historica",
    "ilustracao_narrativa",
}


class VisualBibleError(ValueError):
    """The Visual Bible is malformed or contradicts its declared storyboard."""


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise VisualBibleError(f"{field} deve ser texto não vazio")
    return value.strip()


def _positive_id(value: Any, field: str) -> int:
    if type(value) is not int or value < 1:
        raise VisualBibleError(f"{field} deve ser inteiro positivo")
    return value


def _validate_provenance(item: Mapping[str, Any], field: str) -> dict[str, Any]:
    provenance = item.get("provenance")
    if not isinstance(provenance, str) or provenance not in PROVENANCE:
        raise VisualBibleError(f"{field}/provenance inválida")
    result = {
        "provenance": provenance,
        "description": _text(item.get("description"), f"{field}/description"),
    }
    if provenance == "OBSERVED":
        result["evidence_ref"] = _text(item.get("evidence_ref"), f"{field}/evidence_ref")
    elif provenance == "INFERRED":
        result["inference_basis"] = _text(item.get("inference_basis"), f"{field}/inference_basis")
    else:
        result["reviewer"] = _text(item.get("reviewer"), f"{field}/reviewer")
        result["approval_ref"] = _text(item.get("approval_ref"), f"{field}/approval_ref")
    return result


def _validate_reference(reference: Any, field: str) -> dict[str, Any]:
    if not isinstance(reference, Mapping):
        raise VisualBibleError(f"{field} deve ser um objeto")
    provenance = _validate_provenance(reference, field)
    license_status = reference.get("license_status")
    if not isinstance(license_status, str) or license_status not in {"CLEAR", "PENDING", "RESTRICTED", "NOT_APPLICABLE"}:
        raise VisualBibleError(f"{field}/license_status inválido")
    license_evidence_ref = reference.get("license_evidence_ref")
    if license_evidence_ref is not None:
        license_evidence_ref = _text(
            license_evidence_ref, f"{field}/license_evidence_ref"
        )
    license_rationale = reference.get("license_rationale")
    if license_rationale is not None:
        license_rationale = _text(license_rationale, f"{field}/license_rationale")
    return {
        "reference_id": _text(reference.get("reference_id"), f"{field}/reference_id"),
        "source": _text(reference.get("source"), f"{field}/source"),
        "role": _text(reference.get("role"), f"{field}/role"),
        **provenance,
        "license_status": license_status,
        "license_evidence_ref": license_evidence_ref,
        "license_rationale": license_rationale,
    }


def _validate_check(
    check: Any,
    field: str,
    known_reference_ids: set[str],
) -> dict[str, Any]:
    if not isinstance(check, Mapping):
        raise VisualBibleError(f"{field} deve ser um objeto")
    status = check.get("status")
    if not isinstance(status, str) or status not in CHECK_STATUSES:
        raise VisualBibleError(f"{field}/status inválido")
    raw_reference_ids = check.get("reference_ids", [])
    if (
        not isinstance(raw_reference_ids, Sequence)
        or isinstance(raw_reference_ids, (str, bytes))
    ):
        raise VisualBibleError(f"{field}/reference_ids deve ser uma lista")
    reference_ids = [
        _text(reference_id, f"{field}/reference_ids")
        for reference_id in raw_reference_ids
    ]
    if len(reference_ids) != len(set(reference_ids)):
        raise VisualBibleError(f"{field}/reference_ids duplicado")
    unknown = sorted(set(reference_ids) - known_reference_ids)
    if unknown:
        raise VisualBibleError(
            f"{field}/reference_ids desconhecido: {', '.join(unknown)}"
        )
    return {
        "check_id": _text(check.get("check_id"), f"{field}/check_id"),
        "status": status,
        "rationale": _text(check.get("rationale"), f"{field}/rationale"),
        "evidence": _text(check.get("evidence"), f"{field}/evidence"),
        "reference_ids": reference_ids,
    }



def validate_character_bible(entries: Any) -> dict[str, dict[str, Any]]:
    """Validate optional, technique-neutral character identity declarations."""
    if not isinstance(entries, list) or not entries:
        raise VisualBibleError("character_bible deve conter personagens")
    result = {}
    for entry in entries:
        if not isinstance(entry, Mapping):
            raise VisualBibleError("character_bible: personagem inválido")
        entity_id = _text(entry.get("entity_id"), "character_bible/entity_id")
        if entity_id in result:
            raise VisualBibleError("character_bible/entity_id duplicado")
        identity = {
            key: _text(entry.get(key), f"character_bible/{key}")
            for key in ("identity_version", "appearance", "wardrobe_version", "wardrobe")
        }
        result[entity_id] = {"entity_id": entity_id, **identity}
    return result


def evaluate_visual_bible(
    bible: Mapping[str, Any],
    storyboard_scene_ids: Sequence[int] | None = None,
) -> dict[str, Any]:
    """Validate visual identity, scene coverage, provenance and non-auto-fix gates."""
    if not isinstance(bible, Mapping):
        raise VisualBibleError("Bíblia Visual deve ser um objeto")
    if bible.get("schema_version") != SCHEMA_VERSION:
        raise VisualBibleError("schema_version incompatível")
    episode_id = _text(bible.get("episode_id"), "episode_id")
    version = _text(bible.get("version"), "version")
    style = bible.get("visual_identity")
    if not isinstance(style, Mapping):
        raise VisualBibleError("visual_identity deve ser um objeto")
    visual_identity = {
        key: _text(style.get(key), f"visual_identity/{key}")
        for key in ("medium", "palette", "lighting", "texture", "aspect_ratio", "style_reference")
    }

    raw_identity_provenance = bible.get("visual_identity_provenance")
    if not isinstance(raw_identity_provenance, Mapping):
        raise VisualBibleError("visual_identity_provenance deve ser um objeto")
    if set(raw_identity_provenance) != set(visual_identity):
        raise VisualBibleError("visual_identity_provenance deve cobrir todos os atributos visuais")
    visual_identity_provenance = {
        key: _validate_provenance(raw_identity_provenance[key], f"visual_identity_provenance/{key}")
        for key in visual_identity
    }

    character_bible = (validate_character_bible(bible["character_bible"])
                       if "character_bible" in bible else None)
    raw_scenes = bible.get("scenes")
    if not isinstance(raw_scenes, Sequence) or isinstance(raw_scenes, (str, bytes)) or not raw_scenes:
        raise VisualBibleError("scenes deve conter ao menos uma cena")

    scenes = []
    seen_ids = set()
    for index, raw in enumerate(raw_scenes):
        field = f"scenes[{index}]"
        if not isinstance(raw, Mapping):
            raise VisualBibleError(f"{field} deve ser um objeto")
        scene_id = _positive_id(raw.get("scene_id"), f"{field}/scene_id")
        if scene_id in seen_ids:
            raise VisualBibleError(f"scene_id duplicado: {scene_id}")
        seen_ids.add(scene_id)
        category = raw.get("visual_category")
        if not isinstance(category, str) or category not in VISUAL_CATEGORIES:
            raise VisualBibleError(f"{field}/visual_category inválida")
        composition = raw.get("composition")
        if not isinstance(composition, Mapping):
            raise VisualBibleError(f"{field}/composition deve ser um objeto")
        shot = _text(composition.get("shot"), f"{field}/composition/shot")
        movement = _text(composition.get("movement"), f"{field}/composition/movement")
        if shot not in SHOT_MOTION or movement not in SUPPORTED_MOTIONS:
            raise VisualBibleError(
                f"{field}/composition contém plano ou movimento não suportado"
            )
        narrative_function = _text(raw.get("narrative_function"), f"{field}/narrative_function")

        continuity = raw.get("continuity")
        if not isinstance(continuity, Mapping):
            raise VisualBibleError(f"{field}/continuity deve ser um objeto")
        entities = {}
        for entity_type in ("characters", "locations", "artifacts"):
            entries = continuity.get(entity_type)
            if not isinstance(entries, Sequence) or isinstance(entries, (str, bytes)):
                raise VisualBibleError(f"{field}/continuity/{entity_type} deve ser uma lista")
            checked = []
            entity_ids = set()
            for entity_index, entity in enumerate(entries):
                entity_field = f"{field}/continuity/{entity_type}[{entity_index}]"
                if not isinstance(entity, Mapping):
                    raise VisualBibleError(f"{entity_field} deve ser um objeto")
                entity_id = _text(entity.get("entity_id"), f"{entity_field}/entity_id")
                if entity_id in entity_ids:
                    raise VisualBibleError(f"{entity_field}/entity_id duplicado")
                if entity_type == "characters" and character_bible is not None:
                    identity = character_bible.get(entity_id)
                    if identity is None:
                        raise VisualBibleError(f"{entity_field}/entity_id desconhecido")
                    for key in ("identity_version", "wardrobe_version"):
                        if entity.get(key) != identity[key]:
                            raise VisualBibleError(f"{entity_field}/{key} incompatível")
                entity_ids.add(entity_id)
                checked.append({
                    "entity_id": entity_id,
                    **_validate_provenance(entity, entity_field),
                    **({key: identity[key] for key in ("identity_version", "wardrobe_version")}
                       if entity_type == "characters" and character_bible is not None else {}),
                })
            entities[entity_type] = checked

        raw_references = raw.get("references")
        if not isinstance(raw_references, Sequence) or isinstance(raw_references, (str, bytes)):
            raise VisualBibleError(f"{field}/references deve ser uma lista")
        references = [
            _validate_reference(ref, f"{field}/references[{ref_index}]")
            for ref_index, ref in enumerate(raw_references)
        ]
        reference_ids = [ref["reference_id"] for ref in references]
        if len(reference_ids) != len(set(reference_ids)):
            raise VisualBibleError(f"{field}/reference_id duplicado")

        raw_checks = raw.get("checks")
        if not isinstance(raw_checks, Sequence) or isinstance(raw_checks, (str, bytes)):
            raise VisualBibleError(f"{field}/checks deve ser uma lista")
        known_reference_ids = set(reference_ids)
        checks = [
            _validate_check(
                check,
                f"{field}/checks[{check_index}]",
                known_reference_ids,
            )
            for check_index, check in enumerate(raw_checks)
        ]
        check_ids = [check["check_id"] for check in checks]
        if len(check_ids) != len(set(check_ids)):
            raise VisualBibleError(f"{field}/check_id duplicado")
        missing_checks = sorted(set(REQUIRED_CHECKS) - set(check_ids))
        unknown_checks = sorted(set(check_ids) - set(REQUIRED_CHECKS))
        if unknown_checks:
            raise VisualBibleError(f"{field}/checks desconhecidos: {', '.join(unknown_checks)}")
        status_values = {check["status"] for check in checks}
        checks_by_id = {check["check_id"]: check for check in checks}
        evidence_gaps = []

        historical_check = checks_by_id.get("historical_accuracy")
        if historical_check and historical_check["status"] == "PASS":
            historical_references = [
                ref for ref in references
                if ref["reference_id"] in historical_check["reference_ids"]
            ]
            if not historical_references or not any(
                ref["provenance"] in {"OBSERVED", "APPROVED"}
                for ref in historical_references
            ):
                evidence_gaps.append("historical_accuracy")

        rights_check = checks_by_id.get("rights")
        if rights_check and rights_check["status"] == "PASS":
            rights_reference_ids = set(rights_check["reference_ids"])
            if not references or rights_reference_ids != set(reference_ids):
                evidence_gaps.append("rights_reference_coverage")
            for ref in references:
                if (
                    ref["license_status"] == "CLEAR"
                    and not ref["license_evidence_ref"]
                ):
                    evidence_gaps.append(
                        f"rights_license_evidence:{ref['reference_id']}"
                    )
                if (
                    ref["license_status"] == "NOT_APPLICABLE"
                    and not ref["license_rationale"]
                ):
                    evidence_gaps.append(
                        f"rights_not_applicable_rationale:{ref['reference_id']}"
                    )

        evidence_gaps = sorted(set(evidence_gaps))
        if any(ref["license_status"] == "RESTRICTED" for ref in references):
            status = "FAIL"
        elif "FAIL" in status_values:
            status = "FAIL"
        elif missing_checks or "NOT_ASSESSED" in status_values or evidence_gaps:
            status = "NOT_ASSESSED"
        elif "WARN" in status_values or any(
            ref["license_status"] == "PENDING" for ref in references
        ):
            status = "WARN"
        else:
            status = "PASS"

        scenes.append({
            "scene_id": scene_id,
            "narrative_function": narrative_function,
            "visual_category": category,
            "composition": {"shot": shot, "movement": movement},
            "continuity": entities,
            "references": references,
            "checks": checks,
            "missing_checks": missing_checks,
            "evidence_gaps": evidence_gaps,
            "quality_gate": status,
            "automatic_correction_allowed": False,
        })

    missing_scene_ids = []
    extra_scene_ids = []
    if storyboard_scene_ids is not None:
        if (
            not isinstance(storyboard_scene_ids, Sequence)
            or isinstance(storyboard_scene_ids, (str, bytes))
            or not storyboard_scene_ids
            or any(type(scene_id) is not int or scene_id < 1 for scene_id in storyboard_scene_ids)
            or len(set(storyboard_scene_ids)) != len(storyboard_scene_ids)
        ):
            raise VisualBibleError("IDs do storyboard inválidos ou duplicados")
        storyboard_ids = set(storyboard_scene_ids)
        missing_scene_ids = sorted(storyboard_ids - seen_ids)
        extra_scene_ids = sorted(seen_ids - storyboard_ids)

    gates = [scene["quality_gate"] for scene in scenes]
    if "FAIL" in gates or extra_scene_ids:
        overall = "FAIL"
    elif missing_scene_ids or "NOT_ASSESSED" in gates:
        overall = "NOT_ASSESSED"
    elif "WARN" in gates:
        overall = "WARN"
    else:
        overall = "PASS"

    return {
        "schema_version": SCHEMA_VERSION,
        "episode_id": episode_id,
        "version": version,
        "status": overall,
        **({"character_bible": list(character_bible.values())}
           if character_bible is not None else {}),
        "scene_count": len(scenes),
        "storyboard_coverage": None if storyboard_scene_ids is None else {
            "storyboard_scene_count": len(storyboard_scene_ids),
            "visual_bible_scene_count": len(seen_ids),
            "missing_scene_ids": missing_scene_ids,
            "extra_scene_ids": extra_scene_ids,
            "complete": not missing_scene_ids and not extra_scene_ids,
        },
        "visual_identity": visual_identity,
        "visual_identity_provenance": visual_identity_provenance,
        "scenes": scenes,
        "automatic_correction_allowed": False,
        "publication_eligible": False,
        "limitations": [
            "Proveniência OBSERVED exige referência verificável; INFERRED exige base declarada.",
            "PROVENANCE APPROVED exige revisor e referência de aprovação explícitos.",
            "PASS indica somente que os checks declarados passaram; não comprova verdade histórica.",
            "Referências PENDING geram WARN; RESTRICTED gera FAIL.",
            "HISTORICAL_ACCURACY PASS exige referência OBSERVED ou APPROVED vinculada ao check.",
            "RIGHTS PASS exige cobertura de todas as referências e evidência de licença para cada item CLEAR.",
            "Sem referências ou evidência de licença, os gates correspondentes ficam NOT_ASSESSED.",
            "Nenhum gate gera imagens, altera cenas ou autoriza publicação automaticamente.",
        ],
    }
