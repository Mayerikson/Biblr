"""Versioned contracts for the Biblr Knowledge Engine."""
from __future__ import annotations

from datetime import datetime
import re

ASSESSMENT_VERSION = "biblr.claim_assessment.v1"
SUPPORT_STATUSES = {"DIRECT", "PARTIAL", "CONTRADICTORY", "INSUFFICIENT"}
REVIEW_STATUSES = {"PENDING_HUMAN"}
SAFE_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,96}$")


def _text(value: object, field: str, *, max_length: int) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} deve ser texto não vazio")
    if len(value) > max_length:
        raise ValueError(f"{field} excede o limite de caracteres")


def _id(value: object, field: str) -> None:
    if not isinstance(value, str) or not SAFE_ID.fullmatch(value):
        raise ValueError(f"{field} inválido")


def validate_assessment(record: dict) -> None:
    if not isinstance(record, dict):
        raise ValueError("assessment deve ser um objeto")
    required = {
        "schema_version", "assessment_id", "claim_id", "evidence_id",
        "source_id", "support_status", "reasoning", "review_status",
        "assessed_at",
    }
    missing = required - record.keys()
    if missing:
        raise ValueError(f"campos obrigatórios ausentes: {', '.join(sorted(missing))}")
    if record["schema_version"] != ASSESSMENT_VERSION:
        raise ValueError("versão de contrato incompatível")
    for field in ("assessment_id", "claim_id", "evidence_id", "source_id"):
        _id(record[field], field)
    if record["support_status"] not in SUPPORT_STATUSES:
        raise ValueError("support_status inválido")
    if record["review_status"] not in REVIEW_STATUSES:
        raise ValueError("review_status inválido")
    _text(record["reasoning"], "reasoning", max_length=4000)
    for field in ("model_provider", "model_version"):
        if record.get(field) is not None:
            _text(record[field], field, max_length=200)
    if not isinstance(record["assessed_at"], str):
        raise ValueError("assessed_at deve ser ISO-8601")
    try:
        datetime.fromisoformat(record["assessed_at"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("assessed_at deve ser ISO-8601") from exc
