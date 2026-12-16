"""CVI: resolvedor híbrido de classificação visual.

As regras contextuais fornecem a decisão-base. O LLM só pode propor uma
alternativa quando a confiança é válida e a margem determinística é baixa.
"""
from __future__ import annotations

import math

ALLOWED_VISUAL_TYPES = frozenset({
    "representacao_de_conservacao",
    "representacao_de_artefato",
    "reconstrucao_artistica",
    "visualizacao_geografica",
    "paisagem_historica",
    "ilustracao_narrativa",
})


def resolve_visual_type(
    rule_type: str,
    rule_scores: dict[str, int] | None,
    proposed_type: str | None,
    semantic_confidence: float | int | None,
    *,
    min_semantic_confidence: float = 0.90,
    max_rule_margin_for_override: int = 5,
) -> dict:
    """Resolve categoria sem aceitar confiança inválida ou pontuações não finitas."""
    valid_rule = (
        rule_type if isinstance(rule_type, str) and rule_type in ALLOWED_VISUAL_TYPES
        else "ilustracao_narrativa"
    )
    proposal = (
        proposed_type if isinstance(proposed_type, str) and proposed_type in ALLOWED_VISUAL_TYPES
        else None
    )
    if isinstance(semantic_confidence, bool) or not isinstance(semantic_confidence, (int, float)):
        confidence = 0.0
    else:
        try:
            confidence = float(semantic_confidence)
            if not math.isfinite(confidence):
                confidence = 0.0
        except (TypeError, ValueError, OverflowError):
            confidence = 0.0
    confidence = confidence if 0.0 <= confidence <= 1.0 else 0.0

    scores: dict[str, int] = {}
    if isinstance(rule_scores, dict):
        for key, value in rule_scores.items():
            if key not in ALLOWED_VISUAL_TYPES or isinstance(value, bool):
                continue
            if isinstance(value, int):
                scores[key] = max(0, value)
            elif isinstance(value, float) and math.isfinite(value):
                scores[key] = max(0, int(value))

    ranked = sorted(scores.values(), reverse=True)
    top_score = ranked[0] if ranked else 0
    second_score = ranked[1] if len(ranked) > 1 else 0
    margin = top_score - second_score

    if proposal is None:
        decision = valid_rule
        reason = "proposta semântica ausente ou inválida; mantida classificação determinística"
        accepted = False
    elif confidence < min_semantic_confidence:
        decision = valid_rule
        reason = "confiança semântica abaixo do limiar"
        accepted = False
    elif proposal == valid_rule:
        decision = valid_rule
        reason = "concordância entre regras e análise semântica"
        accepted = True
    elif proposal == "representacao_de_conservacao" and not scores.get(proposal):
        decision = valid_rule
        reason = "conservação exige evidência de procedimento na narração"
        accepted = False
    elif margin > max_rule_margin_for_override:
        decision = valid_rule
        reason = "evidência determinística predominante; proposta semântica não sobrescreve"
        accepted = False
    else:
        decision = proposal
        reason = "divergência com baixa margem determinística e alta confiança semântica"
        accepted = True

    return {
        "rule_type": valid_rule,
        "rule_scores": scores,
        "rule_margin": margin,
        "semantic_type": proposal,
        "semantic_confidence": confidence,
        "semantic_accepted": accepted,
        "decision": decision,
        "reason": reason,
        "resolver_version": "cvi-v1.2",
    }
