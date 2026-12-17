from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from vbp.multimodal import CapabilityRequest, DecisionStatus, RouteMode, decide_route
from vbp.multimodal.catalog import registry_from_config
from vbp.multimodal.contracts import ContractError


NOW = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)


def provider_config(*, price=True, enabled=True, commercial=True):
    data = {
        "provider_id": "openrouter",
        "model_id": "vendor/model-tested",
        "enabled": enabled,
        "capabilities": ["text"],
        "operations": ["complete"],
        "quality_score": 0.91,
        "latency_ms": 500,
        "privacy_classes": ["remote_allowed"],
        "commercial_use": commercial,
    }
    if commercial:
        data.update({
            "commercial_terms_source": "https://provider.example/terms",
            "commercial_terms_verified_at": (NOW - timedelta(days=1)).isoformat(),
            "commercial_terms_valid_until": (NOW + timedelta(days=30)).isoformat(),
        })
    if price:
        data["price"] = {
            "estimated_cost": "0.0125",
            "currency": "USD",
            "unit": "1k_tokens",
            "source": "https://provider.example/pricing",
            "verified_at": (NOW - timedelta(hours=1)).isoformat(),
            "valid_until": (NOW + timedelta(days=1)).isoformat(),
        }
    return data


def request():
    return CapabilityRequest(
        task_id="task-1", capability="text", operation="complete",
        editorial_profile_id="biblr-biblical", mode=RouteMode.AUTOMATIC,
        idempotency_key="task-1",
    )


def test_catalog_loads_provider_and_verified_price_from_plain_mapping():
    registry = registry_from_config({"multimodal": {"providers": {"openrouter": provider_config()}}})
    item = registry.get("openrouter", "vendor/model-tested")
    assert item is not None
    assert item.enabled is True
    assert item.price.estimated_cost == Decimal("0.0125")
    assert item.price.currency == "USD"
    assert item.commercial_terms_current(NOW)


def test_missing_price_is_unknown_not_zero_and_route_is_blocked():
    registry = registry_from_config({
        "multimodal": {"providers": {"openrouter": provider_config(price=False)}}
    })
    item = registry.get("openrouter", "vendor/model-tested")
    assert item.price is None
    decision = decide_route(request(), registry, now=NOW)
    assert decision.status is DecisionStatus.BLOCKED
    assert decision.considered[0].reason == "price_unknown"


def test_partial_price_quote_is_rejected():
    data = provider_config()
    data["price"] = {"estimated_cost": "0.00", "currency": "USD"}
    with pytest.raises(ContractError, match="incomplete price quote"):
        registry_from_config({"multimodal": {"providers": {"openrouter": data}}})


def test_stale_commercial_terms_are_not_eligible():
    data = provider_config()
    data["commercial_terms_valid_until"] = (NOW - timedelta(minutes=1)).isoformat()
    registry = registry_from_config({"multimodal": {"providers": {"openrouter": data}}})
    decision = decide_route(request(), registry, now=NOW)
    assert decision.status is DecisionStatus.BLOCKED
    assert decision.considered[0].reason == "commercial_use_not_verified_or_stale"


def test_provider_disabled_by_default_when_not_explicitly_enabled():
    data = provider_config(enabled=False)
    registry = registry_from_config({"multimodal": {"providers": {"openrouter": data}}})
    assert registry.get("openrouter", "vendor/model-tested").enabled is False
    assert decide_route(request(), registry, now=NOW).status is DecisionStatus.BLOCKED


def test_catalog_ignores_secret_values_and_does_not_store_them():
    data = provider_config()
    data["api_key"] = "must-never-enter-registry"
    registry = registry_from_config({"multimodal": {"providers": {"openrouter": data}}})
    item = registry.get("openrouter", "vendor/model-tested")
    assert not hasattr(item, "api_key")
    assert "must-never-enter-registry" not in repr(item)


def test_catalog_supports_config_get_path_interface():
    class ConfigLike:
        def get_path(self, dotted, default=None):
            return {
                "multimodal.providers": {"openrouter": provider_config()}
            }.get(dotted, default)

    registry = registry_from_config(ConfigLike())
    assert registry.get("openrouter", "vendor/model-tested") is not None


def test_duplicate_provider_model_ids_are_rejected():
    data = provider_config()
    config = {"multimodal": {"providers": {
        "one": data,
        "two": {**data, "provider_id": "openrouter"},
    }}}
    with pytest.raises(ContractError, match="duplicate provider/model"):
        registry_from_config(config)



def test_string_capability_list_is_rejected_instead_of_split_into_characters():
    data = provider_config()
    data["capabilities"] = "text"
    with pytest.raises(ContractError, match="capabilities must be a collection"):
        registry_from_config({"multimodal": {"providers": {"openrouter": data}}})


def test_invalid_price_amount_is_a_contract_error():
    data = provider_config()
    data["price"]["estimated_cost"] = "not-a-number"
    with pytest.raises(ContractError, match="estimated_cost"):
        registry_from_config({"multimodal": {"providers": {"openrouter": data}}})
