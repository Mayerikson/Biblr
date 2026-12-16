"""Versioned, isolated editorial profiles for Biblr.

Profiles define domain-specific research and editorial rules. They are data,
not executable prompts or tool instructions.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import ROOT

PROFILE_VERSION = "biblr.editorial_profile.v1"
PROFILE_ID = re.compile(r"^[a-z][a-z0-9-]{1,62}$")
STATUSES = {"active", "draft", "retired"}
REQUIRED = {
    "schema_version", "editorial_profile_id", "status", "display_name",
    "domain", "language", "audience", "research", "editorial",
}
RESEARCH_REQUIRED = {"source_priorities", "distinctions", "query_guidance"}
EDITORIAL_REQUIRED = {"principles", "visual_rules", "review_roles"}


class EditorialProfileError(ValueError):
    """Raised when an editorial profile is invalid or unavailable."""


@dataclass(frozen=True)
class EditorialProfile:
    profile_id: str
    status: str
    display_name: str
    domain: str
    language: str
    audience: str
    research: dict[str, Any]
    editorial: dict[str, Any]
    raw: dict[str, Any]


def validate_profile(record: dict[str, Any]) -> None:
    if not isinstance(record, dict):
        raise EditorialProfileError("perfil deve ser um objeto JSON")
    missing = REQUIRED - record.keys()
    if missing:
        raise EditorialProfileError(
            f"campos ausentes: {', '.join(sorted(missing))}"
        )
    if record["schema_version"] != PROFILE_VERSION:
        raise EditorialProfileError("versão de perfil incompatível")
    profile_id = record["editorial_profile_id"]
    if not isinstance(profile_id, str) or not PROFILE_ID.fullmatch(profile_id):
        raise EditorialProfileError("editorial_profile_id inválido")
    if record["status"] not in STATUSES:
        raise EditorialProfileError("status de perfil inválido")
    for field in ("display_name", "domain", "language", "audience"):
        value = record[field]
        if not isinstance(value, str) or not value.strip():
            raise EditorialProfileError(f"{field} deve ser texto não vazio")
    research = record["research"]
    editorial = record["editorial"]
    if not isinstance(research, dict) or RESEARCH_REQUIRED - research.keys():
        raise EditorialProfileError("research precisa declarar source_priorities, distinctions e query_guidance")
    if not isinstance(editorial, dict) or EDITORIAL_REQUIRED - editorial.keys():
        raise EditorialProfileError("editorial precisa declarar principles, visual_rules e review_roles")
    for field in ("source_priorities", "distinctions"):
        value = research[field]
        if not isinstance(value, list) or not value or not all(
            isinstance(item, str) and item.strip() for item in value
        ):
            raise EditorialProfileError(f"research.{field} deve ser uma lista de textos")
    if not isinstance(research["query_guidance"], str) or not research["query_guidance"].strip():
        raise EditorialProfileError("research.query_guidance deve ser texto")
    for field in ("principles", "visual_rules", "review_roles"):
        value = editorial[field]
        if not isinstance(value, list) or not value or not all(
            isinstance(item, str) and item.strip() for item in value
        ):
            raise EditorialProfileError(f"editorial.{field} deve ser uma lista de textos")


def load_profile(
    profile_id: str,
    *,
    root: Path | None = None,
    require_active: bool = True,
) -> EditorialProfile:
    if not isinstance(profile_id, str) or not PROFILE_ID.fullmatch(profile_id):
        raise EditorialProfileError("editorial_profile_id inválido")
    directory = root or ROOT / "config" / "editorial_profiles"
    path = directory / f"{profile_id}.json"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise EditorialProfileError(f"perfil não encontrado: {profile_id}") from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise EditorialProfileError(f"não foi possível carregar o perfil: {profile_id}") from exc
    validate_profile(raw)
    if raw["editorial_profile_id"] != profile_id:
        raise EditorialProfileError("ID declarado diverge do nome do arquivo")
    if require_active and raw["status"] != "active":
        raise EditorialProfileError(f"perfil não está ativo: {profile_id}")
    return EditorialProfile(
        profile_id=profile_id,
        status=raw["status"],
        display_name=raw["display_name"],
        domain=raw["domain"],
        language=raw["language"],
        audience=raw["audience"],
        research=dict(raw["research"]),
        editorial=dict(raw["editorial"]),
        raw=raw,
    )


def list_profiles(*, root: Path | None = None) -> list[dict[str, str]]:
    directory = root or ROOT / "config" / "editorial_profiles"
    if not directory.is_dir():
        return []
    profiles = []
    for path in sorted(directory.glob("*.json")):
        profile_id = path.stem
        profile = load_profile(profile_id, root=directory, require_active=False)
        profiles.append({
            "editorial_profile_id": profile.profile_id,
            "display_name": profile.display_name,
            "domain": profile.domain,
            "status": profile.status,
        })
    return profiles
