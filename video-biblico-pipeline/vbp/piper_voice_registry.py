"""Versioned local Piper profile lifecycle with explicit human gates.

This registry stores metadata only. It does not verify legal rights, judge audio,
or automatically choose a production voice.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile

from vbp.local_piper_voice import inspect_model

SCHEMA_VERSION = 1
MIN_SCORE = 1
MAX_SCORE = 5


def _digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _load(path: Path) -> dict:
    if not path.exists():
        return {"schema_version": SCHEMA_VERSION, "profiles": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("registro Piper ausente ou corrompido") from exc
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION or not isinstance(data.get("profiles"), dict):
        raise ValueError("versão ou estrutura do registro Piper inválida")
    return data


def _save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".piper-registry-", suffix=".json", dir=path.parent)
    tmp = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def bind_profile(registry_path: str | Path, profile_id: str, model_path: str | Path) -> dict:
    """Bind exact model bytes to a new profile version; clears old review/selection."""
    if not isinstance(profile_id, str) or not profile_id.strip() or len(profile_id) > 100:
        raise ValueError("profile_id inválido")
    path = Path(registry_path)
    data = _load(path)
    identity = inspect_model(model_path).as_dict()
    previous = data["profiles"].get(profile_id, {})
    version = int(previous.get("version", 0)) + 1
    profile = {
        "profile_id": profile_id,
        "provider": "piper",
        "version": version,
        "model": identity,
        "bound_at": datetime.now(timezone.utc).isoformat(),
        "sample": None,
        "human_review": None,
        "rights": {"status": "NOT_VERIFIED", "evidence_ref": None},
        "selection": {"status": "NOT_SELECTED"},
    }
    data["profiles"][profile_id] = profile
    _save(path, data)
    return profile


def record_sample(registry_path: str | Path, profile_id: str, sample_path: str | Path,
                  synthesis_result: dict) -> dict:
    path = Path(registry_path)
    data = _load(path)
    profile = data["profiles"].get(profile_id)
    if not profile:
        raise KeyError("perfil Piper não cadastrado")
    current = inspect_model(profile["model"]["model_path"]).as_dict()
    if current != profile["model"]:
        raise RuntimeError("modelo mudou; refaça bind antes de registrar amostra")
    sample = Path(sample_path)
    if not sample.is_file() or sample.is_symlink():
        raise ValueError("amostra WAV não encontrada ou inválida")
    actual_hash = _digest(sample)
    synthesis = synthesis_result.get("synthesis", {})
    if (synthesis_result.get("status") != "SAMPLE_CREATED"
            or synthesis.get("provider") != "piper" or synthesis.get("mode") != "local"
            or Path(synthesis_result.get("path", "")).resolve() != sample.resolve()
            or synthesis_result.get("sample_sha256") != actual_hash
            or synthesis_result.get("model") != profile["model"]):
        raise ValueError("recibo local Piper, caminho, modelo ou hash da amostra inválido")
    profile["sample"] = {"path": str(sample.resolve()), "sha256": actual_hash,
                         "recorded_at": datetime.now(timezone.utc).isoformat()}
    profile["human_review"] = None
    profile["selection"] = {"status": "NOT_SELECTED"}
    _save(path, data)
    return profile


def record_human_review(registry_path: str | Path, profile_id: str, *, score: int,
                        reviewer: str, notes: str = "") -> dict:
    if isinstance(score, bool) or not isinstance(score, int) or not MIN_SCORE <= score <= MAX_SCORE:
        raise ValueError("score deve ser inteiro entre 1 e 5")
    if not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer) > 120:
        raise ValueError("revisor humano obrigatório")
    if not isinstance(notes, str) or len(notes) > 2000:
        raise ValueError("observações excedem 2000 caracteres")
    path = Path(registry_path)
    data = _load(path)
    profile = data["profiles"].get(profile_id)
    if not profile or not profile.get("sample"):
        raise ValueError("perfil precisa ter amostra registrada antes da avaliação")
    sample = Path(profile["sample"]["path"])
    if not sample.is_file() or _digest(sample) != profile["sample"]["sha256"]:
        raise RuntimeError("amostra alterada; avaliação invalidada")
    if inspect_model(profile["model"]["model_path"]).as_dict() != profile["model"]:
        raise RuntimeError("modelo alterado; avaliação invalidada")
    profile["human_review"] = {
        "score": score, "reviewer": reviewer.strip(), "notes": notes,
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "sample_sha256": profile["sample"]["sha256"],
        "model_sha256": profile["model"]["model_sha256"],
        "status": "REVIEWED",
    }
    profile["selection"] = {"status": "NOT_SELECTED"}
    _save(path, data)
    return profile


def record_rights_evidence(registry_path: str | Path, profile_id: str, *,
                           rights_confirmed: bool, evidence_ref: str) -> dict:
    if rights_confirmed is not True:
        raise ValueError("confirmação explícita dos direitos é obrigatória")
    if not isinstance(evidence_ref, str) or not evidence_ref.strip() or len(evidence_ref) > 1000:
        raise ValueError("referência da evidência de direitos obrigatória")
    path = Path(registry_path)
    data = _load(path)
    profile = data["profiles"].get(profile_id)
    if not profile:
        raise KeyError("perfil Piper não cadastrado")
    normalized_ref = evidence_ref.strip()
    previous_ref = profile.get("rights", {}).get("evidence_ref")
    evidence_changed = previous_ref != normalized_ref
    profile["rights"] = {"status": "HUMAN_CONFIRMED", "evidence_ref": normalized_ref,
                         "confirmed_at": datetime.now(timezone.utc).isoformat()}
    if evidence_changed:
        # A different license/rights record changes the basis of approval.
        # Require a fresh human review before this profile can be selected.
        profile["human_review"] = None
    profile["selection"] = {"status": "NOT_SELECTED"}
    _save(path, data)
    return profile


def select_profile(registry_path: str | Path, profile_id: str, *, approved_by: str) -> dict:
    """Record an explicit human selection only after all identities/gates pass."""
    if not isinstance(approved_by, str) or not approved_by.strip():
        raise ValueError("aprovador humano obrigatório")
    path = Path(registry_path)
    data = _load(path)
    profile = data["profiles"].get(profile_id)
    if not profile:
        raise KeyError("perfil Piper não cadastrado")
    sample = profile.get("sample")
    review = profile.get("human_review")
    rights = profile.get("rights", {})
    if not sample or not review or review.get("status") != "REVIEWED":
        raise ValueError("avaliação humana válida e amostra são obrigatórias")
    if rights.get("status") != "HUMAN_CONFIRMED" or not rights.get("evidence_ref"):
        raise ValueError("evidência de direitos não confirmada; seleção bloqueada")
    if not Path(sample["path"]).is_file() or _digest(Path(sample["path"])) != sample["sha256"]:
        raise RuntimeError("amostra alterada; seleção bloqueada")
    if inspect_model(profile["model"]["model_path"]).as_dict() != profile["model"]:
        raise RuntimeError("modelo alterado; seleção bloqueada")
    if review.get("sample_sha256") != sample["sha256"] or review.get("model_sha256") != profile["model"]["model_sha256"]:
        raise RuntimeError("avaliação não corresponde à versão atual; seleção bloqueada")
    profile["selection"] = {"status": "HUMAN_SELECTED", "approved_by": approved_by.strip(),
                            "selected_at": datetime.now(timezone.utc).isoformat(),
                            "profile_version": profile["version"]}
    _save(path, data)
    return profile
