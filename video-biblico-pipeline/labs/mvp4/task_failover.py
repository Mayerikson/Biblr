"""M4-05 task qualification and bounded failover, fixture execution only.

Reuse CapabilityRequest, ProviderRegistry, decide_route, GovernedLLMClient,
Budget and the short-script gate. Do not construct real transports here.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from datetime import datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

from labs.mvp4 import provider_readiness as readiness
from labs.mvp4.short_script import build_short_prompt, review_short_script
from vbp.budget import Budget, BudgetExceeded
from vbp.llm import FakeProvider, LLMError
from vbp.multimodal.contracts import (
    AuthorizationGrant, Capability, CapabilityRequest, DecisionStatus, RouteMode,
    decimal_amount, require_aware,
)
from vbp.multimodal.dispatcher import DispatchBlocked
from vbp.multimodal.ledger import AuthorizationError, ReservationConflict
from vbp.multimodal.llm import GovernedLLMClient
from vbp.multimodal.registry import ProviderRegistry
from vbp.multimodal.router import decide_route

OPENAI_SLOTS = ("openai_1", "openai_2")
EXTRA_ALIASES = {"openai_1": "OPENAI_API_KEY_1", "openai_2": "OPENAI_API_KEY_2",
                 "anthropic": "ANTHROPIC_API_KEY"}
# Explicit operation IDs; no topic guesses and no new model is approved here.
TASKS = {
    "count_words": ("text", ("deterministic",), "LOCAL_EXISTING"),
    "validate_json": ("text", ("deterministic",), "LOCAL_EXISTING"),
    "review_short_script": ("text", ("deterministic",), "LOCAL_EXISTING"),
    "classify_text": ("text", ("slm", "llm"), "HOLD"),
    "extract_fields": ("text", ("slm", "llm"), "HOLD"),
    "summarize_text": ("text", ("slm", "llm"), "HOLD"),
    "generate_script": ("text", ("slm", "llm"), "FIXTURE_ONLY"),
    "generate_image": ("image_generation", ("specialized",), "HOLD"),
    "understand_image": ("image_understanding", ("specialized",), "HOLD"),
    "generate_video": ("video_production", ("specialized",), "HOLD"),
    "understand_video": ("video_intelligence", ("specialized",), "HOLD"),
    "compose_video": ("video_production", ("deterministic", "specialized"), "HOLD"),
    "synthesize_voice": ("voice", ("specialized",), "HOLD"),
    "transcribe_audio": ("audio", ("specialized",), "HOLD"),
    "generate_music": ("audio", ("specialized",), "HOLD"),
    "embed_text": ("text", ("specialized",), "HOLD"),
    "rerank_text": ("text", ("specialized",), "HOLD"),
}


def identify_task(operation: str) -> dict:
    entry = TASKS.get(operation) if isinstance(operation, str) else None
    if entry is None:
        return {"status": "BLOCKED", "reason": "unknown_operation"}
    capability, families, status = entry
    return {"operation": operation, "capability": capability,
            "model_families": list(families), "status": status}


def extended_candidate_config():
    """Reuse #400 metadata; replace its one OpenAI reserve with two disabled slots."""
    cfg = readiness.candidate_config()
    transports = cfg["llm"]["provedores"]
    providers = cfg["multimodal"]["providers"]
    base_transport = transports.pop("openai")
    base_provider = providers.pop("openai")
    for slot in OPENAI_SLOTS:
        transports[slot] = dict(base_transport, api_key_env=EXTRA_ALIASES[slot])
        providers[slot] = dict(base_provider, provider_id=slot)
    # Anthropic is presence-only: vbp.llm has no native Anthropic adapter yet.
    providers["anthropic"] = dict(base_provider, provider_id="anthropic")
    return cfg


def local_inventory(*, env_file: Path | None = None, aliases=None) -> dict:
    """Presence only, preserving #400's existing implementation and redaction."""
    aliases = dict(aliases or {})
    allowed = (set(readiness.CANDIDATES) - {"openai"}) | set(EXTRA_ALIASES)
    if any(k not in allowed or not isinstance(v, str)
           or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,127}", v)
           for k, v in aliases.items()):
        raise ValueError("invalid alias")
    legacy = readiness.readiness(env_file=env_file,
                                 aliases={k: v for k, v in aliases.items()
                                          if k in readiness.CANDIDATES})
    names = {k: aliases.get(k, v) for k, v in EXTRA_ALIASES.items()}
    dotenv = readiness._file_values(env_file, set(names.values()))
    cfg = extended_candidate_config()
    rows = [row for row in legacy["providers"] if row["provider"] != "openai"]
    values = {}
    for slot, name in names.items():
        flags, value = readiness._presence(name, cfg, dotenv)
        values[slot] = value
        rows.append({"provider": slot, "role": "existing_credit_reserve" if slot in OPENAI_SLOTS else "direct",
                     "credential": "PRESENT" if any(flags.values()) else "NOT_LOCATED",
                     "credential_locations": flags, "availability": "NOT_VERIFIED",
                     "price": "UNKNOWN", "live_enabled": False,
                     "transport": "CONFIGURED_DISABLED" if slot in OPENAI_SLOTS else "ADAPTER_PENDING"})
    one, two = (values[k] for k in OPENAI_SLOTS)
    duplicate = names[OPENAI_SLOTS[0]] == names[OPENAI_SLOTS[1]] or bool(one and one == two)
    return {"schema": "m4-05-task-failover-inventory-v1", "providers": rows,
            "openai_duplicate": duplicate, "openai_independent_quota": "NOT_VERIFIED",
            "inference": "NOT_RUN", "live_requests_allowed": False,
            "status": "BLOCKED" if duplicate else "PRESENCE_ONLY"}


@dataclass(frozen=True)
class TaskEvidence:
    provider_id: str
    model_id: str
    operation: str
    family: str
    verified_at: datetime
    valid_until: datetime
    # These are attestations, not checks performed by this module.
    credential: bool = False
    quota: bool = False
    transport: bool = False
    rights: bool = False
    json_mode: bool = False
    bounded_output: bool = False
    no_extra_charge: bool = False
    independent_entitlement: bool = False
    funding: str = "UNKNOWN"
    benchmark_id: str | None = None
    benchmark_score: float | None = None

    def current(self, now):
        return (require_aware(self.verified_at, field_name="verified_at")
                <= now < require_aware(self.valid_until, field_name="valid_until"))

    def ready(self):
        return all(value is True for value in (self.credential, self.quota, self.transport,
                   self.rights, self.json_mode, self.bounded_output, self.no_extra_charge))


@dataclass(frozen=True)
class Attempt:
    request: CapabilityRequest
    grant: AuthorizationGrant
    estimated_cost: Decimal
    benchmark_id: str | None


def plan_script(request: CapabilityRequest, registry: ProviderRegistry, evidence, grants, *,
                now: datetime, max_attempts: int, max_cost_brl, qualification: bool = False):
    """Plan at most one attempt per provider slot; no authorization is manufactured."""
    now = require_aware(now, field_name="now")
    limit = decimal_amount(max_cost_brl, field_name="max_cost_brl")
    if type(max_attempts) is not int or not 1 <= max_attempts <= 9:
        raise ValueError("invalid attempt ceiling")
    if type(qualification) is not bool:
        raise ValueError("explicit qualification mode required")
    if (request.capability != Capability.TEXT.value or request.operation != "generate_script"
            or request.currency != "BRL" or request.editorial_profile_id != "original-fiction-lab"
            or request.mode is not RouteMode.AUTOMATIC or request.privacy_class != "remote_allowed"
            or request.require_commercial_use):
        return (), {"status": "BLOCKED", "reason": "outside_m4_05_script_scope", "considered": []}
    entries, considered = [], []
    # Existing registry remains the sole capability and price authority.
    allowed = (set(readiness.CANDIDATES) - {"openai", "json2video", "omnirouters"}) | set(OPENAI_SLOTS)
    for item in registry.matching(request.capability, request.operation):
        key = (item.provider_id, item.model_id)
        ev, grant = evidence.get(key), grants.get(key)
        reason = "eligible"
        quote = item.price
        reserve = item.provider_id in OPENAI_SLOTS
        if item.provider_id not in allowed or item.model_id == readiness.UNSELECTED:
            reason = "adapter_or_model_unqualified"
        elif not isinstance(ev, TaskEvidence) or (ev.provider_id, ev.model_id, ev.operation) != (*key, request.operation):
            reason = "task_evidence_missing"
        elif ev.family not in ("slm", "llm") or not ev.current(now) or not ev.ready():
            reason = "preflight_missing_or_stale"
        elif quote is None or (reserve and (ev.funding != "EXISTING_CREDITS" or ev.independent_entitlement is not True)):
            reason = "funding_not_verified"
        elif not reserve and (ev.funding != "FREE" or quote.estimated_cost != 0):
            reason = "free_only_policy"
        elif (not isinstance(grant, AuthorizationGrant) or grant.max_calls != 1
              or grant.editorial_profile_id != request.editorial_profile_id):
            reason = "one_call_grant_required"
        else:
            score = ev.benchmark_score
            measured = (isinstance(ev.benchmark_id, str) and bool(ev.benchmark_id.strip())
                        and not isinstance(score, bool) and isinstance(score, (int, float))
                        and 0 <= score <= 1)
            if not qualification and (not measured or score < request.min_quality):
                reason = "task_benchmark_required"
            else:
                # Per-task quality only, not the global metadata score.
                scoped = replace(request, mode=RouteMode.MANUAL, requested_provider=key[0],
                                 requested_model=key[1], allow_verified_zero_cost=False,
                                 min_quality=0.0 if qualification else request.min_quality,
                                 idempotency_key=hashlib.sha256(json.dumps(
                                     [request.idempotency_key, *key]).encode()).hexdigest())
                candidate = replace(item, quality_score=score if measured else 0.0)
                decision = decide_route(scoped, ProviderRegistry([candidate]), grant=grant, now=now)
                if decision.status is not DecisionStatus.PASS:
                    reason = decision.reason
                else:
                    tier = 1 + OPENAI_SLOTS.index(key[0]) if reserve else 0
                    # Same minimum quality: prefer a smaller qualified model; reserve slots last.
                    rank = (tier, 0 if ev.family == "slm" else 1, -(score if measured else 0),
                            quote.estimated_cost, item.latency_ms if item.latency_ms is not None else 2**31, *key)
                    entries.append((rank, Attempt(scoped, grant, quote.estimated_cost,
                                                  ev.benchmark_id if measured else None)))
        considered.append({"provider": item.provider_id, "model": item.model_id, "reason": reason})
    attempts, used, total = [], set(), Decimal("0")
    for _, attempt in sorted(entries, key=lambda row: row[0]):
        slot = attempt.request.requested_provider
        if slot in used or len(attempts) >= max_attempts or total + attempt.estimated_cost > limit:
            continue
        used.add(slot)
        total += attempt.estimated_cost
        attempts.append(attempt)
    return tuple(attempts), {"status": "PLANNED_FIXTURE_ONLY" if attempts else "BLOCKED",
                             "qualification": qualification, "considered": considered,
                             "worst_case_estimated_brl": str(total),
                             "attempts_planned": len(attempts), "live_requests_allowed": False}


def run_fixture_script(request, registry, evidence, grants, *, cfg, episode, ledger, state,
                       observer, budget: Budget, responses, now, max_attempts, max_cost_brl,
                       qualification=False):
    """Real governed dispatch/ledger with FakeProvider only; accepted script stays in memory.

    A rejected completed result may advance; ambiguous dispatch failure stops.
    No real adapter, secrets, network, cache write, retry, or storyboard.
    """
    plan, report = plan_script(request, registry, evidence, grants, now=now,
                               max_attempts=max_attempts, max_cost_brl=max_cost_brl,
                               qualification=qualification)
    report = dict(report, outcomes=[], inference="NOT_RUN", fixture_only=True,
                  incremental_cash_brl=0, editorial_approval="PENDING", storyboard="NOT_RUN")
    if not plan:
        return report, None
    if budget.max_retries_per_stage != 0 or budget.max_llm_calls > max_attempts:
        return dict(report, status="BLOCKED", reason="budget_not_bounded"), None
    prompt = build_short_prompt(episode, cfg)
    for attempt in plan:
        req = attempt.request
        key = (req.requested_provider, req.requested_model)
        if key not in responses or (responses[key] is not None and type(responses[key]) is not str):
            return dict(report, status="BLOCKED", reason="fixture_missing"), None
        response = responses[key]

        def fake_builder(_config, provider_id):
            def responder(_prompt):
                if response is None:
                    raise LLMError("synthetic dispatch failure")
                return response
            provider = FakeProvider(responder, name=provider_id)
            provider.model = key[1]
            return provider

        # Use the selected registry entry and the same per-task quality used at planning.
        item = registry.get(*key)
        ev = evidence[key]
        score = ev.benchmark_score if attempt.benchmark_id is not None else 0.0
        one = ProviderRegistry([replace(item, quality_score=score)])
        client = GovernedLLMClient(cfg, one, ledger, state, observer, budget, provider_builder=fake_builder)
        row = {"provider": key[0], "model": key[1], "estimated_brl": str(attempt.estimated_cost)}
        try:
            data, meta = client.json(req, prompt, temperature=0, stage="ROTEIRO",
                                     grant=attempt.grant, use_cache=False, store_response=False, now=now)
        except (LLMError, BudgetExceeded, DispatchBlocked, AuthorizationError, ReservationConflict):
            report["outcomes"].append(dict(row, result="BLOCKED", reservation="NOT_CONFIRMED"))
            return dict(report, status="BLOCKED", reason="dispatch_or_budget_requires_reconciliation"), None
        review, candidate = review_short_script(data, cfg)
        report["outcomes"].append(dict(row, result=review["status"],
                                       reservation=meta["reservation_status"],
                                       words=review["source_words"],
                                       failed_checks=review["source_failed_checks"]))
        if review["status"] == "PASS":
            return dict(report, status="FIXTURE_PASS"), candidate
    return dict(report, status="BLOCKED", reason="no_valid_fixture_result"), None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", default="generate_script", choices=sorted(TASKS))
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--credential-env", action="append", default=[], metavar="PROVIDER=ENV_NAME")
    args = parser.parse_args(argv)
    try:
        aliases = {}
        for pair in args.credential_env:
            provider, name = pair.split("=", 1)
            if provider in aliases:
                raise ValueError("duplicate")
            aliases[provider] = name
        report = local_inventory(env_file=args.env_file, aliases=aliases)
        report["task"] = identify_task(args.task)
    except (OSError, UnicodeError, ValueError):
        report = {"status": "BLOCKED", "reason": "local_configuration_error",
                  "inference": "NOT_RUN", "live_requests_allowed": False}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if report["status"] == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
