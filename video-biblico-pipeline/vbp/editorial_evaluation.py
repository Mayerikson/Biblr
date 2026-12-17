"""Versioned, explainable editorial evaluation contract.

Scores are diagnostic only. They never verify factual claims, rights, ethics,
or grant publication approval. Every report remains subject to human review.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
import hashlib
import json
from statistics import mean
from typing import Any

from .editorial_profiles import EditorialProfileError, load_profile

CONTRACT_VERSION = "biblr.editorial_evaluation.v2"
LEGACY_CONTRACT_VERSION = "biblr.editorial_evaluation.v1"
MAX_SEGMENTS = 500
CRITERIA = (
    "opening",
    "clarity",
    "progression",
    "coherence",
    "repetition",
    "rhythm",
    "audience_fit",
)
METHODS = {"RULE", "LLM", "HUMAN"}
GATE_STATUSES = {"CLEAR", "FLAGGED", "NOT_ASSESSED"}
GATES = ("factual", "ethics", "rights")
REPORT_VERSION = "biblr.editorial_report.v1"


class EditorialEvaluationError(ValueError):
    """Raised when an editorial evaluation violates its contract."""


def _nonempty(value: Any, field: str, *, maximum: int = 4_000) -> str:
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > maximum
    ):
        raise EditorialEvaluationError(
            f"{field} deve ser texto não vazio de até {maximum} caracteres"
        )
    return value.strip()


def _timestamp(value: Any, field: str) -> str:
    raw = _nonempty(value, field, maximum=64)
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise EditorialEvaluationError(
            f"{field} deve ser timestamp ISO-8601 com fuso horário"
        ) from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise EditorialEvaluationError(
            f"{field} deve incluir fuso horário"
        )
    return (
        parsed.astimezone(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def _validate_provenance(
    item: Mapping[str, Any],
    method: Any,
    field: str,
) -> dict[str, str]:
    if not isinstance(method, str) or method not in METHODS:
        raise EditorialEvaluationError(f"{field}/method inválido")
    result = {
        "method": method,
        "evaluated_at": _timestamp(item.get("evaluated_at"), f"{field}/evaluated_at"),
    }
    if method == "RULE":
        result["rule_id"] = _nonempty(item.get("rule_id"), f"{field}/rule_id", maximum=200)
        result["rule_version"] = _nonempty(
            item.get("rule_version"), f"{field}/rule_version", maximum=100
        )
    elif method == "LLM":
        result["provider"] = _nonempty(item.get("provider"), f"{field}/provider", maximum=100)
        result["model"] = _nonempty(item.get("model"), f"{field}/model", maximum=200)
        result["prompt_version"] = _nonempty(
            item.get("prompt_version"), f"{field}/prompt_version", maximum=100
        )
    else:
        result["reviewer"] = _nonempty(item.get("reviewer"), f"{field}/reviewer", maximum=200)
    return result


def _validate_assessment(item: Mapping[str, Any], segment_id: str) -> dict[str, Any]:
    field = f"{segment_id}/assessment"
    criterion = item.get("criterion")
    if not isinstance(criterion, str) or criterion not in CRITERIA:
        raise EditorialEvaluationError(
            f"critério inválido em {segment_id}: {criterion!r}"
        )
    score = item.get("score")
    if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 5:
        raise EditorialEvaluationError(
            f"nota deve ser inteiro de 1 a 5: {segment_id}/{criterion}"
        )
    provenance = _validate_provenance(item, item.get("method"), field)
    return {
        "criterion": criterion,
        "score": score,
        "rationale": _nonempty(item.get("rationale"), f"{field}/rationale"),
        "evidence": _nonempty(item.get("evidence"), f"{field}/evidence"),
        **provenance,
    }


def _validate_gate(
    record: Mapping[str, Any],
    segment_id: str,
    gate: str,
) -> dict[str, Any]:
    field = f"{segment_id}/gates/{gate}"
    status = record.get("status")
    if not isinstance(status, str) or status not in GATE_STATUSES:
        raise EditorialEvaluationError(f"status inválido: {field}")
    provenance = _validate_provenance(record, record.get("method"), field)
    if status == "CLEAR" and provenance["method"] != "HUMAN":
        raise EditorialEvaluationError(
            f"{field}: CLEAR exige decisão HUMAN; RULE/LLM só podem sinalizar ou deixar pendente"
        )
    return {
        "status": status,
        "rationale": _nonempty(record.get("rationale"), f"{field}/rationale"),
        "evidence": _nonempty(record.get("evidence"), f"{field}/evidence"),
        **provenance,
    }


def evaluate_segment(segment: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and score one excerpt without making a release decision."""
    if not isinstance(segment, Mapping):
        raise EditorialEvaluationError("segmento deve ser um objeto")
    segment_id = _nonempty(segment.get("segment_id"), "segment_id", maximum=200)
    excerpt = _nonempty(segment.get("excerpt"), f"{segment_id}/excerpt", maximum=20_000)
    raw_assessments = segment.get("assessments")
    if (
        not isinstance(raw_assessments, Sequence)
        or isinstance(raw_assessments, (str, bytes))
    ):
        raise EditorialEvaluationError(f"{segment_id}/assessments deve ser uma lista")

    assessments = []
    seen = set()
    for raw in raw_assessments:
        if not isinstance(raw, Mapping):
            raise EditorialEvaluationError(f"avaliação inválida em {segment_id}")
        assessment = _validate_assessment(raw, segment_id)
        key = assessment["criterion"]
        if key in seen:
            raise EditorialEvaluationError(f"critério duplicado: {segment_id}/{key}")
        seen.add(key)
        assessments.append(assessment)

    raw_gates = segment.get("gates")
    if not isinstance(raw_gates, Mapping):
        raise EditorialEvaluationError(f"{segment_id}/gates deve ser um objeto")
    gates = {}
    for gate in GATES:
        record = raw_gates.get(gate)
        if not isinstance(record, Mapping):
            raise EditorialEvaluationError(
                f"gate ausente ou inválido: {segment_id}/{gate}"
            )
        gates[gate] = _validate_gate(record, segment_id, gate)

    missing = [criterion for criterion in CRITERIA if criterion not in seen]
    flagged = [
        gate for gate, record in gates.items()
        if record["status"] == "FLAGGED"
    ]
    not_assessed = [
        gate for gate, record in gates.items()
        if record["status"] == "NOT_ASSESSED"
    ]
    diagnostic_flags = [
        item["criterion"] for item in assessments if item["score"] <= 2
    ]

    if flagged:
        status = "BLOCKED"
    elif missing or not_assessed:
        status = "INCOMPLETE"
    else:
        status = "HUMAN_REVIEW_REQUIRED"

    if not assessments:
        recommendation = "INSUFFICIENT_DATA"
    elif diagnostic_flags:
        recommendation = "REVISION_RECOMMENDED"
    else:
        recommendation = "EDITORIAL_REVIEW"

    return {
        "segment_id": segment_id,
        "excerpt": excerpt,
        "excerpt_sha256": hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
        "assessments": assessments,
        "missing_criteria": missing,
        "score": round(mean(item["score"] for item in assessments), 2) if assessments else None,
        "diagnostic_flags": diagnostic_flags,
        "diagnostic_recommendation": recommendation,
        "gates": gates,
        "blocking_gates": flagged,
        "unassessed_gates": not_assessed,
        "status": status,
        "release_eligible": False,
        "human_review_required": True,
    }


def _canonical_sha256(value: Any, field: str) -> str:
    try:
        payload = json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise EditorialEvaluationError(f"{field} deve conter apenas dados JSON válidos") from exc
    return hashlib.sha256(payload).hexdigest()


def evaluate_document(
    document: Mapping[str, Any],
    storyboard_scene_ids: Sequence[int] | None = None,
    *,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    """Evaluate excerpts; require explicit provenance for all decisions.

    CLEAR factual/ethics/rights gates require a HUMAN decision. RULE and LLM
    assessments may flag a risk, but cannot clear a non-compensatory gate.
    """
    if not isinstance(document, Mapping):
        raise EditorialEvaluationError("documento deve ser um objeto")
    version = document.get("schema_version")
    if version != CONTRACT_VERSION:
        if version == LEGACY_CONTRACT_VERSION:
            raise EditorialEvaluationError(
                "contrato v1 sem proveniência de gates não é aceito; migre explicitamente para v2"
            )
        raise EditorialEvaluationError("schema_version incompatível")
    episode_id = _nonempty(document.get("episode_id"), "episode_id", maximum=200)
    profile_id = _nonempty(
        document.get("editorial_profile_id"), "editorial_profile_id", maximum=100
    )
    try:
        profile = load_profile(profile_id, require_active=True)
    except EditorialProfileError as exc:
        raise EditorialEvaluationError(str(exc)) from exc

    instant = evaluated_at or datetime.now(timezone.utc)
    if not isinstance(instant, datetime) or instant.tzinfo is None or instant.utcoffset() is None:
        raise EditorialEvaluationError("evaluated_at deve incluir fuso horário")
    evaluated_stamp = (
        instant.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    )

    raw_segments = document.get("segments")
    if (
        not isinstance(raw_segments, Sequence)
        or isinstance(raw_segments, (str, bytes))
        or not raw_segments
    ):
        raise EditorialEvaluationError("segments deve conter ao menos um segmento")
    if len(raw_segments) > MAX_SEGMENTS:
        raise EditorialEvaluationError(
            f"documento excede o limite de {MAX_SEGMENTS} segmentos"
        )

    segments = [evaluate_segment(item) for item in raw_segments]
    ids = [item["segment_id"] for item in segments]
    if len(ids) != len(set(ids)):
        raise EditorialEvaluationError("segment_id duplicado no documento")

    missing_scene_ids: list[int] = []
    unmapped_segment_ids: list[str] = []
    if storyboard_scene_ids is not None:
        if (
            not isinstance(storyboard_scene_ids, Sequence)
            or isinstance(storyboard_scene_ids, (str, bytes))
            or not storyboard_scene_ids
            or any(type(scene_id) is not int or scene_id < 1 for scene_id in storyboard_scene_ids)
            or len(set(storyboard_scene_ids)) != len(storyboard_scene_ids)
        ):
            raise EditorialEvaluationError(
                "IDs de cena do storyboard inválidos ou duplicados"
            )
        storyboard_ids = set(storyboard_scene_ids)
        mapped_ids = []
        for raw, evaluated in zip(raw_segments, segments):
            scene_id = raw.get("scene_id") if isinstance(raw, Mapping) else None
            if type(scene_id) is not int or scene_id < 1:
                unmapped_segment_ids.append(evaluated["segment_id"])
                continue
            if scene_id not in storyboard_ids:
                raise EditorialEvaluationError(
                    f"scene_id {scene_id} não existe no storyboard"
                )
            mapped_ids.append(scene_id)
        if len(mapped_ids) != len(set(mapped_ids)):
            raise EditorialEvaluationError(
                "scene_id duplicado no documento de avaliação"
            )
        missing_scene_ids = sorted(storyboard_ids - set(mapped_ids))

    if any(item["status"] == "BLOCKED" for item in segments):
        status = "BLOCKED"
    elif (
        missing_scene_ids
        or unmapped_segment_ids
        or any(item["status"] == "INCOMPLETE" for item in segments)
    ):
        status = "INCOMPLETE"
    else:
        status = "HUMAN_REVIEW_REQUIRED"

    scored = [item["score"] for item in segments if item["score"] is not None]
    diagnostic_recommendation = (
        "REVISION_RECOMMENDED"
        if any(item["diagnostic_flags"] for item in segments)
        else "EDITORIAL_REVIEW"
    )
    document_sha256 = _canonical_sha256({
        "episode_id": episode_id,
        "editorial_profile_id": profile_id,
        "segments": raw_segments,
        "storyboard_scene_ids": None if storyboard_scene_ids is None else list(storyboard_scene_ids),
    }, "document")
    profile_sha256 = _canonical_sha256(profile.raw, "editorial profile")
    evaluation_input_sha256 = _canonical_sha256({
        "contract_version": CONTRACT_VERSION,
        "document_sha256": document_sha256,
        "editorial_profile_sha256": profile_sha256,
    }, "evaluation input")

    return {
        "schema_version": CONTRACT_VERSION,
        "report_schema_version": REPORT_VERSION,
        "evaluated_at": evaluated_stamp,
        "evaluation_input_sha256": evaluation_input_sha256,
        "document_sha256": document_sha256,
        "editorial_profile": {
            "profile_id": profile_id,
            "schema_version": profile.raw["schema_version"],
            "sha256": profile_sha256,
        },
        "episode_id": episode_id,
        "editorial_profile_id": profile_id,
        "status": status,
        "diagnostic_recommendation": diagnostic_recommendation,
        "segment_count": len(segments),
        "storyboard_coverage": None if storyboard_scene_ids is None else {
            "storyboard_scene_count": len(storyboard_scene_ids),
            "assessed_scene_count": len(storyboard_scene_ids) - len(missing_scene_ids),
            "missing_scene_ids": missing_scene_ids,
            "unmapped_segment_ids": unmapped_segment_ids,
            "complete": not missing_scene_ids and not unmapped_segment_ids,
        },
        "mean_diagnostic_score": round(mean(scored), 2) if scored else None,
        "segments": segments,
        "release_eligible": False,
        "human_review_required": True,
        "limitations": [
            "Notas são diagnósticas e não comprovam qualidade factual.",
            "RULE, LLM e HUMAN preservam proveniência distinta e não são equivalentes.",
            "Gates factual, ético e de direitos não podem ser compensados por média.",
            "CLEAR exige decisão HUMAN; identidade do revisor é autodeclarada, não autenticada.",
            "Evidências e justificativas são declarações de avaliação; não substituem verificação factual externa.",
            "Este relatório nunca aprova roteiro, mídia ou publicação.",
        ],
    }
