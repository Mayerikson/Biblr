"""Versioned localization contracts for Biblr editorial content.

The first release plans target-language variants and validates translation
packages. It deliberately does not invoke a translation provider or approve
localized content for production.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .editorial_profiles import EditorialProfileError, load_profile


PACKAGE_VERSION = "biblr.translation_package.v1"
LANGUAGES = {
    "pt-BR": {
        "name": "Português (Brasil)",
        "role": "source",
        "script": "Latn",
        "enabled": True,
    },
    "en": {
        "name": "English",
        "role": "target",
        "script": "Latn",
        "enabled": True,
    },
    "es": {
        "name": "Español",
        "role": "target",
        "script": "Latn",
        "enabled": True,
    },
    "zh-CN": {
        "name": "简体中文",
        "role": "target",
        "script": "Hans",
        "enabled": True,
    },
    "ru": {
        "name": "Русский",
        "role": "target",
        "script": "Cyrl",
        "enabled": True,
    },
}
TARGET_LANGUAGES = tuple(code for code, item in LANGUAGES.items() if item["role"] == "target")
SAFE_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,96}$")
SHA256 = re.compile(r"^[a-f0-9]{64}$")
PACKAGE_STATUSES = {"PENDING_LINGUISTIC_REVIEW", "REVISION_REQUIRED", "LINGUISTIC_REVIEWED"}
FORBIDDEN_AUTO_APPROVAL = {"APPROVED", "PUBLISHED", "RELEASED"}


class LocalizationError(ValueError):
    """Invalid locale, localization plan, or translation package."""


@dataclass(frozen=True)
class Language:
    code: str
    name: str
    role: str
    script: str
    enabled: bool


def list_languages() -> list[dict[str, Any]]:
    """Return the fixed, versioned locale catalog in deterministic order."""
    return [
        {"code": code, **details}
        for code, details in LANGUAGES.items()
    ]


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def source_segments_sha256(segments: list[dict]) -> str:
    """Hash ordered segment IDs and source text using an unambiguous separator."""
    canonical = "\n".join(
        f"{item['segment_id']}\x00{item['source_text']}"
        for item in segments
    )
    return _sha256(canonical)


def build_localization_plan(
    editorial_profile_id: str = "biblr-biblical",
    *,
    target_languages: tuple[str, ...] | list[str] | None = None,
    episode_id: str | None = None,
) -> dict:
    """Plan locale variants without translating, spending LLM budget, or changing workflow state."""
    try:
        profile = load_profile(editorial_profile_id, require_active=True)
    except EditorialProfileError as exc:
        raise LocalizationError(str(exc)) from exc
    source_language = profile.language
    if source_language not in LANGUAGES or LANGUAGES[source_language]["role"] != "source":
        raise LocalizationError(
            f"idioma de origem não está cadastrado para localização: {source_language}"
        )
    if episode_id is not None and (
        not isinstance(episode_id, str) or not SAFE_ID.fullmatch(episode_id)
    ):
        raise LocalizationError("episode_id inválido")

    targets = list(TARGET_LANGUAGES if target_languages is None else target_languages)
    if not targets:
        raise LocalizationError("informe ao menos um idioma de destino")
    if len(targets) != len(set(targets)):
        raise LocalizationError("idiomas de destino duplicados")
    invalid = [code for code in targets if code not in LANGUAGES or LANGUAGES[code]["role"] != "target"]
    if invalid:
        raise LocalizationError(f"idiomas de destino não suportados: {', '.join(invalid)}")
    if source_language in targets:
        raise LocalizationError("idioma de origem não pode ser repetido como destino")

    variants = []
    for code in targets:
        language = LANGUAGES[code]
        variants.append({
            "target_language": code,
            "language_name": language["name"],
            "script": language["script"],
            "status": "PLANNED",
            "translation_engine_configured": False,
            "human_linguistic_review_required": True,
            "editorial_review_required": True,
            "release_gate": "BLOCKED",
            "blockers": [
                "translation provider/model adapter is not configured",
                "translation package has not been generated",
                "native-language and editorial review have not been recorded",
            ],
        })

    return {
        "plan_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "editorial_profile_id": profile.profile_id,
        "editorial_domain": profile.domain,
        "episode_id": episode_id,
        "source_language": source_language,
        "target_languages": targets,
        "variant_count": len(variants),
        "status": "PLANNING_ONLY",
        "translation_execution_enabled": False,
        "automatic_approval_enabled": False,
        "variants": variants,
        "invariants": [
            "source language content remains immutable",
            "claim IDs and citation IDs must be preserved in each translated segment",
            "translation must not alter factual meaning, uncertainty, chronology, or attribution",
            "localized scripts require native-language and domain-specific human review",
            "no media generation or distribution is authorized by this plan",
        ],
    }


def validate_translation_package(record: dict) -> dict:
    """Validate a localized segment package and return a non-approving summary."""
    if not isinstance(record, dict):
        raise LocalizationError("translation package deve ser um objeto")
    required = {
        "schema_version", "episode_id", "editorial_profile_id",
        "source_language", "target_language", "source_content_sha256",
        "segments", "translation_provider", "translation_model", "status",
    }
    missing = required - record.keys()
    if missing:
        raise LocalizationError(f"campos ausentes: {', '.join(sorted(missing))}")
    if record["schema_version"] != PACKAGE_VERSION:
        raise LocalizationError("versão de translation package incompatível")
    for field in ("episode_id",):
        if not isinstance(record[field], str) or not SAFE_ID.fullmatch(record[field]):
            raise LocalizationError(f"{field} inválido")
    try:
        profile = load_profile(record["editorial_profile_id"], require_active=True)
    except ValueError as exc:
        raise LocalizationError("perfil editorial inexistente ou não ativo") from exc
    if record["source_language"] != profile.language:
        raise LocalizationError("source_language diverge do idioma do perfil editorial")
    if record["target_language"] not in TARGET_LANGUAGES:
        raise LocalizationError("target_language não suportado")
    digest = record["source_content_sha256"]
    if not isinstance(digest, str) or not SHA256.fullmatch(digest):
        raise LocalizationError("source_content_sha256 deve ser SHA-256 válido")
    for field in ("translation_provider", "translation_model"):
        if not isinstance(record[field], str) or not record[field].strip() or len(record[field]) > 200:
            raise LocalizationError(f"{field} deve ser texto não vazio")
    if record["status"] not in PACKAGE_STATUSES:
        raise LocalizationError("status de pacote inválido; aprovação/publicação não são aceitas neste contrato")
    segments = record["segments"]
    if not isinstance(segments, list) or not segments:
        raise LocalizationError("segments deve conter ao menos um segmento")
    seen = set()
    for index, segment in enumerate(segments):
        if not isinstance(segment, dict):
            raise LocalizationError(f"segmento {index} deve ser um objeto")
        required_segment = {"segment_id", "source_text", "translated_text", "claim_ids", "citation_ids"}
        if required_segment - segment.keys():
            raise LocalizationError(f"campos ausentes no segmento {index}")
        segment_id = segment["segment_id"]
        if not isinstance(segment_id, str) or not SAFE_ID.fullmatch(segment_id) or segment_id in seen:
            raise LocalizationError("segment_id inválido ou duplicado")
        seen.add(segment_id)
        for field in ("source_text", "translated_text"):
            value = segment[field]
            if not isinstance(value, str) or not value.strip() or len(value) > 50000:
                raise LocalizationError(f"{field} inválido no segmento {segment_id}")
        for field in ("claim_ids", "citation_ids"):
            values = segment[field]
            if not isinstance(values, list) or any(
                not isinstance(value, str) or not SAFE_ID.fullmatch(value) for value in values
            ):
                raise LocalizationError(f"{field} inválido no segmento {segment_id}")
            if len(values) != len(set(values)):
                raise LocalizationError(f"{field} duplicado no segmento {segment_id}")

    calculated = source_segments_sha256(segments)
    if calculated != digest:
        raise LocalizationError("source_content_sha256 não corresponde aos segmentos de origem")
    return {
        "status": "VALID_PENDING_HUMAN_REVIEW",
        "episode_id": record["episode_id"],
        "editorial_profile_id": profile.profile_id,
        "source_language": record["source_language"],
        "target_language": record["target_language"],
        "segment_count": len(segments),
        "claim_references": len({item for segment in segments for item in segment["claim_ids"]}),
        "citation_references": len({item for segment in segments for item in segment["citation_ids"]}),
        "source_content_sha256": calculated,
        "human_linguistic_review_required": True,
        "editorial_review_required": True,
        "release_authorized": False,
    }
