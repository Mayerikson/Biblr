"""Versioned, provider-neutral contracts for Biblr Multimodal Intelligence."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from enum import Enum
import re


CONTRACT_VERSION = "1.0"


class ContractError(ValueError):
    """An invalid multimodal request, provider declaration, or authorization."""


class Capability(str, Enum):
    TEXT = "text"
    IMAGE_GENERATION = "image_generation"
    IMAGE_UNDERSTANDING = "image_understanding"
    VOICE = "voice"
    AUDIO = "audio"
    VIDEO_INTELLIGENCE = "video_intelligence"
    VIDEO_PRODUCTION = "video_production"


class RouteMode(str, Enum):
    MANUAL = "manual"
    AUTOMATIC = "automatic"


class DecisionStatus(str, Enum):
    PASS = "PASS"
    BLOCKED = "BLOCKED"
    NEEDS_APPROVAL = "NEEDS_APPROVAL"


class ReservationStatus(str, Enum):
    RESERVED = "RESERVED"
    STARTED = "STARTED"
    UNKNOWN = "UNKNOWN"
    SETTLED = "SETTLED"
    SETTLED_ESTIMATED = "SETTLED_ESTIMATED"
    RELEASED = "RELEASED"
    OVERRUN = "OVERRUN"


def decimal_amount(value: Decimal | int | float | str, *, field_name: str) -> Decimal:
    if isinstance(value, bool):
        raise ContractError(f"{field_name} must be a finite non-negative decimal")
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ContractError(f"{field_name} must be a finite non-negative decimal") from exc
    if not amount.is_finite() or amount < 0:
        raise ContractError(f"{field_name} must be a finite non-negative decimal")
    return amount


def require_aware(value: datetime, *, field_name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ContractError(f"{field_name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def _currency(value: str, *, field_name: str) -> str:
    if not isinstance(value, str):
        raise ContractError(f"{field_name} must be a three-letter ISO currency code")
    normalized = value.upper().strip()
    if not re.fullmatch(r"[A-Z]{3}", normalized):
        raise ContractError(f"{field_name} must be a three-letter ISO currency code")
    return normalized


@dataclass(frozen=True)
class PriceQuote:
    """A complete estimate for one planned operation, not a unit tariff."""

    estimated_cost: Decimal
    currency: str
    unit: str
    source: str
    verified_at: datetime
    valid_until: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "estimated_cost", decimal_amount(
            self.estimated_cost, field_name="estimated_cost"))
        object.__setattr__(self, "currency", _currency(self.currency, field_name="currency"))
        if not isinstance(self.unit, str) or not self.unit.strip():
            raise ContractError("price unit is required")
        if not isinstance(self.source, str) or not self.source.strip():
            raise ContractError("price source is required; unknown price is not zero")
        verified = require_aware(self.verified_at, field_name="verified_at")
        valid_until = require_aware(self.valid_until, field_name="valid_until")
        if valid_until <= verified:
            raise ContractError("valid_until must be later than verified_at")
        object.__setattr__(self, "verified_at", verified)
        object.__setattr__(self, "valid_until", valid_until)

    def is_current(self, now: datetime) -> bool:
        instant = require_aware(now, field_name="now")
        return self.verified_at <= instant < self.valid_until


@dataclass(frozen=True)
class ProviderCapability:
    provider_id: str
    model_id: str
    capabilities: frozenset[str]
    operations: frozenset[str]
    price: PriceQuote | None
    quality_score: float = 0.0
    latency_ms: int | None = None
    enabled: bool = True
    privacy_classes: frozenset[str] = field(default_factory=lambda: frozenset({"remote_allowed"}))
    commercial_use: bool = False
    commercial_terms_source: str | None = None
    commercial_terms_verified_at: datetime | None = None
    commercial_terms_valid_until: datetime | None = None
    adapter_version: str = "1"

    def __post_init__(self) -> None:
        for name in ("provider_id", "model_id", "adapter_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ContractError(f"{name} is required")
        for name in ("capabilities", "operations", "privacy_classes"):
            values = getattr(self, name)
            if isinstance(values, str):
                raise ContractError(f"{name} must be a collection of strings")
            try:
                normalized = frozenset(values)
            except TypeError as exc:
                raise ContractError(f"{name} must be a collection of strings") from exc
            if not normalized or not all(isinstance(v, str) and v.strip() for v in normalized):
                raise ContractError(f"{name} must contain at least one non-empty string")
            object.__setattr__(self, name, normalized)
        if isinstance(self.quality_score, bool) or not isinstance(self.quality_score, (int, float)):
            raise ContractError("quality_score must be between 0 and 1")
        if not 0 <= float(self.quality_score) <= 1:
            raise ContractError("quality_score must be between 0 and 1")
        if self.latency_ms is not None and (
            isinstance(self.latency_ms, bool) or not isinstance(self.latency_ms, int) or self.latency_ms < 0
        ):
            raise ContractError("latency_ms must be a non-negative integer")
        if not isinstance(self.enabled, bool) or not isinstance(self.commercial_use, bool):
            raise ContractError("enabled and commercial_use must be booleans")
        if self.commercial_use:
            if not isinstance(self.commercial_terms_source, str) or not self.commercial_terms_source.strip():
                raise ContractError("commercial-use declaration requires a terms source")
            verified = require_aware(self.commercial_terms_verified_at, field_name="commercial_terms_verified_at")
            valid_until = require_aware(self.commercial_terms_valid_until, field_name="commercial_terms_valid_until")
            if valid_until <= verified:
                raise ContractError("commercial terms validity must follow verification")
            object.__setattr__(self, "commercial_terms_verified_at", verified)
            object.__setattr__(self, "commercial_terms_valid_until", valid_until)

    def commercial_terms_current(self, now: datetime) -> bool:
        if not self.commercial_use or not self.commercial_terms_source:
            return False
        instant = require_aware(now, field_name="now")
        return (
            self.commercial_terms_verified_at is not None
            and self.commercial_terms_valid_until is not None
            and self.commercial_terms_verified_at <= instant < self.commercial_terms_valid_until
        )


@dataclass(frozen=True)
class CapabilityRequest:
    task_id: str
    capability: str
    operation: str
    editorial_profile_id: str
    mode: RouteMode
    idempotency_key: str
    requested_provider: str | None = None
    requested_model: str | None = None
    min_quality: float = 0.0
    currency: str = "USD"
    privacy_class: str = "remote_allowed"
    require_commercial_use: bool = True
    allow_verified_zero_cost: bool = False

    def __post_init__(self) -> None:
        for name in ("task_id", "capability", "operation", "editorial_profile_id", "idempotency_key"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ContractError(f"{name} is required")
        if not isinstance(self.mode, RouteMode):
            try:
                object.__setattr__(self, "mode", RouteMode(self.mode))
            except (ValueError, TypeError) as exc:
                raise ContractError("mode must be manual or automatic") from exc
        if self.mode is RouteMode.MANUAL and (
            not isinstance(self.requested_provider, str) or not self.requested_provider.strip()
            or not isinstance(self.requested_model, str) or not self.requested_model.strip()
        ):
            raise ContractError("manual routing requires requested_provider and requested_model")
        if isinstance(self.min_quality, bool) or not isinstance(self.min_quality, (int, float)):
            raise ContractError("min_quality must be between 0 and 1")
        if not 0 <= float(self.min_quality) <= 1:
            raise ContractError("min_quality must be between 0 and 1")
        if not isinstance(self.privacy_class, str) or not self.privacy_class.strip():
            raise ContractError("privacy_class is required")
        if not isinstance(self.require_commercial_use, bool):
            raise ContractError("require_commercial_use must be a boolean")
        if not isinstance(self.allow_verified_zero_cost, bool):
            raise ContractError("allow_verified_zero_cost must be a boolean")
        object.__setattr__(self, "currency", _currency(self.currency, field_name="currency"))


@dataclass(frozen=True)
class AuthorizationGrant:
    grant_id: str
    provider_id: str
    model_id: str
    capability: str
    operation: str
    max_cost: Decimal
    currency: str
    approved_by: str
    approved_at: datetime
    expires_at: datetime
    max_calls: int = 1
    editorial_profile_id: str | None = None
    revoked_at: datetime | None = None

    def __post_init__(self) -> None:
        for name in ("grant_id", "provider_id", "model_id", "capability", "operation", "approved_by"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ContractError(f"{name} is required")
        object.__setattr__(self, "max_cost", decimal_amount(self.max_cost, field_name="max_cost"))
        object.__setattr__(self, "currency", _currency(self.currency, field_name="grant currency"))
        approved = require_aware(self.approved_at, field_name="approved_at")
        expires = require_aware(self.expires_at, field_name="expires_at")
        if expires <= approved:
            raise ContractError("grant expiry must be later than approval")
        object.__setattr__(self, "approved_at", approved)
        object.__setattr__(self, "expires_at", expires)
        if self.revoked_at is not None:
            object.__setattr__(self, "revoked_at", require_aware(self.revoked_at, field_name="revoked_at"))
        if self.editorial_profile_id is not None and not self.editorial_profile_id.strip():
            raise ContractError("editorial_profile_id must be non-empty when provided")
        if isinstance(self.max_calls, bool) or not isinstance(self.max_calls, int) or self.max_calls < 1:
            raise ContractError("max_calls must be an integer >= 1")

    def permits(self, *, provider_id: str, model_id: str, capability: str, operation: str,
                cost: Decimal, currency: str, editorial_profile_id: str, now: datetime) -> bool:
        instant = require_aware(now, field_name="now")
        amount = decimal_amount(cost, field_name="cost")
        return (
            self.revoked_at is None
            and self.approved_at <= instant < self.expires_at
            and self.provider_id == provider_id
            and self.model_id == model_id
            and self.capability == capability
            and self.operation == operation
            and self.currency == _currency(currency, field_name="currency")
            and amount <= self.max_cost
            and (self.editorial_profile_id is None or self.editorial_profile_id == editorial_profile_id)
        )


@dataclass(frozen=True)
class CandidateAssessment:
    provider_id: str
    model_id: str
    eligible: bool
    reason: str


@dataclass(frozen=True)
class RouteDecision:
    status: DecisionStatus
    provider_id: str | None
    model_id: str | None
    estimated_cost: Decimal | None
    currency: str | None
    reason: str
    considered: tuple[CandidateAssessment, ...] = ()


__all__ = [
    "CONTRACT_VERSION", "ContractError", "Capability", "RouteMode", "DecisionStatus",
    "ReservationStatus", "PriceQuote", "ProviderCapability", "CapabilityRequest",
    "AuthorizationGrant", "CandidateAssessment", "RouteDecision", "decimal_amount",
    "require_aware",
]
