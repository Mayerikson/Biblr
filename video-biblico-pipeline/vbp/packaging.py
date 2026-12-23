"""Alternative titles for the owner to choose. Checks are editorial, not CTR."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .config import ROOT
from .ptbr import missing_accents
from .script import BANNED, full_text, render_template, save_script

FILE = "titulos.json"


def _terms(text: str) -> set[str]:
    return {w for w in re.findall(r"\w+", text.lower()) if len(w) > 3}


def review_title(title: str, thumbnail: str, spoken: str) -> list[dict]:
    terms, shown = _terms(title), _terms(thumbnail)
    script_terms = {w[:5] for w in _terms(spoken)}
    supported = sum(w[:5] in script_terms for w in terms)
    letters = [c for c in title if c.isalpha()]
    checks = (
        ("cabe_no_celular", len(title) <= 60, f"{len(title)} caracteres"),
        ("complementa_a_thumbnail", not terms & shown, ", ".join(sorted(terms & shown))),
        ("promessa_no_roteiro", bool(terms) and supported >= len(terms) / 2, f"{supported} de {len(terms)} termos"),
        ("sem_caixa_alta", bool(letters) and sum(c.isupper() for c in letters) <= len(letters) / 2, ""),
        ("sem_isca", not any(b in title.lower() for b in BANNED), ""),
        ("acentuacao", not missing_accents(title), ", ".join(missing_accents(title))),
    )
    return [{"criterio": name, "status": "PASS" if ok else "WARN", "detalhe": detail} for name, ok, detail in checks]


def script_digest(ep_dir: Path) -> str:
    return hashlib.sha256((ep_dir / "roteiro.json").read_bytes()).hexdigest()


def load(ep_dir: Path) -> list[dict]:
    """Candidates that still belong to the current script."""
    try:
        data = json.loads((ep_dir / FILE).read_text(encoding="utf-8"))
        return data["candidatos"] if data["roteiro_sha256"] == script_digest(ep_dir) else []
    except (OSError, ValueError, KeyError):
        return []


def propose(llm, ep_id: str, ep_dir: Path, temperature: float = 0.7) -> list[dict]:
    script = json.loads((ep_dir / "roteiro.json").read_text(encoding="utf-8"))
    spoken = full_text(script)
    template = (ROOT / "prompts" / "titulos.md").read_text(encoding="utf-8")
    data, _ = llm.json(render_template(template, {
        "TITULO": script["titulo"], "THUMBNAIL": script["texto_thumbnail"], "ROTEIRO": spoken[:12000],
    }), temperature=temperature, stage="STORYBOARD", episode=ep_id, use_cache=False, store_response=False)
    items = data.get("titulos") if isinstance(data, dict) else None
    current = {"titulo": script["titulo"], "hipotese": "título atual"}
    rows, seen = [], set()
    for item in [current, *(items if isinstance(items, list) else [])]:
        title = item.get("titulo") if isinstance(item, dict) else None
        if not isinstance(title, str):
            continue
        title = " ".join(title.split())
        if not 0 < len(title) <= 70 or title.lower() in seen or len(rows) == 4:
            continue
        seen.add(title.lower())
        rows.append({"titulo": title, "hipotese": str(item.get("hipotese") or "")[:200],
                     "avaliacao": review_title(title, script["texto_thumbnail"], spoken)})
    (ep_dir / FILE).write_text(json.dumps({
        "roteiro_sha256": script_digest(ep_dir), "candidatos": rows, "ctr": "NOT_ASSESSED"},
        ensure_ascii=False, indent=2), encoding="utf-8")
    return rows


def choose(state, ep_id: str, ep_dir: Path, number: int) -> str:
    """Apply a candidate before approval; approved content stays frozen."""
    last = state.latest_approval(ep_id)
    if last and last["decision"] == "APROVADO":
        raise ValueError("conteúdo já aprovado; peça um ajuste antes de trocar o título")
    rows = load(ep_dir)
    if not 1 <= number <= len(rows):
        raise ValueError("opção de título inexistente para o roteiro atual")
    title = rows[number - 1]["titulo"]
    script = json.loads((ep_dir / "roteiro.json").read_text(encoding="utf-8"))
    board = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))
    script["titulo"] = board["titulo"] = title
    save_script(ep_dir, script)
    (ep_dir / "storyboard.json").write_text(json.dumps(board, ensure_ascii=False, indent=2), encoding="utf-8")
    data = json.loads((ep_dir / FILE).read_text(encoding="utf-8"))
    data["roteiro_sha256"] = script_digest(ep_dir)
    (ep_dir / FILE).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return title
