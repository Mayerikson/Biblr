"""Standing authorization written by the owner: what may run without asking.

A policy only narrows what the engine may do; every existing gate still applies.
Its technical approval is a separate record that allows production for review.
It is never stored as a human decision and never satisfies publication.
"""
from __future__ import annotations

import hashlib
import json
import math
import tomllib
from datetime import datetime, timezone
from pathlib import Path

from .approval import content_hash
from .art_review import review_storyboard
from .config import ROOT
from .ptbr import missing_accents, unknown_words
from .script import failed, validate_script

SCHEMA = "biblr.autonomy.v1"
LIMITS = {"custo_brl_execucao": 0, "custo_brl_dia": 0, "custo_brl_mes": 0, "chamadas_llm_dia": 100,
          "imagens_dia": 60, "minutos_dia": 600, "falhas_dia": 5}
# Findings that make a storyboard unsafe to produce; the rest are only reported.
BLOCKING_FINDINGS = frozenset({"cena_incompleta", "risco_historico", "referencia_visual_externa"})


class PolicyError(ValueError):
    """The policy is missing, malformed, expired or revoked."""


def enabled(cfg) -> bool:
    return (cfg.get("autonomia") or {}).get("enabled") is True


def _when(value, name: str) -> datetime:
    try:
        moment = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    except ValueError:
        raise PolicyError(f"{name} deve ser data ISO 8601 com fuso") from None
    if moment.tzinfo is None:
        raise PolicyError(f"{name} precisa de fuso horário")
    return moment


def load(cfg, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    configured = Path(str((cfg.get("autonomia") or {}).get("arquivo") or "config/autonomia.toml"))
    path = configured if configured.is_absolute() else ROOT / configured
    try:
        raw = path.read_bytes()
        data = tomllib.loads(raw.decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise PolicyError(f"política de autonomia ilegível: {type(exc).__name__}") from None
    if data.get("schema") != SCHEMA:
        raise PolicyError("política de autonomia com formato desconhecido")
    for key in ("id", "responsavel"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise PolicyError(f"política sem {key}")
    start, end = _when(data.get("emitida_em"), "emitida_em"), _when(data.get("expira_em"), "expira_em")
    if not start <= now < end:
        raise PolicyError("política de autonomia fora da validade")
    if (end - start).days > 366:
        raise PolicyError("política não pode valer mais de um ano")
    if data.get("revogada") is not False:
        raise PolicyError("política de autonomia revogada")
    limits = {**LIMITS, **(data.get("limites") or {})}
    if set(limits) != set(LIMITS):
        raise PolicyError(f"limite desconhecido: {sorted(set(limits) - set(LIMITS))}")
    for name, value in limits.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise PolicyError(f"limite inválido: {name}")
    approvals = data.get("aprovacao") or {}
    if approvals.get("publicacao", False) is not False:
        raise PolicyError("a política não pode autorizar publicação")
    if type(approvals.get("tecnica", False)) is not bool:
        raise PolicyError("aprovacao.tecnica deve ser booleano")
    providers = data.get("provedores") or {}
    if not isinstance(providers, dict) or any(
            not isinstance(v, list) or not all(isinstance(x, str) for x in v) for v in providers.values()):
        raise PolicyError("provedores deve ser uma tabela de listas")
    episodes = (data.get("escopo") or {}).get("episodios") or []
    return {"id": data["id"].strip(), "owner": data["responsavel"].strip(), "limits": limits,
            "technical": approvals.get("tecnica", False), "providers": providers, "episodes": episodes,
            "expires": end.isoformat(), "sha256": hashlib.sha256(raw).hexdigest()}


# --- usage -----------------------------------------------------------------

def _usage(state, key: str) -> dict:
    return {"cost_brl": 0.0, "llm_calls": 0, "images": 0, "seconds": 0.0, "failures": 0,
            **(state.kv_get(f"autonomy_usage:{key}") or {})}


def record(state, metrics: dict, images: int, seconds: float, failed_stage: bool,
           now: datetime | None = None) -> None:
    """Add one stage's consumption to the daily and monthly counters."""
    now = now or datetime.now(timezone.utc)
    for key in (now.strftime("%Y-%m-%d"), now.strftime("%Y-%m")):
        row = _usage(state, key)
        row["cost_brl"] = round(row["cost_brl"] + metrics.get("cost_brl_est", 0), 6)
        row["llm_calls"] += int(metrics.get("llm_calls", 0))
        row["images"] += images
        row["seconds"] = round(row["seconds"] + seconds, 1)
        row["failures"] += int(failed_stage)
        state.kv_set(f"autonomy_usage:{key}", row)


def selected_providers(cfg, stage: str) -> tuple[str, list[str]]:
    if stage in ("ROTEIRO", "STORYBOARD"):
        definitions = cfg.get_path("llm.provedores", {}) or {}
        return "llm", [name for name in cfg.get_path("llm.cadeia", []) or []
                       if (definitions.get(name) or {}).get("enabled", True)]
    if stage == "IMAGENS":
        return "imagens", [cfg.get_path("imagens.provedor", "placeholder")]
    if stage == "NARRACAO":
        return "narracao", [cfg.get_path("narracao.provedor", "silencio")]
    if stage == "VIDEO_IA":
        return "video_ia", ["gpu_manual"]
    return "", []


def authorize(policy: dict, ep_id: str, stage: str, cfg, state, run_cost_brl: float = 0.0,
              now: datetime | None = None) -> str | None:
    """Return why the stage may not run, or None when it is inside the policy."""
    now = now or datetime.now(timezone.utc)
    if "*" not in policy["episodes"] and ep_id not in policy["episodes"]:
        return "episódio fora do escopo da política"
    kind, chosen = selected_providers(cfg, stage)
    if kind:
        outside = [name for name in chosen if name not in policy["providers"].get(kind, [])]
        if outside:
            return f"provedor não autorizado em {kind}: {', '.join(outside)}"
    day, month, limits = _usage(state, now.strftime("%Y-%m-%d")), _usage(state, now.strftime("%Y-%m")), policy["limits"]
    checks = (
        (run_cost_brl > limits["custo_brl_execucao"], "custo por execução"),
        (day["cost_brl"] > limits["custo_brl_dia"], "custo diário"),
        (month["cost_brl"] > limits["custo_brl_mes"], "custo mensal"),
        (kind == "llm" and day["llm_calls"] >= limits["chamadas_llm_dia"], "chamadas de LLM no dia"),
        (kind == "imagens" and day["images"] >= limits["imagens_dia"], "imagens no dia"),
        (day["seconds"] >= limits["minutos_dia"] * 60, "tempo de processamento no dia"),
        (day["failures"] >= limits["falhas_dia"], "falhas no dia"),
    )
    reached = [name for hit, name in checks if hit]
    return f"limite da política atingido: {', '.join(reached)}" if reached else None


# --- technical approval ----------------------------------------------------

def technical_checks(ep_dir: Path, cfg) -> list[dict]:
    script = json.loads((ep_dir / "roteiro.json").read_text(encoding="utf-8"))
    board = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))
    checks = [{"criterio": c["check"], "status": c["status"], "detalhe": c["detail"]}
              for c in validate_script(script, cfg)]
    texts = [scene["texto"] for scene in board["cenas"]]
    findings = [f for f in review_storyboard(board) if f["criterio"] in BLOCKING_FINDINGS]
    repeated = len(texts) - len({t.casefold() for t in texts})
    accents = missing_accents(" ".join(texts))
    content_type = str(cfg.get_path("roteiro.tipo_conteudo", "biblico")).lower()
    needs_research = bool(script.get("research_manifest")) or cfg.get_path("research.require_evidence", False)
    for name, ok, detail in (
        ("storyboard_sem_risco", not findings, "; ".join(f"{f['criterio']} {f['cenas']}" for f in findings)),
        ("quadros_dirigidos", content_type != "ficcao" or all(s.get("quadro") for s in board["cenas"]),
         f"{sum(not s.get('quadro') for s in board['cenas'])} cena(s) sem quadro"),
        ("sem_narracao_repetida", repeated == 0, f"{repeated} cena(s)"),
        ("acentuacao_das_cenas", not accents, ", ".join(accents)),
        # Biblical fidelity and sourced facts need a person, by the editorial rules.
        ("sem_revisao_humana_obrigatoria", content_type == "ficcao" and not needs_research, content_type),
    ):
        checks.append({"criterio": name, "status": "PASS" if ok else "FAIL", "detalhe": "" if ok else detail})
    unknown = unknown_words(" ".join(texts))
    checks.append({"criterio": "ortografia", "status": "NOT_RUN" if unknown is None else "FAIL" if unknown else "PASS",
                   "detalhe": "hunspell pt_BR ausente" if unknown is None else ", ".join(unknown)})
    return checks


def technical_status(state, ep_id: str, ep_dir: Path, cfg) -> dict | None:
    """The stored technical decision, only while content and policy are unchanged."""
    if not enabled(cfg):
        return None
    row = state.kv_get(f"technical_review:{ep_id}")
    try:
        policy = load(cfg)
    except PolicyError:
        return None
    if (not row or not policy["technical"] or row["content_hash"] != content_hash(ep_dir)
            or row["policy_sha256"] != policy["sha256"]):
        return None
    return row


def review(state, ep_id: str, ep_dir: Path, cfg, policy: dict) -> dict:
    checks = technical_checks(ep_dir, cfg)
    row = {"category": "TECNICA_AUTOMATICA", "approved": not failed(checks), "policy_id": policy["id"],
           "policy_sha256": policy["sha256"], "content_hash": content_hash(ep_dir), "checks": checks,
           "human": False, "publication_eligible": False, "ts": datetime.now(timezone.utc).isoformat()}
    state.kv_set(f"technical_review:{ep_id}", row)
    return row
