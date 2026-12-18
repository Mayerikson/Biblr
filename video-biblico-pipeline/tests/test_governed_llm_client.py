from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from vbp.budget import Budget
from vbp.llm import LLMError, Provider
from vbp.multimodal import (
    AuthorizationGrant, AuthorizationLedger, CapabilityRequest,
    DispatchBlocked, GovernedLLMClient, PriceQuote, ProviderCapability,
    ProviderRegistry, RouteMode,
)
from vbp.obs import Observer
from vbp.state import State


NOW = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)


def registry():
    price = PriceQuote(
        estimated_cost=Decimal("0.10"), currency="USD", unit="operation",
        source="official test fixture", verified_at=NOW - timedelta(hours=1),
        valid_until=NOW + timedelta(days=1),
    )
    provider = ProviderCapability(
        provider_id="router", model_id="model-a",
        capabilities=frozenset({"text"}), operations=frozenset({"complete"}),
        price=price, quality_score=0.95, enabled=True,
        privacy_classes=frozenset({"remote_allowed"}), commercial_use=True,
        commercial_terms_source="official test terms",
        commercial_terms_verified_at=NOW - timedelta(hours=1),
        commercial_terms_valid_until=NOW + timedelta(days=1),
    )
    return ProviderRegistry([provider])


def request(key="llm-1"):
    return CapabilityRequest(
        task_id="task-1", capability="text", operation="complete",
        editorial_profile_id="biblr-biblical", mode=RouteMode.AUTOMATIC,
        idempotency_key=key,
    )


def grant():
    return AuthorizationGrant(
        grant_id="grant-llm", provider_id="router", model_id="model-a",
        capability="text", operation="complete", max_cost=Decimal("1.00"),
        currency="USD", approved_by="owner", approved_at=NOW - timedelta(hours=1),
        expires_at=NOW + timedelta(days=1), max_calls=4,
        editorial_profile_id="biblr-biblical",
    )


class StubProvider(Provider):
    def __init__(self, *, response='{"ok": true}', failure=None, model="model-a"):
        self.name = "router"
        self.model = model
        self.cost_per_1k = 0.01
        self.response = response
        self.failure = failure
        self.calls = 0

    def complete(self, prompt, temperature):
        self.calls += 1
        if self.failure:
            raise self.failure
        return self.response


def client(tmp_path, provider, *, builder=None):
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    ledger._persist_grant(grant())
    return GovernedLLMClient(
        config=None,
        registry=registry(),
        ledger=ledger,
        state=State(tmp_path / "state.sqlite3"),
        observer=Observer(tmp_path / "runs", echo=False),
        budget=Budget(),
        provider_builder=builder or (lambda cfg, provider_id: provider),
    ), ledger


def test_governed_llm_uses_one_selected_provider_and_settles_estimate(tmp_path):
    provider = StubProvider()
    governed, ledger = client(tmp_path, provider)
    data, metadata = governed.json(
        request(), "return a JSON object", temperature=0.0, stage="TEST",
        grant=grant(), now=NOW,
    )
    assert data == {"ok": True}
    assert provider.calls == 1
    assert metadata["route_provider"] == "router"
    assert metadata["route_model"] == "model-a"
    assert metadata["reservation_status"] == "SETTLED_ESTIMATED"
    assert metadata["fallback_allowed"] is False
    assert metadata["retries_allowed"] is False


def test_governed_llm_requires_scoped_grant_before_building_provider(tmp_path):
    provider = StubProvider()
    builder_calls = []
    governed, ledger = client(
        tmp_path, provider,
        builder=lambda cfg, provider_id: builder_calls.append(provider_id) or provider,
    )
    with pytest.raises(DispatchBlocked):
        governed.json(
            request(), "prompt", temperature=0.0, stage="TEST", now=NOW,
        )
    assert builder_calls == []
    assert provider.calls == 0


def test_governed_llm_cache_hit_does_not_start_or_spend_a_second_call(tmp_path):
    provider = StubProvider()
    governed, ledger = client(tmp_path, provider)
    first, first_meta = governed.json(
        request("first"), "same prompt", temperature=0.0, stage="TEST",
        grant=grant(), now=NOW,
    )
    second, second_meta = governed.json(
        request("second"), "same prompt", temperature=0.0, stage="TEST",
        grant=grant(), now=NOW,
    )
    assert first == second == {"ok": True}
    assert provider.calls == 1
    assert first_meta["reservation_status"] == "SETTLED_ESTIMATED"
    assert second_meta["cache"] is True
    assert second_meta["reservation_status"] == "RELEASED"


def test_governed_llm_does_not_retry_or_fallback_after_provider_failure(tmp_path):
    provider = StubProvider(failure=LLMError("synthetic failure"))
    governed, ledger = client(tmp_path, provider)
    with pytest.raises(LLMError, match="todos os provedores falharam"):
        governed.json(
            request(), "prompt", temperature=0.0, stage="TEST",
            grant=grant(), now=NOW,
        )
    assert provider.calls == 1


def test_governed_llm_does_not_retry_invalid_json(tmp_path):
    provider = StubProvider(response="not-json")
    governed, ledger = client(tmp_path, provider)
    with pytest.raises(LLMError, match="resposta sem JSON válido"):
        governed.json(
            request(), "prompt", temperature=0.0, stage="TEST",
            grant=grant(), now=NOW,
        )
    assert provider.calls == 1


def test_governed_llm_blocks_transport_model_mismatch_before_dispatch(tmp_path):
    provider = StubProvider(model="different-model")
    governed, ledger = client(tmp_path, provider)
    with pytest.raises(DispatchBlocked, match="configured_transport_does_not_match"):
        governed.json(
            request(), "prompt", temperature=0.0, stage="TEST",
            grant=grant(), now=NOW,
        )
    assert provider.calls == 0
