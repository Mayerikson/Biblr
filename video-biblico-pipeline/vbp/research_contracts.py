
"""Versioned contracts for editorial research, evidence, claims and citations.

This module is intentionally independent from event contracts and media assets.
All validation is deterministic and has no external dependencies.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from urllib.parse import urlparse


SOURCE_VERSION = "biblr.source.v1"
EVIDENCE_VERSION = "biblr.evidence.v1"
CLAIM_VERSION = "biblr.claim.v1"
CITATION_VERSION = "biblr.citation.v1"

SAFE_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,96}$")
SHA256 = re.compile(r"^[a-f0-9]{64}$")

SOURCE_TYPES = {
    "BOOK", "ARTICLE", "PAPER", "OFFICIAL_DOCUMENT",
    "REPORT", "WEBSITE", "VIDEO", "AUDIO", "OTHER",
}
VERIFICATION_STATUSES = {
    "VERIFIED", "UNVERIFIED", "INACCESSIBLE", "REVIEW_REQUIRED",
}
CLAIM_TYPES = {"FACT", "INTERPRETATION"}


def _require_dict(record: dict) -> None:
    if not isinstance(record, dict):
        raise ValueError("registro deve ser um objeto")


def _required(record: dict, fields: set[str]) -> None:
    missing = fields - record.keys()
    if missing:
        raise ValueError(
            f"campos obrigatórios ausentes: {', '.join(sorted(missing))}"
        )


def _text(record: dict, field: str, *, required: bool = False,
          max_length: int = 10000) -> None:
    value = record.get(field)
    if value is None and not required:
        return
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} deve ser texto não vazio")
    if len(value) > max_length:
        raise ValueError(f"{field} excede o limite de caracteres")


def _identifier(record: dict, field: str) -> None:
    value = record.get(field)
    if not isinstance(value, str) or not SAFE_ID.fullmatch(value):
        raise ValueError(f"{field} inválido")


def _timestamp(record: dict, field: str, *, required: bool = False) -> None:
    value = record.get(field)
    if value is None and not required:
        return
    if not isinstance(value, str):
        raise ValueError(f"{field} deve ser ISO-8601")
    # ISO 8601 permits reduced-precision calendar dates (YYYY and YYYY-MM).
    # Preserve the precision supplied by the source; never synthesize a day.
    if re.fullmatch(r"[0-9]{4}", value):
        if value == "0000":
            raise ValueError(f"{field} deve ser ISO-8601")
        return
    if re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value):
        if value.startswith("0000-"):
            raise ValueError(f"{field} deve ser ISO-8601")
        return
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} deve ser ISO-8601") from exc


def _hash(value: str, field: str) -> None:
    if not isinstance(value, str) or not SHA256.fullmatch(value):
        raise ValueError(f"{field} deve ser SHA-256 hexadecimal válido")


def _version(record: dict, expected: str) -> None:
    if record.get("schema_version") != expected:
        raise ValueError("versão de contrato incompatível")


def validate_source(record: dict) -> None:
    _require_dict(record)
    _required(record, {
        "schema_version", "source_id", "title", "source_type",
        "accessed_at", "verification_status",
    })
    _version(record, SOURCE_VERSION)
    _identifier(record, "source_id")
    _text(record, "title", required=True, max_length=500)
    _text(record, "author", max_length=500)
    _text(record, "organization", max_length=500)
    _text(record, "language", max_length=32)
    _text(record, "notes", max_length=2000)
    profile_id = record.get("editorial_profile_id")
    if profile_id is not None and (
        not isinstance(profile_id, str)
        or not re.fullmatch(r"[a-z][a-z0-9-]{1,62}", profile_id)
    ):
        raise ValueError("editorial_profile_id inválido")
    _timestamp(record, "accessed_at", required=True)
    _timestamp(record, "published_at")

    if record["source_type"] not in SOURCE_TYPES:
        raise ValueError("source_type inválido")

    if record["verification_status"] not in VERIFICATION_STATUSES:
        raise ValueError("verification_status inválido")

    url = record.get("canonical_url")
    if url is not None:
        if not isinstance(url, str):
            raise ValueError("canonical_url inválida")
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("canonical_url deve ser HTTP(S)")

    if record.get("content_sha256") is not None:
        _hash(record["content_sha256"], "content_sha256")

    if "claim_ids" in record:
        ids = record["claim_ids"]
        if not isinstance(ids, list):
            raise ValueError("claim_ids deve ser uma lista")
        for claim_id in ids:
            if not isinstance(claim_id, str) or not SAFE_ID.fullmatch(claim_id):
                raise ValueError("claim_id inválido em claim_ids")
        if len(ids) != len(set(ids)):
            raise ValueError("claim_ids duplicados")


def validate_evidence(record: dict) -> None:
    _require_dict(record)
    _required(record, {
        "schema_version", "evidence_id", "source_id",
        "locator", "excerpt", "excerpt_sha256",
    })
    _version(record, EVIDENCE_VERSION)
    _identifier(record, "evidence_id")
    _identifier(record, "source_id")
    _text(record, "excerpt", required=True, max_length=20000)
    _hash(record["excerpt_sha256"], "excerpt_sha256")

    expected = hashlib.sha256(record["excerpt"].encode("utf-8")).hexdigest()
    if record["excerpt_sha256"] != expected:
        raise ValueError("hash do trecho não corresponde ao conteúdo")

    locator = record["locator"]
    if not isinstance(locator, dict):
        raise ValueError("locator deve ser um objeto")

    if set(locator) != {"type", "value"}:
        raise ValueError("locator exige apenas type e value")

    if locator["type"] not in {
        "PAGE", "SECTION", "CHAPTER", "TIMESTAMP", "PARAGRAPH", "OTHER"
    }:
        raise ValueError("tipo de locator inválido")

    if not isinstance(locator["value"], str) or not locator["value"].strip():
        raise ValueError("valor de locator inválido")

    _timestamp(record, "captured_at")


def validate_claim(record: dict) -> None:
    _require_dict(record)
    _required(record, {
        "schema_version", "claim_id", "text", "claim_type",
    })
    _version(record, CLAIM_VERSION)
    _identifier(record, "claim_id")
    _text(record, "text", required=True, max_length=10000)

    if record["claim_type"] not in CLAIM_TYPES:
        raise ValueError("claim_type inválido")

    _text(record, "notes", max_length=2000)
    profile_id = record.get("editorial_profile_id")
    if profile_id is not None and (
        not isinstance(profile_id, str)
        or not re.fullmatch(r"[a-z][a-z0-9-]{1,62}", profile_id)
    ):
        raise ValueError("editorial_profile_id inválido")


def validate_citation(record: dict) -> None:
    _require_dict(record)
    _required(record, {
        "schema_version", "citation_id", "claim_id",
        "evidence_id", "source_id",
    })
    _version(record, CITATION_VERSION)

    for field in ("citation_id", "claim_id", "evidence_id", "source_id"):
        _identifier(record, field)


def validate_references(
    sources: list[dict],
    evidences: list[dict],
    claims: list[dict],
    citations: list[dict],
) -> None:
    """Validate records and all cross-references deterministically."""

    collections = (
        ("sources", sources, validate_source, "source_id"),
        ("evidences", evidences, validate_evidence, "evidence_id"),
        ("claims", claims, validate_claim, "claim_id"),
        ("citations", citations, validate_citation, "citation_id"),
    )

    indexes = {}

    for name, records, validator, id_field in collections:
        if not isinstance(records, list):
            raise ValueError(f"{name} deve ser uma lista")

        index = {}
        for record in records:
            validator(record)
            record_id = record[id_field]
            if record_id in index:
                raise ValueError(f"{name}: identificador duplicado: {record_id}")
            index[record_id] = record
        indexes[name] = index

    source_ids = set(indexes["sources"])
    evidence_ids = set(indexes["evidences"])
    claim_ids = set(indexes["claims"])

    for evidence in evidences:
        if evidence["source_id"] not in source_ids:
            raise ValueError("evidência referencia fonte inexistente")

    for source in sources:
        for claim_id in source.get("claim_ids", []):
            if claim_id not in claim_ids:
                raise ValueError("fonte referencia afirmação inexistente")

    for citation in citations:
        evidence = indexes["evidences"].get(citation["evidence_id"])
        if evidence is None:
            raise ValueError("citação referencia evidência inexistente")

        if citation["claim_id"] not in claim_ids:
            raise ValueError("citação referencia afirmação inexistente")

        if citation["source_id"] not in source_ids:
            raise ValueError("citação referencia fonte inexistente")

        if evidence["source_id"] != citation["source_id"]:
            raise ValueError("fonte da citação diverge da fonte da evidência")

    return None
