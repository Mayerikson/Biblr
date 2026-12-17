"""Build a metadata-only multimodal provider registry from Biblr config.

No credentials or provider clients are loaded here. Missing prices remain unknown
and therefore cannot be used for a live route.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal

from .contracts import ContractError, PriceQuote, ProviderCapability
from .registry import ProviderRegistry


def _get_path(config, dotted: str, default=None):
    getter = getattr(config, "get_path", None)
    if callable(getter):
        return getter(dotted, default)
    node = config
    for part in dotted.split("."):
        if not isinstance(node, Mapping) or part not in node:
            return default
        node = node[part]
    return node


def _datetime(value, field_name: str) -> datetime:
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not value.strip():
        raise ContractError(f"{field_name} must be an ISO-8601 timestamp with timezone")
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ContractError(f"{field_name} must be an ISO-8601 timestamp with timezone") from exc


def _price_quote(raw, provider_key: str) -> PriceQuote | None:
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise ContractError(f"multimodal provider {provider_key}: price must be a table")
    required = ("estimated_cost", "currency", "unit", "source", "verified_at", "valid_until")
    missing = [key for key in required if key not in raw]
    if missing:
        raise ContractError(
            f"multimodal provider {provider_key}: incomplete price quote; missing {', '.join(missing)}"
        )
    return PriceQuote(
        estimated_cost=Decimal(str(raw["estimated_cost"])),
        currency=raw["currency"],
        unit=raw["unit"],
        source=raw["source"],
        verified_at=_datetime(raw["verified_at"], "price.verified_at"),
        valid_until=_datetime(raw["valid_until"], "price.valid_until"),
    )


def registry_from_config(config) -> ProviderRegistry:
    """Load provider capability metadata from the multimodal.providers table.

    The loader intentionally ignores authentication values. Provider entries
    must use api_key_env names in their transport-specific configuration; the
    registry never receives secret values.
    """
    raw_providers = _get_path(config, "multimodal.providers", {}) or {}
    if not isinstance(raw_providers, Mapping):
        raise ContractError("multimodal.providers must be a TOML table")

    registry = ProviderRegistry()
    for key in sorted(raw_providers):
        raw = raw_providers[key]
        if not isinstance(raw, Mapping):
            raise ContractError(f"multimodal provider {key}: entry must be a TOML table")
        model_id = raw.get("model_id")
        if not isinstance(model_id, str) or not model_id.strip():
            raise ContractError(f"multimodal provider {key}: model_id is required")
        capabilities = raw.get("capabilities", ())
        operations = raw.get("operations", ())
        privacy_classes = raw.get("privacy_classes", ("remote_allowed",))
        quote = _price_quote(raw.get("price"), str(key))
        provider = ProviderCapability(
            provider_id=raw.get("provider_id", str(key)),
            model_id=model_id,
            capabilities=frozenset(capabilities),
            operations=frozenset(operations),
            price=quote,
            quality_score=raw.get("quality_score", 0.0),
            latency_ms=raw.get("latency_ms"),
            enabled=raw.get("enabled", False),
            privacy_classes=frozenset(privacy_classes),
            commercial_use=raw.get("commercial_use", False),
            commercial_terms_source=raw.get("commercial_terms_source"),
            commercial_terms_verified_at=(
                _datetime(raw["commercial_terms_verified_at"], "commercial_terms_verified_at")
                if raw.get("commercial_terms_verified_at") is not None else None
            ),
            commercial_terms_valid_until=(
                _datetime(raw["commercial_terms_valid_until"], "commercial_terms_valid_until")
                if raw.get("commercial_terms_valid_until") is not None else None
            ),
            adapter_version=raw.get("adapter_version", "1"),
        )
        registry.register(provider)
    return registry


__all__ = ["registry_from_config"]
