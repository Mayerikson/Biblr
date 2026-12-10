"""Inspeção editorial determinística de um storyboard, somente leitura."""
from __future__ import annotations

import re

from .storyboard import SHOT_MOTION, _normalize_visual_text

_CLAUSE_BOUNDARY = re.compile(r"[.;!?\n]|\b(?:mas|porem|contudo)\b")
_NEGATION = re.compile(r"\b(?:nao|sem|evite|evitar|nunca|proibido)\b")
_TIGHT_FRAMING = re.compile(r"\b(?:macro|close[ -]?up|primeirissimo plano)\b")
_WIDE_FRAMING = re.compile(r"\b(?:plano aberto|plano geral|plano panoramico)\b")
_HISTORICAL_RISK = re.compile(
    r"\b(?:fotografia historica autentica|posicao arqueologica exata|"
    r"inscric(?:ao|oes) legi(?:vel|veis) inventad[ao]s?|"
    r"inscric(?:ao|oes) inventad[ao]s? legi(?:vel|veis))\b"
)
_EXTERNAL_REFERENCE = re.compile(
    r"\b(?:fac[- ]simile|reproducao (?:exata|identica)|replica exata)\b"
)


def _positive_cue(text: str, pattern: re.Pattern[str]) -> str | None:
    """Retorna um indício explícito com triagem simples de negação por trecho."""
    for clause in _CLAUSE_BOUNDARY.split(text):
        for match in pattern.finditer(clause):
            prefix = clause[:match.start()].rsplit(",", 1)[-1]
            if not _NEGATION.search(prefix):
                return match.group()
    return None


def review_storyboard(board: object) -> list[dict]:
    """Registra indícios para revisão humana, conservando o conteúdo de entrada."""
    scenes = board.get("cenas") if isinstance(board, dict) else None
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("storyboard deve conter uma lista não vazia de cenas")
    if any(not isinstance(scene, dict) or type(scene.get("id")) is not int
           or scene["id"] < 1 for scene in scenes):
        raise ValueError("cada cena deve ter um ID inteiro positivo")
    if len({scene["id"] for scene in scenes}) != len(scenes):
        raise ValueError("IDs de cena duplicados")

    findings = []
    previous_id = None
    previous_description = ""
    previous_setup = None
    for scene in scenes:
        scene_id = scene["id"]
        description = scene.get("descricao")
        text = _normalize_visual_text(description) if isinstance(description, str) else ""
        normalized = " ".join(re.findall(r"\w+", text))
        shot, movement = scene.get("plano"), scene.get("movimento")
        setup = ((shot, movement) if isinstance(shot, str) and isinstance(movement, str)
                 and shot in SHOT_MOTION and movement in SHOT_MOTION.values() else None)
        if normalized and normalized == previous_description:
            findings.append({
                "criterio": "composicao_repetida", "cenas": [previous_id, scene_id],
                "evidencia": "descrição visual equivalente após normalização",
            })
        if setup and setup == previous_setup:
            findings.append({
                "criterio": "camera_repetida", "cenas": [previous_id, scene_id],
                "evidencia": f"{shot} / {movement}",
            })

        framing = _TIGHT_FRAMING if shot in ("wide", "medium", "birds_eye") else (
            _WIDE_FRAMING if shot == "close_up" else None
        )
        checks = (
            ("conflito_de_plano", framing),
            ("risco_historico", _HISTORICAL_RISK),
            ("referencia_visual_externa", _EXTERNAL_REFERENCE),
        )
        for criterion, pattern in checks:
            if pattern and (cue := _positive_cue(text, pattern)):
                findings.append({"criterio": criterion, "cenas": [scene_id], "evidencia": cue})

        previous_id, previous_description, previous_setup = scene_id, normalized, setup

    return findings
