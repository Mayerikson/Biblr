"""M4-05 opt-in short fiction review, deterministic and offline.

Never dispatch an LLM, modify the input, approve media, or change legacy rules.
The CLI reads an explicitly selected local script and prints only counters/gates.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
from pathlib import Path

from vbp.config import Config
from vbp.script import (
    build_prompt, failed, full_text, target_words, validate_script, word_count, word_limits,
)
from vbp.storyboard import build_storyboard


def _budget(cfg) -> dict:
    """Only the authorized one-section short-fiction experiment (15–60 seconds)."""
    minutes = cfg.get_path("video.duracao_alvo_min")
    wpm = cfg.get_path("video.palavras_por_minuto")
    smin = cfg.get_path("roteiro.secoes_min")
    smax = cfg.get_path("roteiro.secoes_max")
    if (cfg.get_path("roteiro.tipo_conteudo") != "ficcao"
            or not isinstance(minutes, (int, float)) or isinstance(minutes, bool)
            or not 0.25 <= minutes <= 1
            or type(wpm) is not int or not 60 <= wpm <= 240
            or type(smin) is not int or type(smax) is not int
            or smin != 1 or smax != 1):
        raise ValueError("short fiction: unsupported profile")
    # The laboratory must not widen the original validator tolerance.
    tolerance = cfg.get_path("roteiro.tolerancia_palavras", 0.35)
    if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not 0 <= tolerance <= 0.35:
        raise ValueError("short fiction: invalid tolerance")
    words = target_words(cfg)
    low, high = word_limits(cfg)
    edge = max(1, words // 5)
    return {"target_seconds": minutes * 60, "wpm": wpm, "target_words": words,
            "min_words": low, "max_words": high,
            "allocation": {"gancho": edge, "secoes": words - 2 * edge, "conclusao": edge}}


def build_short_prompt(episode: dict, cfg) -> str:
    """Reuse existing prompt, refining only conflicting format hints for shorts."""
    budget = _budget(cfg)
    prompt = build_prompt(episode, cfg)
    allocation = budget["allocation"]
    overrides = {
        "abertura, 2 a 3 frases": f"abertura breve, cerca de {allocation['gancho']} palavras",
        "narração contínua desta parte": f"narração contínua inédita, cerca de {allocation['secoes']} palavras",
        "desfecho, 2 a 4 frases": f"desfecho breve, cerca de {allocation['conclusao']} palavras",
    }
    # Fail closed on a changed upstream template, not silent omission of guidance.
    for original, replacement in overrides.items():
        if prompt.count(original) != 1:
            raise ValueError("short fiction: upstream prompt format changed")
        prompt = prompt.replace(original, replacement, 1)
    return prompt + (
        "\n=== ORÇAMENTO DE NARRAÇÃO CURTA (SEM REPETIÇÕES) ===\n"
        f"A soma de gancho + texto da seção + conclusão deve totalizar aproximadamente "
        f"{budget['target_words']} palavras. As três partes são narradas em sequência; "
        "não copie o gancho na seção, nem reconte na conclusão a ação já narrada. "
        "Revise a contagem e a continuidade antes de devolver o único objeto JSON. "
        "Não alongue a história para preencher campos nem corte frases no meio.\n"
    )


def _parts(script: object) -> tuple[str, str, str] | None:
    if not isinstance(script, dict):
        return None
    sections = script.get("secoes")
    if not isinstance(sections, list) or len(sections) != 1 or not isinstance(sections[0], dict):
        return None
    fields = (script.get("gancho"), sections[0].get("texto"), script.get("conclusao"))
    if not all(isinstance(x, str) and x.strip() for x in fields):
        return None
    return tuple(fields)


def _sentences_repeated(parts: tuple[str, str, str]) -> int:
    """Count exact repeated complete sentences, not semantic similarity."""
    seen: set[str] = set()
    count = 0
    for part in parts:
        for sentence in re.split(r"(?<=[.!?…])\s+", part.strip()):
            sentence = " ".join(sentence.split())
            if not sentence or sentence[-1] not in ".!?…":
                continue
            if sentence in seen:
                count += 1
            seen.add(sentence)
    return count


def _prefix_copy(parts: tuple[str, str, str]) -> tuple[bool, str]:
    """Recognize only the whole hook copied verbatim at a sentence boundary."""
    hook, section, _ = (x.strip() for x in parts)
    if hook[-1] not in ".!?…" or not section.startswith(hook):
        return False, ""
    rest = section[len(hook):]
    if rest and not rest[0].isspace():
        return False, ""
    return True, rest.strip()


def review_short_script(script: object, cfg, *, repair_exact: bool = False) -> tuple[dict, dict | None]:
    """Return a sanitized diagnostic and an independent candidate; never approve it.

    Repair only a verbatim nonempty hook prefix with remaining section text and
    no unrelated upstream failures. Preserve all evidence and re-run validation.
    """
    budget = _budget(cfg)
    parts = _parts(script)
    report = {"schema": "m4-05-short-script-review-v1", "budget": budget,
              "status": "BLOCKED", "source_validation": "NOT_RUN",
              "candidate_validation": "NOT_RUN", "source_words": None, "candidate_words": None,
              "source_failed_checks": [], "candidate_failed_checks": [],
              "exact_hook_prefix": False, "exact_sentence_repeats_before": None,
              "exact_sentence_repeats_after": None, "removed_words": 0,
              "repair": "NOT_REQUESTED" if not repair_exact else "NOT_APPLICABLE",
              "reason": "invalid_narrative_shape", "editorial_approval": "PENDING",
              "storyboard": "NOT_RUN", "inference": "NOT_RUN", "render": "NOT_RUN",
              "incremental_cost_brl": 0}
    if parts is None:
        return report, None
    source_errors = [c["check"] for c in failed(validate_script(script, cfg))]
    source_words = word_count(full_text(script))
    prefix, remainder = _prefix_copy(parts)
    duplicates = _sentences_repeated(parts)
    report.update(source_validation="FAIL" if source_errors else "PASS",
                  source_words=source_words, source_failed_checks=source_errors,
                  exact_hook_prefix=prefix, exact_sentence_repeats_before=duplicates)
    candidate = copy.deepcopy(script)
    if repair_exact and prefix:
        if not remainder:
            report["repair"] = "BLOCKED_EMPTY_SECTION"
        elif set(source_errors) - {"duracao_estimada"}:
            report["repair"] = "BLOCKED_OTHER_VALIDATION"
        else:
            candidate["secoes"][0]["texto"] = remainder
            report["repair"] = "APPLIED_TO_COPY"
    candidate_parts = _parts(candidate)
    assert candidate_parts is not None
    candidate_errors = [c["check"] for c in failed(validate_script(candidate, cfg))]
    words = word_count(full_text(candidate))
    after = _sentences_repeated(candidate_parts)
    candidate_prefix, _ = _prefix_copy(candidate_parts)
    report.update(candidate_validation="FAIL" if candidate_errors else "PASS",
                  candidate_words=words, candidate_failed_checks=candidate_errors,
                  exact_sentence_repeats_after=after,
                  removed_words=source_words - words,
                  estimated_seconds=round(words * 60 / budget["wpm"], 1))
    if candidate_errors:
        report["reason"] = "existing_validator_failed"
    elif after or candidate_prefix:
        report["reason"] = "exact_repetition_requires_review"
    else:
        report.update(status="PASS", reason="technical_script_checks_only")
    return report, candidate


def plan_short_storyboard(script: object, cfg, *, repair_exact: bool = False) -> tuple[dict, dict | None, dict | None]:
    """Opt-in offline planning only after technical review; never grants media approval."""
    report, candidate = review_short_script(script, cfg, repair_exact=repair_exact)
    if report["status"] != "PASS":
        return report, None, None
    board, explanation = build_storyboard(candidate, cfg)
    report["storyboard"] = "PLANNED_OFFLINE"
    return report, board, explanation


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", required=True, type=Path)
    parser.add_argument("--seconds", type=int, default=30)
    parser.add_argument("--words-per-minute", type=int, default=140)
    parser.add_argument("--repair-exact", action="store_true",
                        help="try on an in-memory copy only; input is never changed")
    args = parser.parse_args(argv)
    cfg = Config({"roteiro": {"tipo_conteudo": "ficcao", "secoes_min": 1, "secoes_max": 1},
                  "video": {"duracao_alvo_min": args.seconds / 60,
                            "palavras_por_minuto": args.words_per_minute}})
    try:
        # Explicit byte cap; never print file paths, source text or provider data.
        with args.script.open("rb") as stream:
            data = stream.read(1_000_001)
        if len(data) > 1_000_000:
            raise ValueError("script input too large")
        report, _ = review_short_script(json.loads(data.decode("utf-8-sig")), cfg,
                                        repair_exact=args.repair_exact)
    except (ValueError, OSError, TypeError, KeyError, AttributeError, UnicodeError):
        report = {"status": "BLOCKED", "reason": "invalid_local_input_or_profile",
                  "inference": "NOT_RUN", "storyboard": "NOT_RUN", "render": "NOT_RUN",
                  "incremental_cost_brl": 0}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
