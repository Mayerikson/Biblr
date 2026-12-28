"""M4-05 OpenAI reserve qualification: offline benchmark fixtures, never dispatch.

Reuse the existing benchmark parser/rubric/ceiling, short-script gate, Budget
and task planner. A catalog listing is not evidence of funds, model support,
rights or quality. No credentials, transport, file IO, or real model calls.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
import hashlib

from scripts.benchmark_models import (
    MAX_OUTPUT_TOKENS_EST, RESPONSE_BYTES_LIMIT, RUBRIC_VERSION, parse_json,
)
from labs.mvp4.short_script import build_short_prompt, review_short_script
from labs.mvp4.task_failover import OPENAI_SLOTS, plan_script
from vbp.budget import Budget, BudgetExceeded, estimate_tokens
from vbp.multimodal.contracts import decimal_amount, require_aware

DATASET_VERSION = "m4-05-fiction-30s-openai-fixture-v1"


@dataclass(frozen=True)
class CatalogSnapshot:
    """Explicit, synthetic model IDs per slot; never infer IDs from a count."""
    slot: str
    model_ids: frozenset[str]
    verified_at: datetime
    valid_until: datetime

    def includes(self, slot, model, now):
        try:
            return (self.slot == slot and slot in OPENAI_SLOTS
                    and isinstance(self.model_ids, frozenset)
                    and model in self.model_ids
                    and require_aware(self.verified_at, field_name="catalog_verified_at")
                    <= now < require_aware(self.valid_until, field_name="catalog_valid_until"))
        except (TypeError, ValueError, AttributeError):
            return False


@dataclass(frozen=True)
class FixtureResponse:
    """Simulated usage and output, not measured or billable provider evidence."""
    raw: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    finish_reason: str = "stop"
    reported_cost_brl: Decimal | None = None


def bounded_fixture_payload(model: str, prompt: str, max_completion_tokens: int) -> dict:
    """In-memory Chat Completions request shape ONLY; no sender is provided."""
    if (not isinstance(model, str) or not model.strip()
            or not isinstance(prompt, str) or not prompt.strip()
            or type(max_completion_tokens) is not int
            or not 1 <= max_completion_tokens <= MAX_OUTPUT_TOKENS_EST):
        raise ValueError("invalid bounded fixture payload")
    return {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"},
        "max_completion_tokens": max_completion_tokens,
        "n": 1, "stream": False, "store": False,
    }


def benchmark_openai_fixtures(request, registry, evidence, grants, *,
                              catalogs, responses, cfg, episode, now,
                              max_completion_tokens, max_tokens_est,
                              max_calls=2):
    """Compare one fixture per eligible reserve using the *same* short prompt.

    A successful fixture is a structural check, never quality approval. This
    comparison is distinct from the existing first-success failover executor.
    Missing/ambiguous usage or nonzero reported cost stops the comparison.
    """
    now = require_aware(now, field_name="now")
    if (type(max_calls) is not int or not 1 <= max_calls <= len(OPENAI_SLOTS)
            or type(max_tokens_est) is not int or max_tokens_est < 1
            or type(max_completion_tokens) is not int
            or not 1 <= max_completion_tokens <= MAX_OUTPUT_TOKENS_EST):
        raise ValueError("invalid fixture ceilings")
    report = {
        "schema": "m4-05-openai-benchmark-fixture-v1",
        "dataset_version": DATASET_VERSION, "rubric_version": RUBRIC_VERSION,
        "operation": "generate_script", "status": "BLOCKED",
        "fixture_only": True, "inference": "NOT_RUN", "live_requests_allowed": False,
        "promotion": "NOT_APPROVED", "editorial_approval": "PENDING",
        "actual_billing_brl": "UNKNOWN", "incremental_cash_brl": 0,
        "selected_model": None, "outcomes": [], "catalog_checks": [],
        "limits": {"attempts": max_calls, "tokens_est": max_tokens_est,
                   "max_completion_tokens": max_completion_tokens, "retries": 0,
                   "estimated_cost_brl": "0"},
    }

    # Only compare the same authorized 30-second, 140-wpm, 45-94 word gate.
    if (cfg.get_path("video.duracao_alvo_min") != 0.5
            or cfg.get_path("video.palavras_por_minuto") != 140
            or cfg.get_path("roteiro.tolerancia_palavras", 0.35) != 0.35):
        return dict(report, reason="outside_fixed_short_fixture")
    try:
        prompt = build_short_prompt(episode, cfg)
    except (ValueError, TypeError, KeyError, AttributeError):
        return dict(report, reason="invalid_short_fixture")
    report["prompt_sha256"] = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    report["estimated_input_tokens"] = estimate_tokens(prompt)

    # Catalog identity/freshness is an extra restriction, not an authorization.
    # Keep all free-tier candidates in the planner so reserves cannot leapfrog them.
    scoped_evidence = dict(evidence)
    for item in registry.matching("text", "generate_script"):
        slot, model = item.provider_id, item.model_id
        if slot not in OPENAI_SLOTS:
            continue
        snapshot = catalogs.get(slot)
        present = isinstance(snapshot, CatalogSnapshot) and snapshot.includes(slot, model, now)
        report["catalog_checks"].append({"provider": slot, "model": model,
                                         "status": "FIXTURE_MATCH" if present else "BLOCKED"})
        if not present:
            scoped_evidence.pop((slot, model), None)
    plan, routing = plan_script(request, registry, scoped_evidence, grants, now=now,
                                max_attempts=max_calls, max_cost_brl="0",
                                qualification=True)
    report["routing"] = routing
    if not plan:
        return dict(report, reason="no_qualified_fixture_candidate")
    if any(attempt.request.requested_provider not in OPENAI_SLOTS for attempt in plan):
        return dict(report, reason="free_candidate_first")

    budget = Budget(max_llm_calls=max_calls, max_tokens_est=max_tokens_est,
                    max_cost_brl=0, max_retries_per_stage=0, max_scenes=1,
                    max_seconds=60)
    accepted = 0
    stop_reason = None
    for attempt in plan:
        slot, model = attempt.request.requested_provider, attempt.request.requested_model
        row = {"provider": slot, "model": model, "family": scoped_evidence[(slot, model)].family,
               "technical_status": "NOT_RUN", "semantic_review": "PENDING"}
        body = bounded_fixture_payload(model, prompt, max_completion_tokens)
        # Same method and cap for both slots. No body/prompt/response exported.
        row["request_shape"] = {"max_completion_tokens": body["max_completion_tokens"],
                                "n": body["n"], "stream": body["stream"],
                                "store": body["store"], "json_mode": True}
        reserved_tokens = report["estimated_input_tokens"] + body["max_completion_tokens"]
        try:
            budget.reserve_llm(tokens_est=reserved_tokens, cost_est=float(attempt.estimated_cost))
        except BudgetExceeded:
            stop_reason = "fixture_budget_exceeded"
            break
        row["estimated_tokens_reserved"] = reserved_tokens
        report["outcomes"].append(row)
        result = responses.get((slot, model))
        if not isinstance(result, FixtureResponse) or any(
                type(value) is not int or value < 0
                for value in (result.prompt_tokens, result.completion_tokens, result.latency_ms)):
            stop_reason = "fixture_usage_unknown"
            break
        if (result.completion_tokens > body["max_completion_tokens"]
                or result.prompt_tokens + result.completion_tokens > reserved_tokens):
            stop_reason = "fixture_usage_exceeds_reservation"
            break
        try:
            cost = decimal_amount(result.reported_cost_brl, field_name="fixture_cost")
        except (TypeError, ValueError):
            stop_reason = "fixture_cost_unknown"
            break
        if cost != 0:
            stop_reason = "fixture_cost_not_zero"
            break
        row.update(fixture_prompt_tokens=result.prompt_tokens,
                   fixture_completion_tokens=result.completion_tokens,
                   fixture_latency_ms=result.latency_ms, fixture_reported_cost_brl=str(cost))
        if result.finish_reason in ("length", "content_filter"):
            row.update(technical_status="FAIL", failed_checks=["incomplete_fixture"])
            continue
        if result.finish_reason != "stop":
            stop_reason = "fixture_completion_unknown"
            break
        try:
            if not isinstance(result.raw, str) or len(result.raw.encode("utf-8")) > RESPONSE_BYTES_LIMIT:
                raise ValueError("invalid fixture output")
        except (TypeError, ValueError, UnicodeError):
            row.update(technical_status="FAIL", failed_checks=["invalid_fixture_output"])
            continue
        try:
            parsed = parse_json(result.raw)
        except (TypeError, ValueError, RecursionError):
            row.update(technical_status="FAIL", failed_checks=["invalid_json"])
            continue
        gate, _ = review_short_script(parsed, cfg)  # no repair or script export
        row.update(technical_status="PASS" if gate["status"] == "PASS" else "FAIL",
                   words=gate["source_words"], failed_checks=gate["source_failed_checks"],
                   gate_reason=gate["reason"])
        accepted += int(gate["status"] == "PASS")

    report.update(fixture_budget=budget.report(), technical_passes=accepted,
                  technical_failures=sum(x["technical_status"] == "FAIL" for x in report["outcomes"]),
                  estimated_brl_per_technical_fixture_pass=(
                      "0" if accepted and stop_reason is None else None))
    if stop_reason:
        return dict(report, reason=stop_reason)
    return dict(report, status="FIXTURE_REVIEW_ONLY" if accepted else "BLOCKED",
                reason="editorial_review_pending" if accepted else "no_technical_fixture_pass")
