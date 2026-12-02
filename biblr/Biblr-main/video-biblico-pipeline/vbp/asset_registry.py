"""Versioned asset provenance registry for copyright/licensing evidence."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

SCHEMA_VERSION = "biblr.asset-provenance.v1"
KINDS = {"image", "video", "audio", "music", "font", "other"}
RIGHTS = {"OWNED", "LICENSED", "CC0", "CC_BY", "PUBLIC_DOMAIN", "GENERATED", "NOT_CONFIRMED"}


def _safe_relative(value: str) -> Path:
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or not value.strip():
        raise ValueError("file deve ser caminho relativo dentro do episódio")
    return path


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def registry_path(ep_dir: Path) -> Path:
    return ep_dir / "assets_registry.json"


def init_registry(ep_dir: Path) -> dict:
    ep_dir.mkdir(parents=True, exist_ok=True)
    path = registry_path(ep_dir)
    if path.exists():
        return load_registry(ep_dir)
    data = {
        "schema_version": SCHEMA_VERSION,
        "episode_id": ep_dir.name,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "assets": [],
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def load_registry(ep_dir: Path) -> dict:
    path = registry_path(ep_dir)
    if not path.exists():
        raise FileNotFoundError("assets_registry.json ausente; execute assets init")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("versão de contrato de procedência incompatível")
    if not isinstance(data.get("assets"), list):
        raise ValueError("assets deve ser uma lista")
    return data


def add_asset(ep_dir: Path, *, file: str, kind: str, license_name: str,
              evidence: str, rights_status: str, source_url: str = "",
              creator: str = "", generated_by: str = "", model: str = "") -> dict:
    if kind not in KINDS or rights_status not in RIGHTS:
        raise ValueError("kind ou rights_status inválido")
    rel = _safe_relative(file)
    target = (ep_dir / rel).resolve()
    base = ep_dir.resolve()
    if base not in target.parents or not target.is_file():
        raise FileNotFoundError("arquivo não encontrado dentro da pasta do episódio")
    if source_url and urlparse(source_url).scheme not in {"http", "https"}:
        raise ValueError("source_url deve ser HTTP(S)")
    if not source_url and not generated_by.strip():
        raise ValueError("informe source_url ou generated_by")
    if rights_status == "GENERATED" and (not generated_by.strip() or not model.strip()):
        raise ValueError("ativos gerados exigem generated_by e model")
    if rights_status != "NOT_CONFIRMED" and (not license_name.strip() or not evidence.strip()):
        raise ValueError("licença/termos e evidência são obrigatórios")
    data = init_registry(ep_dir)
    if any(item.get("file") == rel.as_posix() for item in data["assets"]):
        raise ValueError("arquivo já registrado; atualize o registro explicitamente")
    entry = {
        "asset_id": hashlib.sha256((rel.as_posix() + _sha256(target)).encode()).hexdigest()[:16],
        "file": rel.as_posix(), "kind": kind, "sha256": _sha256(target),
        "source_url": source_url.strip(), "creator": creator.strip(),
        "license": license_name.strip(), "evidence": evidence.strip(),
        "rights_status": rights_status, "generated_by": generated_by.strip(),
        "model": model.strip(), "registered_at": datetime.now(timezone.utc).isoformat(),
    }
    data["assets"].append(entry)
    registry_path(ep_dir).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return entry


def validate_registry(ep_dir: Path) -> tuple[bool, list[str]]:
    try:
        data = load_registry(ep_dir)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        return False, [str(exc)]
    errors = []
    if not data["assets"]:
        errors.append("registro sem ativos")
    seen = set()
    for item in data["assets"]:
        rel_text = item.get("file", "")
        try:
            rel = _safe_relative(rel_text)
        except ValueError as exc:
            errors.append(f"{rel_text}: {exc}")
            continue
        target = (ep_dir / rel).resolve()
        if ep_dir.resolve() not in target.parents or not target.is_file():
            errors.append(f"{rel_text}: arquivo ausente ou fora do episódio")
            continue
        if rel_text in seen:
            errors.append(f"{rel_text}: duplicado")
        seen.add(rel_text)
        if _sha256(target) != item.get("sha256"):
            errors.append(f"{rel_text}: hash mudou")
        if item.get("rights_status") == "NOT_CONFIRMED":
            errors.append(f"{rel_text}: direitos não confirmados")
        if not item.get("license") or not item.get("evidence"):
            errors.append(f"{rel_text}: licença/evidência ausente")
        if not item.get("source_url") and not item.get("generated_by"):
            errors.append(f"{rel_text}: origem ausente")
        if item.get("rights_status") == "GENERATED" and not item.get("model"):
            errors.append(f"{rel_text}: modelo gerador ausente")
    return not errors, errors
