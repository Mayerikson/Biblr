"""Opt-in M4-05 R5 transport. CLI is presence-only; never dispatches.

The callable is intentionally not wired to Pipeline, CLI generation, CI or
any IDE. It requires a separate current one-call grant and private execution
context. Host-injected secrets are consumed from one selected process alias.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

from labs.mvp4.short_script import build_short_prompt, review_short_script
from labs.mvp4.task_failover import TaskEvidence
from scripts.benchmark_models import MAX_OUTPUT_TOKENS_EST, RESPONSE_BYTES_LIMIT
from vbp.budget import Budget, BudgetExceeded, estimate_tokens
from vbp.config import Config
from vbp.llm import LLMError, Provider
from vbp.multimodal.contracts import (
    AuthorizationGrant, CapabilityRequest, PriceQuote, ProviderCapability,
    RouteMode, decimal_amount, require_aware,
)
from vbp.multimodal.dispatcher import DispatchBlocked
from vbp.multimodal.ledger import AuthorizationError, ReservationConflict
from vbp.multimodal.llm import GovernedLLMClient
from vbp.multimodal.registry import ProviderRegistry

SLOT = "openai_1"
MODEL = "gpt-6-luna"
ALIASES = ("OPENAI_API_KEY_1", "OPENAI_API_KEY")
URL = "https://api.openai.com/v1/chat/completions"
PROFILE = "original-fiction-lab"
OPERATION = "generate_script"
DEADLINE = datetime(2026, 12, 31, tzinfo=ZoneInfo("America/Sao_Paulo"))
PROMPT_SHA256 = "e4fc3f966f1fd10098ac2d7a1cfc2ea9435be60e493f7269573a183fccaba231"
IDEMPOTENCY_KEY = "FD-017:M4-05:R5:openai_1:gpt-6-luna"
OUTPUT_CAP = 1024
TIMEOUT = 30


def _now():
    return datetime.now(timezone.utc)


def _credential(alias):
    # No fallback, file, registry lookup, logging or secret export.
    if alias not in ALIASES:
        raise ValueError("unsupported_credential_alias")
    value = os.environ.get(alias, "")
    if not value or not value.isascii() or any(c.isspace() or ord(c) < 33 or ord(c) > 126 for c in value):
        return None
    return value


def presence_report(alias=ALIASES[0]):
    """A process credential is not evidence of availability, quota or authority."""
    try:
        present = bool(_credential(alias))
    except ValueError:
        return {"status": "BLOCKED", "reason": "unsupported_credential_alias",
                "inference": "NOT_RUN", "live_requests_allowed": False}
    return {"schema": "m4-05-r5-transport-preflight-v1", "provider": SLOT,
            "model": MODEL, "credential": "PRESENT" if present else "NOT_LOCATED",
            "availability": "NOT_VERIFIED", "quota": "NOT_VERIFIED",
            "price": "UNKNOWN", "status": "PRESENCE_ONLY",
            "inference": "NOT_RUN", "live_requests_allowed": False}


def _fixed_briefing():
    # Existing #403 synthetic briefing; never recover/reconstruct historical R4.
    episode = {"id": "SYNTH", "titulo": "Jardim", "tema": "Uma semente",
               "referencias": "", "personagens": "Nilo"}
    cfg = Config({"roteiro": {"tipo_conteudo": "ficcao", "secoes_min": 1, "secoes_max": 1},
                  "video": {"duracao_alvo_min": 0.5, "palavras_por_minuto": 140,
                            "palavras_por_cena": 55},
                  "imagens": {"estilo": "ilustracao original"},
                  "personagens": {"nilo": {"nomes": ["Nilo"],
                                             "descricao": "jardineiro de chapéu azul", "seed": 42}}})
    prompt = build_short_prompt(episode, cfg)
    if hashlib.sha256(prompt.encode("utf-8")).hexdigest() != PROMPT_SHA256:
        raise ValueError("briefing_drift")
    return cfg, prompt


@dataclass(frozen=True)
class R5Authority:
    """Founder/QA attestations, not automatic proof of pricing or funds.

    The registry quote and budget use incremental cash only (zero if verified
    existing credits cover this exact request). A positive economic credit
    estimate and distinct ceiling remain required; invoice stays UNKNOWN.
    The signed-off grant must already exist in the private ledger.
    """
    grant: AuthorizationGrant
    evidence: TaskEvidence
    cash_quote: PriceQuote
    founder_minutes_remaining: int
    catalog_model: str
    specific_approval_ref: str
    economic_estimate_brl: Decimal
    economic_ceiling_brl: Decimal
    economic_price_source: str
    private_context_confirmed: bool = False
    free_route_unavailable: bool = False
    original_stop_rule_clear: bool = False


def _validate_authority(a, now):
    if not isinstance(a, R5Authority):
        raise ValueError("specific_authority_required")
    g, e, q = a.grant, a.evidence, a.cash_quote
    if (not isinstance(g, AuthorizationGrant) or not isinstance(e, TaskEvidence)
            or not isinstance(q, PriceQuote)):
        raise ValueError("invalid_authority")
    if not (now < DEADLINE and type(a.founder_minutes_remaining) is int
            and 1 <= a.founder_minutes_remaining <= 300
            and all(x is True for x in (a.private_context_confirmed, a.free_route_unavailable,
                                        a.original_stop_rule_clear))):
        raise ValueError("stop_or_private_context_not_verified")
    if (not isinstance(a.specific_approval_ref, str) or not a.specific_approval_ref.strip()
            or a.catalog_model != MODEL
            or (g.provider_id, g.model_id, g.capability, g.operation, g.editorial_profile_id)
            != (SLOT, MODEL, "text", OPERATION, PROFILE)
            or g.max_calls != 1 or g.currency != "BRL" or g.max_cost != Decimal("0")
            or g.revoked_at is not None or not g.approved_at <= now < g.expires_at <= DEADLINE):
        raise ValueError("grant_or_catalog_not_qualified")
    if ((e.provider_id, e.model_id, e.operation) != (SLOT, MODEL, OPERATION)
            or e.family not in ("slm", "llm") or not e.current(now) or not e.ready()
            or e.funding != "EXISTING_CREDITS" or e.independent_entitlement is not True):
        raise ValueError("task_eligibility_not_verified")
    if q.currency != "BRL" or q.estimated_cost != Decimal("0") or not q.is_current(now):
        raise ValueError("incremental_cash_not_verified_zero")
    estimate = decimal_amount(a.economic_estimate_brl, field_name="economic_estimate")
    ceiling = decimal_amount(a.economic_ceiling_brl, field_name="economic_ceiling")
    if (not Decimal("0") < estimate <= ceiling
            or not isinstance(a.economic_price_source, str) or not a.economic_price_source.strip()):
        raise ValueError("economic_credit_ceiling_not_verified")
    return str(estimate), str(ceiling)


def _strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate_json_field")
            result[key] = value
        return result

    def invalid_constant(_):
        raise ValueError("invalid_json_constant")

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid_constant)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class _BoundedProvider(Provider):
    """One-shot delegate; only constructed inside run_r5 after preflight."""
    name = SLOT
    model = MODEL
    # Existing Budget and registry reserve incremental cash, not credit economics.
    cost_per_1k = 0.0

    def __init__(self, credential, *, deadline):
        self._credential = credential
        self._deadline = deadline
        self._used = False
        self.usage = None

    def complete(self, prompt, temperature):
        if self._used or _now() >= self._deadline:
            raise LLMError("r5_attempt_exhausted_or_expired")
        self._used = True
        if (hashlib.sha256(prompt.encode("utf-8")).hexdigest() != PROMPT_SHA256
                or not 1 <= OUTPUT_CAP <= MAX_OUTPUT_TOKENS_EST):
            raise LLMError("r5_prompt_or_ceiling_mismatch")
        body = {"model": MODEL, "messages": [{"role": "user", "content": prompt}],
                "response_format": {"type": "json_object"},
                "max_completion_tokens": OUTPUT_CAP, "reasoning_effort": "none",
                "service_tier": "default", "n": 1, "stream": False, "store": False}
        try:
            req = urllib.request.Request(URL, method="POST",
                                         data=json.dumps(body).encode("utf-8"),
                                         headers={"Authorization": "Bearer " + self._credential,
                                                  "Content-Type": "application/json"})
            # No env proxy, redirect, SDK retry, endpoint override or fallback.
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
            with opener.open(req, timeout=TIMEOUT) as response:
                if response.status != 200 or response.geturl() != URL:
                    raise ValueError("unexpected_http_response")
                raw = response.read(RESPONSE_BYTES_LIMIT + 1)
            if len(raw) > RESPONSE_BYTES_LIMIT:
                raise ValueError("response_too_large")
            result = _strict_json(raw.decode("utf-8"))
            if result["model"] != MODEL or len(result["choices"]) != 1:
                raise ValueError("response_identity")
            choice = result["choices"][0]
            if choice["finish_reason"] != "stop":
                raise ValueError("incomplete_response")
            usage = result["usage"]
            inp, out, total = (usage[key] for key in
                               ("prompt_tokens", "completion_tokens", "total_tokens"))
            if (any(type(x) is not int or x < 0 for x in (inp, out, total))
                    or inp + out != total or out > OUTPUT_CAP
                    or inp > estimate_tokens(prompt) or total > estimate_tokens(prompt) + OUTPUT_CAP):
                raise ValueError("unknown_or_excess_usage")
            content = choice["message"]["content"]
            if not isinstance(content, str) or not isinstance(_strict_json(content), dict):
                raise ValueError("invalid_content")
            self.usage = {"input_tokens": inp, "output_tokens": out, "total_tokens": total}
            return content
        except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError,
                urllib.error.URLError, RecursionError):
            # Never emit provider error bodies, prompt, secret or response content.
            raise LLMError("r5_transport_failed_or_uncertain") from None
        finally:
            self._credential = ""


def _private_paths(ledger, state, observer):
    # Refuse CI and repository-contained paths. This is a guard, not proof
    # of private storage, permissions, or identity; those are attestations.
    if os.environ.get("GITHUB_ACTIONS", "").lower() == "true":
        raise ValueError("ci_dispatch_forbidden")
    here = Path(__file__).resolve()
    roots = [parent for parent in here.parents if (parent / ".git").exists()]
    repo = roots[0] if roots else here.parents[2]
    paths = [Path(ledger.path).resolve(strict=True),
             Path(state.db_path).resolve(strict=True),
             Path(observer.dir).resolve(strict=True)]
    if any(path.is_relative_to(repo) for path in paths):
        raise ValueError("private_context_inside_repository")
    return paths[0]


def _claim_one_shot(ledger_path):
    # The existing ledger's STARTED transition is idempotent. Without an
    # exclusive marker two callers racing on RESERVED might both start.
    # Keep this marker even after failures: no retries or alternate grants.
    # It covers one private run directory, NOT all hosts or copied ledgers.
    marker = ledger_path.with_name("FD-017-M4-05-R5.once")
    fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)


def run_r5(authority, *, ledger, state, observer, credential_env=ALIASES[0]):
    """Run at most one pre-authorized real qualification; return text in memory.

    NOT an entrypoint for CI or normal routing. The caller owns the previously
    registered grant/ledger, private state and observer, independent attestation
    and private output handling. No grant creation, publication, cache or retry.
    The only command-line mode below remains offline presence-only.
    """
    report = {"schema": "m4-05-r5-qualification-v1", "provider": SLOT, "model": MODEL,
              "status": "BLOCKED", "inference": "NOT_RUN", "actual_billing_brl": "UNKNOWN",
              "editorial_approval": "PENDING", "promotion": "NOT_APPROVED"}
    now = _now()
    try:
        estimate, ceiling = _validate_authority(authority, now)
        cfg, prompt = _fixed_briefing()
        credential = _credential(credential_env)
        if not credential:
            return dict(report, reason="credential_not_located"), None
        if ledger.get_grant(authority.grant.grant_id) != authority.grant:
            return dict(report, reason="private_grant_not_registered"), None
        ledger_path = _private_paths(ledger, state, observer)
        _claim_one_shot(ledger_path)
    except FileExistsError:
        return dict(report, reason="one_shot_already_claimed_or_reconciliation_required"), None
    except (ValueError, TypeError, AttributeError, OSError, sqlite3.Error):
        return dict(report, reason="preflight_blocked"), None

    # LLMClient reserves estimated input + 2000 output; preserve this conservative
    # allowance without widening the actual 1024-token transmitted ceiling.
    budget = Budget(max_llm_calls=1, max_tokens_est=estimate_tokens(prompt) + 2000,
                    max_cost_brl=0, max_retries_per_stage=0, max_scenes=1, max_seconds=60)
    item = ProviderCapability(SLOT, MODEL, {"text"}, {OPERATION}, authority.cash_quote,
                              quality_score=0.0, commercial_use=False)
    registry = ProviderRegistry([item])
    request = CapabilityRequest("r5-qualification", "text", OPERATION, PROFILE,
                                RouteMode.MANUAL, IDEMPOTENCY_KEY, SLOT, MODEL,
                                min_quality=0.0, currency="BRL",
                                require_commercial_use=False, allow_verified_zero_cost=False)
    delegate = _BoundedProvider(credential, deadline=min(
        authority.grant.expires_at, authority.evidence.valid_until,
        authority.cash_quote.valid_until, DEADLINE,
        now + timedelta(minutes=authority.founder_minutes_remaining)))
    del credential
    client = GovernedLLMClient(cfg, registry, ledger, state, observer, budget,
                               provider_builder=lambda _config, _slot: delegate)
    report.update(output_cap=OUTPUT_CAP, estimated_reserved_tokens=budget.max_tokens_est,
                  economic_estimate_brl=estimate, economic_ceiling_brl=ceiling,
                  estimated_incremental_cash_brl=0)
    try:
        data, meta = client.json(request, prompt, temperature=0, stage="ROTEIRO",
                                 grant=authority.grant, use_cache=False,
                                 store_response=False, now=now)
    except (LLMError, BudgetExceeded, DispatchBlocked, AuthorizationError, ReservationConflict,
            OSError, ValueError, sqlite3.Error):
        return dict(report, inference="UNKNOWN" if delegate._used else "NOT_RUN",
                    reason="dispatch_blocked_or_requires_reconciliation"), None
    try:
        validation, _ = review_short_script(data, cfg, repair_exact=False)
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return dict(report, status="TECHNICAL_FAIL", inference="COMPLETED",
                    reservation_status=meta["reservation_status"], usage=delegate.usage,
                    reason="validation_failed"), data
    report.update(status="TECHNICAL_PASS" if validation["status"] == "PASS" else "TECHNICAL_FAIL",
                  inference="COMPLETED", reservation_status=meta["reservation_status"],
                  words=validation["source_words"], failed_checks=validation["source_failed_checks"],
                  exact_hook_prefix=validation["exact_hook_prefix"],
                  exact_sentence_repeats=validation["exact_sentence_repeats_before"],
                  usage=delegate.usage)
    # Preserve the unmodified result privately for the caller even if gate fails.
    return report, data


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline R5 process-credential preflight; never sends a request.")
    parser.add_argument("--credential-env", choices=ALIASES, default=ALIASES[0])
    args = parser.parse_args(argv)
    report = presence_report(args.credential_env)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("credential") == "PRESENT" else 2


if __name__ == "__main__":
    raise SystemExit(main())
