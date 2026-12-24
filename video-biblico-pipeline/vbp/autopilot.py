"""Unattended loop over the existing pipeline.

It only decides *when* to call Pipeline.run. The human approval of script and
storyboard, budgets, provider limits and explicit LIVE flags stay where they
were, and it always stops at RENDER: publishing is never automatic.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from . import approval, autonomy, gpu_queue

MAX_FAILURES = 2          # same limit as the rest of the project
FAILURE_WAIT_S = 600
BLOCKED_WAIT_S = 3600     # daily quotas, missing keys, offline model
FINAL = frozenset({"PUBLICADO"})


def _waiting_for_human(state, ep_id: str, ep_dir: Path, cfg) -> bool:
    if not (ep_dir / "roteiro.json").is_file() or not (ep_dir / "storyboard.json").is_file():
        return False
    last = state.latest_approval(ep_id)
    if last and last["decision"] != "APROVADO":
        # A requested change is work for the engine until a new version exists.
        return last["content_hash"] != approval.content_hash(ep_dir)
    if approval.is_approved(state, ep_id, ep_dir)[0]:
        return False
    if autonomy.enabled(cfg) and not (last and last["decision"] == "APROVADO"):
        try:
            if autonomy.load(cfg)["technical"]:
                row = autonomy.technical_status(state, ep_id, ep_dir, cfg)
                return bool(row and not row["approved"])
        except autonomy.PolicyError:
            pass
    return True


def _finished(state, ep_id: str, ep_dir: Path) -> Path | None:
    artifact = state.artifact(ep_id, "RENDER")
    if artifact and artifact["input_hash"] == approval.content_hash(ep_dir):
        path = Path(artifact["path"])
        return path if path.is_file() else None
    return None


def _ready_text(ep_id: str, ep_dir: Path, video: Path) -> str:
    text = f"{ep_id}: vídeo pronto para sua conferência em {video}"
    try:
        report = json.loads((ep_dir / "relatorio.json").read_text(encoding="utf-8"))
        if report["falhas_criticas"]:
            text += f"\nFalhas críticas: {', '.join(report['falhas_criticas'])}"
        text += f"\nRelatório: {ep_dir / 'relatorio.md'}"
    except (OSError, ValueError, KeyError):
        text += "\nRelatório indisponível; rode episode-report"
    return text


def one_pass(cfg, state, make_pipeline, *, notify=None, only: str | None = None,
             clock=time.time) -> list[dict]:
    """Advance every episode as far as it can go now."""
    config = json.dumps(dict(cfg),
                        sort_keys=True, default=str, ensure_ascii=False)
    if autonomy.enabled(cfg):
        try:
            config += autonomy.load(cfg)["sha256"]  # a renewed policy earns a fresh attempt
        except autonomy.PolicyError as exc:
            config += str(exc)
    results = []

    def tell(ep_id: str, kind: str, key: str, text: str) -> None:
        """Send each distinct notice once; a failed send is retried next pass."""
        slot = f"autopilot_notice:{ep_id}:{kind}"
        if notify is None or state.kv_get(slot) == key:
            return
        try:
            notify(text)
        except Exception as exc:  # network trouble must not stop production
            results.append({"episodio": ep_id, "situacao": "AVISO_NAO_ENVIADO",
                            "detalhe": type(exc).__name__})
            return
        state.kv_set(slot, key)

    def ask_review(ep_id: str, ep_dir: Path) -> None:
        tell(ep_id, "review", approval.content_hash(ep_dir),
             approval.review_summary(ep_id, ep_dir))
        results.append({"episodio": ep_id, "situacao": "AGUARDANDO_SEU_OK",
                        "detalhe": str(ep_dir / "roteiro.md")})

    for episode in state.episodes():
        ep_id = episode["id"]
        if episode["status"] in FINAL or (only and ep_id != only):
            continue
        ep_dir = cfg.workspace / "episodios" / ep_id
        if _waiting_for_human(state, ep_id, ep_dir, cfg):
            ask_review(ep_id, ep_dir)
            continue
        done = _finished(state, ep_id, ep_dir)
        if done:
            tell(ep_id, "done", approval.content_hash(ep_dir),
                 _ready_text(ep_id, ep_dir, done))
            results.append({"episodio": ep_id, "situacao": "PRONTO", "detalhe": str(done)})
            continue

        # A changed script, decision or configuration earns a fresh attempt.
        last = state.latest_approval(ep_id) or {}
        inputs = hashlib.sha256("\0".join([
            config, approval.content_hash(ep_dir), str(last.get("id")), gpu_queue.signal(cfg, ep_dir),
        ]).encode("utf-8")).hexdigest()
        slot = f"autopilot_attempt:{ep_id}"
        attempt = state.kv_get(slot) or {}
        if attempt.get("inputs") != inputs:
            attempt = {"inputs": inputs, "failures": 0, "next": 0}
        if attempt["failures"] >= MAX_FAILURES:
            results.append({"episodio": ep_id, "situacao": "PARADO",
                            "detalhe": attempt.get("reason", "")})
            continue
        if clock() < attempt["next"]:
            results.append({"episodio": ep_id, "situacao": "AGUARDANDO_NOVA_TENTATIVA",
                            "detalhe": attempt.get("reason", "")})
            continue

        summary = make_pipeline().run(ep_id, until="RENDER")
        stage = summary["stages"][-1] if summary["stages"] else {}
        reason = f"{stage.get('stage', '-')}: {stage.get('reason', '')}"
        status = summary["status"]
        if status == "CANCELLED":
            raise KeyboardInterrupt
        done = _finished(state, ep_id, ep_dir)
        if done:
            state.kv_set(slot, {"inputs": inputs, "failures": 0, "next": 0})
            tell(ep_id, "done", approval.content_hash(ep_dir),
                 _ready_text(ep_id, ep_dir, done))
            results.append({"episodio": ep_id, "situacao": "PRONTO", "detalhe": str(done)})
            continue
        if status == "BLOCKED" and _waiting_for_human(state, ep_id, ep_dir, cfg):
            ask_review(ep_id, ep_dir)
            continue
        failures = attempt["failures"] + (status == "FAIL")
        # Scripts are written during the run, so store what the next pass sees.
        inputs = hashlib.sha256("\0".join([
            config, approval.content_hash(ep_dir), str(last.get("id")), gpu_queue.signal(cfg, ep_dir),
        ]).encode("utf-8")).hexdigest()
        state.kv_set(slot, {
            "inputs": inputs, "failures": failures, "reason": reason[:500],
            "next": clock() + (FAILURE_WAIT_S if status == "FAIL" else BLOCKED_WAIT_S),
        })
        stopped = failures >= MAX_FAILURES
        tell(ep_id, "problem", hashlib.sha256(f"{inputs}{reason}{stopped}".encode()).hexdigest(),
             f"{ep_id}: {'parado após 2 falhas' if stopped else 'pausado'}\n{reason[:1500]}")
        results.append({"episodio": ep_id, "situacao": "PARADO" if stopped else status,
                        "detalhe": reason[:500]})
    return results
