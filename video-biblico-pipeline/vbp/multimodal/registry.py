"""In-memory, deterministic registry for multimodal provider capabilities."""
from __future__ import annotations

from .contracts import ContractError, ProviderCapability


class ProviderRegistry:
    """Registry contains public capability metadata only; never store API secrets here."""

    def __init__(self, providers=()):
        self._providers: dict[tuple[str, str], ProviderCapability] = {}
        for provider in providers:
            self.register(provider)

    def register(self, provider: ProviderCapability) -> None:
        if not isinstance(provider, ProviderCapability):
            raise ContractError("registry accepts ProviderCapability instances only")
        key = (provider.provider_id, provider.model_id)
        if key in self._providers:
            raise ContractError(f"duplicate provider/model registration: {key[0]}/{key[1]}")
        self._providers[key] = provider

    def get(self, provider_id: str, model_id: str) -> ProviderCapability | None:
        return self._providers.get((provider_id, model_id))

    def all(self) -> tuple[ProviderCapability, ...]:
        return tuple(self._providers[key] for key in sorted(self._providers))

    def matching(self, capability: str, operation: str) -> tuple[ProviderCapability, ...]:
        return tuple(
            item for item in self.all()
            if capability in item.capabilities and operation in item.operations
        )


__all__ = ["ProviderRegistry"]
