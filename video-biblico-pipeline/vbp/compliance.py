"""Human-reviewed publication preflight for YouTube and Instagram.

This is an evidence checklist, not a guarantee of platform approval or monetization.
Every approval is bound to hashes of the content and available asset manifests.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = "biblr.compliance.v1"
CHECKS = {
    "originality_value": "Conteúdo oferece contribuição original e não é apenas produção repetitiva/massificada.",
    "reused_content": "Materiais reutilizados possuem contexto, comentário, transformação ou valor editorial suficiente.",
    "copyright_licenses": "Direitos/licenças de imagens, vídeos, áudio, música, fontes e demais ativos foram verificados.",
    "asset_provenance": "Fontes, autores, URLs, licenças e comprovantes dos ativos estão registrados.",
    "voice_image_consent": "Uso de voz, rosto, personagem ou identidade de pessoa real tem autorização adequada.",
    "ai_disclosure": "Foi avaliada a necessidade de informar conteúdo sintético/alterado conforme as regras atuais da plataforma.",
    "community_guidelines": "Conteúdo foi revisado segundo as diretrizes comunitárias atuais da plataforma.",
    "policy_updates_checked": "Atualizações oficiais de política foram consultadas na data da revisão e as fontes foram registradas.",
    "sensitive_audience": "Riscos para menores, conteúdo sensível, violento ou enganoso foram avaliados.",
    "metadata_accuracy": "Título, descrição, tags, miniatura e alegações representam fielmente o vídeo.",
    "full_playback_review": "O vídeo final foi assistido e ouvido integralmente; sincronização, áudio, cortes e legendas foram conferidos.",
}
CONTENT_FILES = (
    "roteiro.json", "storyboard.json", "assets_registry.json", "imagens/prompts.json",
    "imagens/manifest.json", "audio/textos.json", "audio/manifest.json",
    "video.mp4", "thumbnail.png", "legendas.srt",
)


def content_hash(ep_dir: Path) -> str:
    digest = hashlib.sha256()
    found = False
    for relative in CONTENT_FILES:
        path = ep_dir / relative
        if path.is_file():
            found = True
            digest.update(relative.encode())
            digest.update(path.read_bytes())
    registry = ep_dir / "assets_registry.json"
    if registry.is_file():
        try:
            from .asset_registry import load_registry
            data = load_registry(ep_dir)
            for item in data.get("assets", []):
                rel = Path(item.get("file", ""))
                asset = ep_dir / rel
                if asset.is_file():
                    found = True
                    digest.update(rel.as_posix().encode())
                    digest.update(asset.read_bytes())
        except (ValueError, FileNotFoundError, json.JSONDecodeError):
            # Registry validation will provide the actionable failure at approval.
            pass
    return digest.hexdigest() if found else ""


def checklist_path(ep_dir: Path) -> Path:
    return ep_dir / "compliance.json"


def _invalidate_if_changed(data: dict, current_hash: str) -> bool:
    if data.get("content_hash") == current_hash:
        return False
    for item in data["checks"].values():
        item.update({"status": "NOT_RUN", "evidence": ""})
    data.update(content_hash=current_hash, approval=None)
    return True


def init_checklist(ep_dir: Path) -> dict:
    ep_dir.mkdir(parents=True, exist_ok=True)
    path = checklist_path(ep_dir)
    if path.exists():
        data = load_checklist(ep_dir)
        if _invalidate_if_changed(data, content_hash(ep_dir)):
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return data
    data = {
        "schema_version": SCHEMA_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "content_hash": content_hash(ep_dir),
        "checks": {key: {"description": desc, "status": "NOT_RUN", "evidence": ""}
                   for key, desc in CHECKS.items()},
        "approval": None,
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def load_checklist(ep_dir: Path) -> dict:
    path = checklist_path(ep_dir)
    if not path.exists():
        raise FileNotFoundError("checklist não existe; execute compliance init")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("versão de contrato de compliance incompatível")
    return data


def set_check(ep_dir: Path, key: str, status: str, evidence: str) -> dict:
    if key not in CHECKS:
        raise ValueError(f"check desconhecido: {key}")
    if status not in {"PASS", "FAIL", "NOT_APPLICABLE", "NOT_RUN"}:
        raise ValueError("status deve ser PASS, FAIL, NOT_APPLICABLE ou NOT_RUN")
    evidence = evidence.strip()
    if status in {"PASS", "NOT_APPLICABLE"} and not evidence:
        raise ValueError("PASS e NOT_APPLICABLE exigem evidência ou justificativa")
    if key == "asset_provenance" and status == "PASS":
        from .asset_registry import validate_registry
        valid, errors = validate_registry(ep_dir)
        if not valid:
            raise ValueError("registro de ativos inválido: " + "; ".join(errors))
    data = load_checklist(ep_dir)
    current_hash = content_hash(ep_dir)
    _invalidate_if_changed(data, current_hash)
    data["checks"][key].update({"status": status, "evidence": evidence[:1200]})
    data["approval"] = None
    data["content_hash"] = current_hash
    checklist_path(ep_dir).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def approve(ep_dir: Path, reviewer: str) -> dict:
    if not reviewer.strip():
        raise ValueError("revisor obrigatório")
    data = load_checklist(ep_dir)
    if data["checks"].get("asset_provenance", {}).get("status") == "PASS":
        from .asset_registry import validate_registry
        valid, errors = validate_registry(ep_dir)
        if not valid:
            raise ValueError("registro de ativos inválido: " + "; ".join(errors))
    current_hash = content_hash(ep_dir)
    if not current_hash:
        raise ValueError("nenhum artefato de conteúdo encontrado")
    if data.get("content_hash") != current_hash:
        raise ValueError("conteúdo/ativos mudaram após a última revisão; atualize os checks")
    pending = [key for key, item in data["checks"].items()
               if item["status"] not in {"PASS", "NOT_APPLICABLE"}]
    if pending:
        raise ValueError("checks pendentes/reprovados: " + ", ".join(pending))
    data["approval"] = {
        "reviewer": reviewer.strip()[:120],
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "content_hash": current_hash,
    }
    checklist_path(ep_dir).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def is_approved(ep_dir: Path) -> tuple[bool, str]:
    try:
        data = load_checklist(ep_dir)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        return False, str(exc)
    approval = data.get("approval")
    if not approval:
        return False, "checklist sem aprovação humana"
    if data["checks"].get("asset_provenance", {}).get("status") == "PASS":
        from .asset_registry import validate_registry
        valid, errors = validate_registry(ep_dir)
        if not valid:
            return False, "registro de ativos inválido: " + "; ".join(errors)
    if approval.get("content_hash") != content_hash(ep_dir):
        return False, "conteúdo/ativos mudaram após a aprovação de compliance"
    pending = [key for key, item in data["checks"].items()
               if item["status"] not in {"PASS", "NOT_APPLICABLE"}]
    if pending:
        return False, "checks pendentes: " + ", ".join(pending)
    return True, "compliance aprovado e vinculado ao hash atual"


def report(ep_dir: Path) -> dict:
    data = load_checklist(ep_dir)
    ok, reason = is_approved(ep_dir)
    return {
        "schema_version": data["schema_version"],
        "approved": ok,
        "reason": reason,
        "content_hash": content_hash(ep_dir),
        "checks": {key: value["status"] for key, value in data["checks"].items()},
        "approval": data.get("approval"),
    }
