"""Governed LLM execution over the shared multimodal authorization boundary."""
from __future__ import annotations

from datetime import datetime
from typing import Callable

from vbp.llm import LLMClient, Provider, build_provider
from .contracts import (
    AuthorizationGrant, CapabilityRequest, DecisionStatus, RouteDecision,
)
from .dispatcher import DispatchBlocked, DispatchOutcome, dispatch_authorized
from .ledger import AuthorizationLedger
from .registry import ProviderRegistry
from .router import decide_route


class _StartAwareProvider(Provider):
    """Wraps one selected provider and records the exact dispatch boundary."""

    def __init__(self, delegate: Provider, mark_started: Callable[[], None]):
        self.delegate = delegate
        self.mark_started = mark_started
        self.name = delegate.name
        self.model = delegate.model
        self.cost_per_1k = delegate.cost_per_1k

    def complete(self, prompt: str, temperature: float) -> str:
        self.mark_started()
        return self.delegate.complete(prompt, temperature)


class GovernedLLMClient:
    """One-provider LLM execution gated by registry, owner grant and SQLite ledger.

    This class is opt-in. The existing Pipeline and legacy LLMClient are not
    replaced automatically.
    """

    def __init__(
        self,
        config,
        registry: ProviderRegistry,
        ledger: AuthorizationLedger,
        state,
        observer,
        budget,
        *,
        provider_builder: Callable = build_provider,
    ):
        self.config = config
        self.registry = registry
        self.ledger = ledger
        self.state = state
        self.observer = observer
        self.budget = budget
        self.provider_builder = provider_builder

    def json(
        self,
        request: CapabilityRequest,
        prompt: str,
        *,
        temperature: float,
        stage: str,
        episode: str | None = None,
        grant: AuthorizationGrant | None = None,
        grant_id: str | None = None,
        use_cache: bool = True,
        store_response: bool = True,
        now: datetime | None = None,
    ) -> tuple[object, dict]:
        decision = decide_route(request, self.registry, grant=grant, now=now)
        if decision.status is not DecisionStatus.PASS:
            raise DispatchBlocked(decision)

        provider = self.provider_builder(self.config, decision.provider_id)
        if provider.name != decision.provider_id or provider.model != decision.model_id:
            raise DispatchBlocked(RouteDecision(
                DecisionStatus.BLOCKED, None, None, None, None,
                "configured_transport_does_not_match_selected_registry_model",
            ))

        def executor(mark_started):
            wrapped = _StartAwareProvider(provider, mark_started)
            client = LLMClient(
                [wrapped], self.state, self.observer, self.budget,
                allow_fallback=False, allow_retries=False,
            )
            return DispatchOutcome(client.json(
                prompt,
                temperature=temperature,
                stage=stage,
                episode=episode,
                use_cache=use_cache,
                store_response=store_response,
            ))

        receipt = dispatch_authorized(
            request,
            self.registry,
            self.ledger,
            executor=executor,
            grant=grant,
            grant_id=grant_id,
            now=now,
        )
        data, metadata = receipt.value
        metadata = dict(metadata)
        metadata.update({
            "route_provider": decision.provider_id,
            "route_model": decision.model_id,
            "reservation_id": receipt.reservation_id,
            "reservation_status": receipt.reservation_status,
            "fallback_allowed": False,
            "retries_allowed": False,
        })
        return data, metadata


__all__ = ["GovernedLLMClient"]
