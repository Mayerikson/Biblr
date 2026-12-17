"""Authorization-aware dispatch boundary shared by all Biblr modalities.

The caller signals the exact point immediately before the external side effect.
Exceptions after that point are retained as UNKNOWN, never auto-retried.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any, Callable

from .contracts import (
    AuthorizationGrant, CapabilityRequest, DecisionStatus, RouteDecision,
)
from .ledger import AuthorizationLedger
from .registry import ProviderRegistry
from .router import decide_route


class DispatchBlocked(PermissionError):
    def __init__(self, decision: RouteDecision):
        self.decision = decision
        super().__init__(decision.reason)


@dataclass(frozen=True)
class DispatchOutcome:
    value: Any
    actual_cost: Decimal | None = None


@dataclass(frozen=True)
class DispatchReceipt:
    decision: RouteDecision
    reservation_id: str
    reservation_status: str
    value: Any


def _blocked(reason: str) -> DispatchBlocked:
    decision = RouteDecision(DecisionStatus.BLOCKED, None, None, None, None, reason)
    return DispatchBlocked(decision)


def dispatch_authorized(
    request: CapabilityRequest,
    registry: ProviderRegistry,
    ledger: AuthorizationLedger,
    *,
    executor: Callable[[Callable[[], None]], Any],
    grant: AuthorizationGrant | None = None,
    grant_id: str | None = None,
    now: datetime | None = None,
) -> DispatchReceipt:
    """Authorize, reserve, then invoke one side effect through a start callback.

    The executor must call mark_started() immediately before its first
    external/billable effect. If it never calls the callback, the operation is
    treated as a cache hit, local-only result, or preflight block and the
    reservation is released. A failure after start is retained as UNKNOWN.
    """
    if not callable(executor):
        raise TypeError("executor must be callable")
    if grant is not None:
        if grant_id is not None and grant_id != grant.grant_id:
            raise _blocked("grant_id_mismatch")
        grant_id = grant.grant_id
    elif grant_id is not None:
        raise _blocked("grant_object_required")

    decision = decide_route(request, registry, grant=grant, now=now)
    if decision.status is not DecisionStatus.PASS:
        raise DispatchBlocked(decision)

    provider = registry.get(decision.provider_id, decision.model_id)
    if provider is None or provider.price is None:
        raise _blocked("selected_provider_or_price_missing")

    reservation = ledger.reserve(
        grant_id=grant_id,
        request=request,
        provider_id=decision.provider_id,
        model_id=decision.model_id,
        quote=provider.price,
        now=now,
    )
    if reservation["status"] != "RESERVED":
        raise _blocked("idempotency_key_already_used")
    reservation_id = reservation["reservation_id"]
    started = False
    start_error: Exception | None = None

    def mark_started() -> None:
        nonlocal started, start_error
        if started:
            return
        try:
            ledger.mark_started(reservation_id, now=now)
        except Exception as exc:
            start_error = exc
            raise
        started = True

    try:
        result = executor(mark_started)
    except Exception:
        if started:
            ledger.mark_unknown(reservation_id, now=now)
        else:
            ledger.release(reservation_id, now=now)
        raise

    # An executor must not be able to swallow a failed authorization boundary.
    if start_error is not None:
        ledger.release(reservation_id, now=now)
        raise start_error

    if not started:
        final = ledger.release(reservation_id, now=now)
        value = result.value if isinstance(result, DispatchOutcome) else result
        return DispatchReceipt(decision, reservation_id, final["status"], value)

    try:
        if isinstance(result, DispatchOutcome) and result.actual_cost is not None:
            final = ledger.settle(reservation_id, result.actual_cost, now=now)
            value = result.value
        else:
            final = ledger.settle_estimated(reservation_id, now=now)
            value = result.value if isinstance(result, DispatchOutcome) else result
    except Exception:
        # The provider may already have completed. Preserve a reconcilable state;
        # never release or retry an operation whose external effect may exist.
        try:
            ledger.mark_unknown(reservation_id, now=now)
        except Exception:
            # Keep the original settlement failure as the actionable exception.
            pass
        raise

    return DispatchReceipt(decision, reservation_id, final["status"], value)


__all__ = ["DispatchBlocked", "DispatchOutcome", "DispatchReceipt", "dispatch_authorized"]
