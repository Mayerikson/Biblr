"""Versioned offline source and canonical topic contracts; no collection or writes."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
import math
import re
import unicodedata

SOURCE_CLASSES = frozenset({
    "OFFICIAL_FREE", "OFFICIAL_QUOTA_LIMITED", "MANUAL", "PAID",
    "APPROVAL_REQUIRED", "UNVERIFIED", "REJECTED",
})
SOURCE_POLICIES = frozenset({
    "cross_source_composable", "manual_qualitative", "isolated", "not_approved",
})
LOCALES = frozenset({"pt-BR", "en", "es", "zh-CN", "ru", "ja"})
SCHEMA_VERSION = 1


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be nonempty text")
    return value.strip()


def _id(value, field):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,95}", value):
        raise ValueError(f"invalid {field}")
    return value


def normalize_alias(value: str) -> str:
    # Preserve accents and script; do not transliterate or guess translations.
    return " ".join(unicodedata.normalize("NFKC", _text(value, "alias")).casefold().split())


@dataclass(frozen=True)
class Source:
    source_id: str
    provider_id: str
    classification: str
    policy: str
    countries: tuple[str, ...]
    locales: tuple[str, ...]
    endpoint_reference: str | None = None
    terms_reference: str | None = None
    license_reference: str | None = None
    quota_per_day: int | None = None
    cost_ceiling_microusd: int | None = None
    reliability: str = "UNKNOWN"
    review_reference: str | None = None
    reviewed_until: date | None = None

    def __post_init__(self):
        _id(self.source_id, "source_id")
        _id(self.provider_id, "provider_id")
        if self.classification not in SOURCE_CLASSES or self.policy not in SOURCE_POLICIES:
            raise ValueError("invalid source classification or policy")
        if not isinstance(self.countries, tuple) or not self.countries or any(
            not isinstance(c, str) or not re.fullmatch(r"[A-Z]{2}", c) for c in self.countries
        ) or len(set(self.countries)) != len(self.countries):
            raise ValueError("countries must be unique two-letter codes")
        if not isinstance(self.locales, tuple) or not self.locales or any(
            locale not in LOCALES for locale in self.locales
        ) or len(set(self.locales)) != len(self.locales):
            raise ValueError("invalid or repeated locale")
        for name in ("quota_per_day", "cost_ceiling_microusd"):
            value = getattr(self, name)
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError(f"invalid {name}")
        for name in ("endpoint_reference", "terms_reference", "license_reference", "review_reference"):
            value = getattr(self, name)
            if value is not None:
                _text(value, name)
        if self.reviewed_until is not None and type(self.reviewed_until) is not date:
            raise ValueError("reviewed_until must be a date")
        if self.reliability not in {"A", "B", "C", "D", "UNKNOWN"}:
            raise ValueError("invalid reliability")
        if self.provider_id in {"youtube_api", "youtube_analytics_api"} and self.policy not in {
            "isolated", "not_approved"
        }:
            raise ValueError("YouTube API signals must remain isolated")

    def scoring_eligible(self, *, as_of: date, country: str, locale: str) -> bool:
        """Metadata eligibility only, never live authorization or legal verification."""
        if type(as_of) is not date:
            raise ValueError("as_of must be a date")
        return (
            self.classification in {"OFFICIAL_FREE", "OFFICIAL_QUOTA_LIMITED", "MANUAL"}
            and self.policy in {"cross_source_composable", "manual_qualitative"}
            and self.cost_ceiling_microusd == 0
            and (self.classification == "MANUAL" or (self.quota_per_day or 0) > 0)
            and self.endpoint_reference is not None
            and self.terms_reference is not None
            and self.license_reference is not None
            and self.review_reference is not None
            and self.reviewed_until is not None
            and as_of <= self.reviewed_until
            # ZZ is a non-market sentinel, never an actual audience country.
            and country != "ZZ" and country in self.countries and locale in self.locales
        )


class SourceRegistry:
    def __init__(self, sources):
        self._sources = {}
        for source in sources:
            if not isinstance(source, Source) or source.source_id in self._sources:
                raise ValueError("invalid or duplicate source")
            self._sources[source.source_id] = source

    def get(self, source_id: str) -> Source | None:
        return self._sources.get(source_id)

    def list(self) -> tuple[Source, ...]:
        return tuple(self._sources[k] for k in sorted(self._sources))


@dataclass(frozen=True)
class Alias:
    locale: str
    label: str

    def __post_init__(self):
        if self.locale not in LOCALES:
            raise ValueError("unsupported locale")
        normalize_alias(self.label)


@dataclass(frozen=True)
class CanonicalTopic:
    topic_id: str
    definition: str
    aliases: tuple[Alias, ...]
    provenance: str
    negative_terms: tuple[Alias, ...] = ()

    def __post_init__(self):
        _id(self.topic_id, "topic_id")
        _text(self.definition, "definition")
        _text(self.provenance, "provenance")
        for field in ("aliases", "negative_terms"):
            terms = getattr(self, field)
            if not isinstance(terms, tuple) or any(not isinstance(a, Alias) for a in terms):
                raise ValueError(f"invalid {field}")
            keys = [(a.locale, normalize_alias(a.label)) for a in terms]
            if len(set(keys)) != len(keys):
                raise ValueError(f"duplicate {field}")
        if not self.aliases:
            raise ValueError("at least one curated alias required")


class CanonicalTopicRegistry:
    def __init__(self, topics):
        self._topics = {}
        self._index = {}
        for topic in topics:
            if not isinstance(topic, CanonicalTopic) or topic.topic_id in self._topics:
                raise ValueError("invalid or duplicate canonical topic")
            self._topics[topic.topic_id] = topic
            for alias in topic.aliases:
                key = (alias.locale, normalize_alias(alias.label))
                self._index.setdefault(key, set()).add(topic.topic_id)

    def resolve(self, label: str, locale: str, *, context: str | None = None) -> dict:
        if locale not in LOCALES:
            raise ValueError("unsupported locale")
        matches = sorted(self._index.get((locale, normalize_alias(label)), ()))
        excluded = []
        if context is not None:
            normalized = normalize_alias(context)
            for topic_id in matches:
                if any(a.locale == locale and normalize_alias(a.label) in normalized
                       for a in self._topics[topic_id].negative_terms):
                    excluded.append(topic_id)
        remaining = [topic_id for topic_id in matches if topic_id not in excluded]
        # Never guess an identity from partial text, transliteration or unresolved collisions.
        status = "MATCHED" if len(remaining) == 1 else "AMBIGUOUS" if remaining else "UNRESOLVED"
        return {
            "schema_version": SCHEMA_VERSION,
            "status": status,
            "topic_id": remaining[0] if status == "MATCHED" else None,
            "candidate_ids": remaining,
            "excluded_ids": excluded,
            "method": "curated_exact_locale_alias_v1",
        }

    def list(self) -> tuple[CanonicalTopic, ...]:
        return tuple(self._topics[k] for k in sorted(self._topics))

@dataclass(frozen=True)
class Observation:
    """Raw signal with provenance; not a normalized editorial dimension."""
    source_id: str
    query: str
    country: str
    locale: str
    metric: str
    unit: str
    window_start: date
    window_end: date
    collected_at: datetime
    payload_sha256: str
    value: int | float | None
    coverage: str
    series_id: str
    granularity: str

    def __post_init__(self):
        _id(self.source_id, "source_id")
        for field in ("query", "metric", "unit", "coverage", "series_id", "granularity"):
            _text(getattr(self, field), field)
        if not isinstance(self.country, str) or not re.fullmatch(r"[A-Z]{2}", self.country):
            raise ValueError("invalid country")
        if self.locale not in LOCALES:
            raise ValueError("unsupported locale")
        if type(self.window_start) is not date or type(self.window_end) is not date or self.window_start > self.window_end:
            raise ValueError("invalid observation window")
        if not isinstance(self.collected_at, datetime) or self.collected_at.utcoffset() is None:
            raise ValueError("collection timestamp must be timezone-aware")
        if not isinstance(self.payload_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", self.payload_sha256):
            raise ValueError("invalid payload SHA-256")
        if self.value is not None and (
            type(self.value) not in (int, float)
            or (isinstance(self.value, float) and not math.isfinite(self.value))
        ):
            raise ValueError("invalid metric value")

    def comparable_series(self) -> tuple:
        """Only a necessary identity check; adapters must still validate windows/units."""
        return (self.source_id, self.country, self.locale, self.query,
                self.metric, self.unit, self.series_id, self.granularity)
