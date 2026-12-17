"""Versioned, explainable editorial evaluation contract.

Scores are diagnostic only. They never verify factual claims, rights, ethics,
or grant publication approval. Every report remains subject to human review.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from statistics import mean
from typing import Any

CONTRACT_VERSION = "biblr.editorial_evaluation.v1"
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


class EditorialEvaluationError(ValueError):
    """Raised when an editorial evaluation violates its contract."""


def _nonempty(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EditorialEvaluationError(f"{field} deve ser texto não vazio")
    return value.strip()


def _validate_assessment(item: Mapping[str, Any], segment_id: str) -> dict[str, Any]:
    criterion = item.get("criterion")
    if criterion not in CRITERIA:
        raise EditorialEvaluationError(f"critério inválido em {segment_id}: {criterion!r}")
    score = item.get("score")
    if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 5:
        raise EditorialEvaluationError(f"nota deve ser inteiro de 1 a 5: {segment_id}/{criterion}")
    method = item.get("method")
    if method not in METHODS:
        raise EditorialEvaluationError(f"método inválido: {segment_id}/{criterion}")
    return {
        "criterion": criterion,
        "score": score,
        "method": method,
        "rationale": _nonempty(item.get("rationale"), f"{segment_id}/{criterion}/rationale"),
        "evidence": _nonempty(item.get("evidence"), f"{segment_id}/{criterion}/evidence"),
    }


def evaluate_segment(segment: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and score one excerpt without making a release decision."""
    if not isinstance(segment, Mapping):
        raise EditorialEvaluationError("segmento deve ser um objeto")
    segment_id = _nonempty(segment.get("segment_id"), "segment_id")
    excerpt = _nonempty(segment.get("excerpt"), f"{segment_id}/excerpt")
    raw_assessments = segment.get("assessments")
    if not isinstance(raw_assessments, Sequence) or isinstance(raw_assessments, (str, bytes)):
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
            raise EditorialEvaluationError(f"gate ausente ou inválido: {segment_id}/{gate}")
        status = record.get("status")
        if status not in GATE_STATUSES:
            raise EditorialEvaluationError(f"status inválido: {segment_id}/{gate}")
        gates[gate] = {
            "status": status,
            "rationale": _nonempty(record.get("rationale"), f"{segment_id}/{gate}/rationale"),
        }

    missing = [criterion for criterion in CRITERIA if criterion not in seen]
    flagged = [gate for gate, record in gates.items() if record["status"] == "FLAGGED"]
    not_assessed = [gate for gate, record in gates.items() if record["status"] == "NOT_ASSESSED"]

    if flagged:
        status = "BLOCKED"
    elif missing or not_assessed:
        status = "INCOMPLETE"
    else:
        status = "HUMAN_REVIEW_REQUIRED"

    return {
        "segment_id": segment_id,
        "excerpt": excerpt,
        "assessments": assessments,
        "missing_criteria": missing,
        "score": round(mean(item["score"] for item in assessments), 2) if assessments else None,
        "gates": gates,
        "blocking_gates": flagged,
        "unassessed_gates": not_assessed,
        "status": status,
        "release_eligible": False,
        "human_review_required": True,
    }


def evaluate_document(document: Mapping[str, Any]) -> dict[str, Any]:
    """Evaluate excerpts and return a report that can never authorize release."""
    if not isinstance(document, Mapping):
        raise EditorialEvaluationError("documento deve ser um objeto")
    if document.get("schema_version") != CONTRACT_VERSION:
        raise EditorialEvaluationError("schema_version incompatível")
    episode_id = _nonempty(document.get("episode_id"), "episode_id")
    profile_id = _nonempty(document.get("editorial_profile_id"), "editorial_profile_id")
    raw_segments = document.get("segments")
    if not isinstance(raw_segments, Sequence) or isinstance(raw_segments, (str, bytes)) or not raw_segments:
        raise EditorialEvaluationError("segments deve conter ao menos um segmento")

    segments = [evaluate_segment(item) for item in raw_segments]
    ids = [item["segment_id"] for item in segments]
    if len(ids) != len(set(ids)):
        raise EditorialEvaluationError("segment_id duplicado no documento")

    if any(item["status"] == "BLOCKED" for item in segments):
        status = "BLOCKED"
    elif any(item["status"] == "INCOMPLETE" for item in segments):
        status = "INCOMPLETE"
    else:
        status = "HUMAN_REVIEW_REQUIRED"

    scored = [item["score"] for item in segments if item["score"] is not None]
    return {
        "schema_version": CONTRACT_VERSION,
        "episode_id": episode_id,
        "editorial_profile_id": profile_id,
        "status": status,
        "segment_count": len(segments),
        "mean_diagnostic_score": round(mean(scored), 2) if scored else None,
        "segments": segments,
        "release_eligible": False,
        "human_review_required": True,
        "limitations": [
            "Notas são diagnósticas e não comprovam qualidade factual.",
            "Avaliações RULE/LLM/HUMAN preservam a procedência declarada; não são equivalentes.",
            "Gates factual, ético e de direitos não podem ser compensados por média.",
            "Este relatório nunca aprova roteiro, mídia ou publicação.",
        ],
    }
