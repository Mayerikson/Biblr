"""Gate de aprovação humana (revisão teológica).

A aprovação vale para um conteúdo específico: grava o SHA-256 de roteiro+storyboard.
Se qualquer um mudar depois, a aprovação deixa de valer e o episódio volta a AGUARDANDO_APROVACAO.
Canais: CLI (padrão) ou Telegram (lista de chat IDs autorizados; padrão reaproveitado do Fitness Manager).
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from .state import State, sha256_text


def content_hash(ep_dir: Path) -> str:
    parts = []
    for name in ("roteiro.json", "storyboard.json"):
        p = ep_dir / name
        parts.append(p.read_text(encoding="utf-8") if p.exists() else "")
    return sha256_text(*parts)


def _research_release_check(state: State, ep_dir: Path) -> tuple[bool, str]:
    """Revalidate current human research decisions before final episode approval."""
    script_path = ep_dir / "roteiro.json"
    if not script_path.exists():
        return True, ""
    try:
        script = json.loads(script_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False, "roteiro.json inválido para conferência de pesquisa"
    manifest = script.get("research_manifest")
    # Persisted episode policy prevents silently bypassing the research gate by
    # deleting research_manifest from roteiro.json after grounded generation.
    required_marker = state.kv_get(
        f"research_required:{ep_dir.name}", None
    )
    if manifest is None:
        if isinstance(required_marker, dict) and required_marker.get("required") is True:
            return False, "pesquisa obrigatória para este episódio: manifesto ausente"
        return True, ""
    if not isinstance(manifest, dict):
        return False, "manifesto de pesquisa inválido"
    if manifest.get("script_release_gate") != "PASS":
        return False, "pesquisa pendente: fontes e afirmações precisam de aprovação humana"
    source_ids = manifest.get("source_ids")
    claim_ids = manifest.get("claim_ids")
    manifest_claims = manifest.get("claims")
    sections = script.get("secoes")
    if (
        not isinstance(source_ids, list) or not source_ids
        or not all(isinstance(item, str) and item for item in source_ids)
        or len(source_ids) != len(set(source_ids))
        or not isinstance(claim_ids, list) or not claim_ids
        or not all(isinstance(item, str) and item for item in claim_ids)
        or len(claim_ids) != len(set(claim_ids))
        or not isinstance(manifest_claims, list) or not manifest_claims
        or not isinstance(sections, list)
    ):
        return False, "manifesto sem IDs válidos de fontes/afirmações ou seções"
    manifest_claim_ids = [
        item.get("claim_id") for item in manifest_claims if isinstance(item, dict)
    ]
    section_claim_ids = sorted({
        claim_id
        for section in sections if isinstance(section, dict)
        for claim_id in (section.get("claim_ids") or [])
        if isinstance(claim_id, str)
    })
    evidence_source_ids = sorted({
        evidence.get("source_id")
        for claim in manifest_claims if isinstance(claim, dict)
        for evidence in (claim.get("evidence") or [])
        if isinstance(evidence, dict) and isinstance(evidence.get("source_id"), str)
    })
    if (
        sorted(manifest_claim_ids) != sorted(claim_ids)
        or section_claim_ids != sorted(claim_ids)
        or evidence_source_ids != sorted(source_ids)
    ):
        return False, "IDs do manifesto não correspondem às claims, seções e evidências do roteiro"
    if (
        manifest.get("source_review_gate") != "PASS"
        or manifest.get("claim_review_gate") != "PASS"
    ):
        return False, "manifesto não comprova aprovação humana de fontes e afirmações"
    try:
        from .research_store import ResearchStore
        from .source_review import latest_source_reviews
        from .claim_review import latest_claim_reviews
        store = ResearchStore(state)
        source_reviews = latest_source_reviews(store, source_ids)
        claim_reviews = latest_claim_reviews(store, claim_ids)
    except Exception as exc:
        return False, f"não foi possível revalidar as revisões da pesquisa: {exc}"
    if any(
        source_id not in source_reviews
        or source_reviews[source_id].get("decision") != "VERIFIED"
        for source_id in source_ids
    ):
        return False, "revisão de fonte ausente, rejeitada ou obsoleta; atualizar pesquisa"
    if any(
        claim_id not in claim_reviews
        or claim_reviews[claim_id].get("decision") != "APPROVED"
        for claim_id in claim_ids
    ):
        return False, "revisão de afirmação ausente, rejeitada ou obsoleta; atualizar pesquisa"
    return True, "fontes e afirmações aprovadas e hashes atuais"


def is_approved(state: State, ep_id: str, ep_dir: Path) -> tuple[bool, str]:
    research_ok, research_reason = _research_release_check(state, ep_dir)
    if not research_ok:
        return False, research_reason
    last = state.latest_approval(ep_id)
    if not last:
        return False, "nenhuma aprovação registrada"
    if last["decision"] != "APROVADO":
        return False, f"ajuste solicitado: {last.get('note') or '-'}"
    if last["content_hash"] != content_hash(ep_dir):
        return False, "conteúdo mudou depois da aprovação (hash diferente) — revisar de novo"
    return True, f"aprovado por {last['approver']} em {last['ts']}"


def approve(state: State, ep_id: str, ep_dir: Path, approver: str, note: str = "") -> str:
    if not (ep_dir / "roteiro.json").exists() or not (ep_dir / "storyboard.json").exists():
        raise ValueError("roteiro/storyboard ainda não existem para este episódio")
    research_ok, research_reason = _research_release_check(state, ep_dir)
    if not research_ok:
        raise ValueError(research_reason)
    h = content_hash(ep_dir)
    state.record_approval(ep_id, "APROVADO", approver, h, note)
    state.set_status(ep_id, "APROVADO")
    return h


def request_changes(state: State, ep_id: str, ep_dir: Path, approver: str, reason: str) -> None:
    if not state.episode(ep_id) or not (ep_dir / "roteiro.json").exists():
        raise ValueError(f"episódio {ep_id} não existe ou ainda não tem roteiro")
    state.record_approval(ep_id, "AJUSTE_SOLICITADO", approver, content_hash(ep_dir), reason)
    state.set_status(ep_id, "AJUSTE_SOLICITADO")


def review_summary(ep_id: str, ep_dir: Path, max_chars: int = 3800) -> str:
    script = json.loads((ep_dir / "roteiro.json").read_text(encoding="utf-8"))
    board = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))
    dist: dict[str, int] = {}
    for s in board["cenas"]:
        dist[s["plano"]] = dist.get(s["plano"], 0) + 1
    lines = [f"Revisão {ep_id}: {script['titulo']}", f"Thumb: {script['texto_thumbnail']}", "",
             "Seções:"] + [f"{i}. {s.get('titulo', '')}" for i, s in enumerate(script["secoes"], 1)]
    from .packaging import load as load_titles
    titles = load_titles(ep_dir)
    if titles:
        lines += ["", "Títulos (a avaliação é editorial, não prevê cliques):"]
        for i, row in enumerate(titles, 1):
            notes = [c["criterio"] for c in row["avaliacao"] if c["status"] != "PASS"]
            lines.append(f"{i}. {row['titulo']}" + (f" [rever: {', '.join(notes)}]" if notes else ""))
        lines.append(f"Para trocar: /titulo {ep_id} 2")
    lines += ["", f"Cenas: {len(board['cenas'])} | Planos: {dist}", "",
              f"Responda /aprovar {ep_id}  ou  /ajustar {ep_id} <motivo>",
              f"Roteiro completo: {ep_dir / 'roteiro.md'}"]
    return "\n".join(lines)[:max_chars]


class Telegram:
    def __init__(self, token: str, allowed_chat_ids: set[int]):
        if not token or not allowed_chat_ids:
            raise ValueError("Telegram exige token e ao menos um chat ID autorizado (variáveis de ambiente)")
        self.base = f"https://api.telegram.org/bot{token}/"
        self.allowed = allowed_chat_ids

    def _call(self, method: str, payload: dict) -> dict:
        req = urllib.request.Request(self.base + method, data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
        if not data.get("ok"):
            raise RuntimeError(f"Telegram recusou {method}")
        return data

    def send(self, text: str) -> None:
        for chat in self.allowed:
            self._call("sendMessage", {"chat_id": chat, "text": text[:4000]})

    def poll_once(self, state: State, workspace: Path, on_clips=None) -> list[str]:
        """Processa comandos pendentes UMA vez (sem daemon). Offset persistido → idempotente."""
        offset = int(state.kv_get("telegram_offset", 0))
        updates = self._call("getUpdates", {"offset": offset, "timeout": 0}).get("result", [])
        handled = []
        for upd in updates:
            state.kv_set("telegram_offset", int(upd["update_id"]) + 1)
            msg = upd.get("message") or {}
            chat = (msg.get("chat") or {}).get("id")
            text = (msg.get("text") or "").strip()
            if chat not in self.allowed or not text.startswith("/"):
                continue  # remetente não autorizado: ignorado
            parts = text.split(maxsplit=2)
            cmd, ep_id = parts[0].lower(), (parts[1].upper() if len(parts) > 1 else "")
            ep_dir = workspace / "episodios" / ep_id
            who = f"telegram:{chat}"
            if cmd not in ("/aprovar", "/ajustar", "/titulo", "/clipes") or not ep_id:
                continue
            if not state.episode(ep_id):  # também impede que o texto recebido vire caminho de arquivo
                handled.append(f"{ep_id[:20]}: episódio desconhecido")
                continue
            try:
                if cmd == "/aprovar":
                    approve(state, ep_id, ep_dir, who)
                    handled.append(f"{ep_id} aprovado")
                elif cmd == "/clipes":
                    if on_clips is None:
                        raise ValueError("vídeo por IA desligado")
                    handled.append(f"{ep_id} clipes aprovados: {on_clips(ep_id, ep_dir, who)}")
                elif cmd == "/titulo":
                    from .packaging import choose
                    title = choose(state, ep_id, ep_dir, int(parts[2]) if len(parts) > 2 and parts[2].isdecimal() else 0)
                    handled.append(f"{ep_id} título: {title}")
                else:
                    request_changes(state, ep_id, ep_dir, who, parts[2] if len(parts) > 2 else "sem motivo")
                    handled.append(f"{ep_id} ajuste solicitado")
            except (ValueError, PermissionError) as exc:
                handled.append(f"{ep_id}: {exc}")
        return handled
