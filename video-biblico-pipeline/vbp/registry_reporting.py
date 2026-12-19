"""Offline manifest loader and provenance preflight for existing topic reports."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path

from .intelligence_registry import (
    Alias, CanonicalTopic, CanonicalTopicRegistry, Observation, Source, SourceRegistry,
)

MAX_BYTES = 256 * 1024
MAX_ROWS = 500


def encode_observation_bundle(body):
    """Canonical ASCII-safe wire encoding for local observation manifests."""
    return (json.dumps(body, ensure_ascii=True, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(_):
    raise ValueError("non-finite JSON number")


def _document(path, fields):
    # Read a bounded amount before parsing. Do not log paths or raw document contents.
    with Path(path).open("rb") as stream:
        payload = stream.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise ValueError("registry document exceeds size limit")
    try:
        doc = json.loads(payload.decode("utf-8"), object_pairs_hook=_pairs,
                         parse_constant=_reject_constant)
        if (not isinstance(doc, dict) or set(doc) != fields
                or type(doc["schema_version"]) is not int or doc["schema_version"] != 1):
            raise ValueError("invalid registry schema or version")
        return doc, hashlib.sha256(payload).hexdigest()
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid registry JSON document") from exc


def _array(value):
    if not isinstance(value, list) or len(value) > MAX_ROWS:
        raise ValueError("invalid or oversized registry array")
    return value


def _day(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("date must be YYYY-MM-DD")
    return parsed


def _record(row):
    if not isinstance(row, dict):
        raise ValueError('registry record must be an object')
    return dict(row)


def _source(row):
    data = _record(row)
    for field in ("countries", "locales"):
        data[field] = tuple(_array(data[field]))
    if data.get("reviewed_until") is not None:
        data["reviewed_until"] = _day(data["reviewed_until"])
    return Source(**data)


def _topic(row):
    data = _record(row)
    for field in ("aliases", "negative_terms"):
        data[field] = tuple(Alias(**_record(alias)) for alias in _array(data.get(field, [])))
    return CanonicalTopic(**data)


@dataclass(frozen=True)
class RegistryManifest:
    sources: SourceRegistry
    topics: CanonicalTopicRegistry
    sha256: str


def load_registry_manifest(path) -> RegistryManifest:
    doc, digest = _document(path, {"schema_version", "sources", "topics"})
    try:
        return RegistryManifest(
            SourceRegistry(_source(row) for row in _array(doc["sources"])),
            CanonicalTopicRegistry(_topic(row) for row in _array(doc["topics"])),
            digest,
        )
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise ValueError("invalid source or topic manifest record") from exc


def load_observations(path) -> tuple[tuple[Observation, ...], str]:
    doc, digest = _document(path, {"schema_version", "observations"})
    records = []
    identities = set()
    try:
        for row in _array(doc["observations"]):
            data = _record(row)
            for field in ("window_start", "window_end"):
                data[field] = _day(data[field])
            data["collected_at"] = datetime.fromisoformat(data["collected_at"])
            record = Observation(**data)
            identity = (*record.comparable_series(), record.window_start, record.window_end)
            if identity in identities:
                raise ValueError("duplicate observation series window")
            identities.add(identity)
            records.append(record)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise ValueError("invalid or duplicate observation record") from exc
    return tuple(records), digest


def build_registry_readiness(manifest: RegistryManifest, observations=(), *,
                             observations_sha256=None, as_of: date) -> dict:
    """Classify original observations; never normalize, rank or approve them."""
    if type(as_of) is not date:
        raise ValueError("as_of must be a date")
    rows = []
    for observation in observations:
        source = manifest.sources.get(observation.source_id)
        resolution = manifest.topics.resolve(observation.query, observation.locale)
        reasons = []
        if source is None:
            reasons.append("UNKNOWN_SOURCE")
        elif not source.scoring_eligible(as_of=as_of, country=observation.country,
                                         locale=observation.locale):
            reasons.append("SOURCE_METADATA_INELIGIBLE")
        if resolution["status"] != "MATCHED":
            reasons.append("TOPIC_" + resolution["status"])
        if observation.value is None:
            reasons.append("MISSING_VALUE")
        if (observation.collected_at.astimezone(timezone.utc).date() > as_of
                or observation.window_end > observation.collected_at.astimezone(timezone.utc).date()):
            reasons.append("INVALID_OBSERVATION_TIME")
        if not observation.coverage.strip() or observation.coverage.strip().casefold() == "unknown":
            reasons.append("UNKNOWN_COVERAGE")
        rows.append({
            "source_id": observation.source_id,
            "topic_id": resolution["topic_id"],
            "topic_resolution": resolution,
            "country": observation.country,
            "locale": observation.locale,
            "payload_sha256": observation.payload_sha256,
            "status": "BLOCKED" if reasons else "METADATA_ELIGIBLE",
            "reasons": reasons,
        })
    eligible = sum(row["status"] == "METADATA_ELIGIBLE" for row in rows)
    return {
        "schema_version": 1,
        "as_of": as_of.isoformat(),
        "registry_sha256": manifest.sha256,
        "observations_sha256": observations_sha256,
        "registered_sources": len(manifest.sources.list()),
        "registered_topics": len(manifest.topics.list()),
        "observation_count": len(rows),
        "metadata_eligible_count": eligible,
        "blocked_count": len(rows) - eligible,
        "status": "NO_DATA" if not rows else "REVIEW_REQUIRED" if eligible else "BLOCKED",
        "observations": rows,
        "opportunity_score": None,
        "ranking_authorized": False,
        "human_review_required": True,
        "limitations": [
            "Metadata eligibility is not source homologation, payload verification or permission to collect.",
            "Legacy Trend/Alert triage is not provenance-bound to these observations and cannot be promoted.",
            "No metric normalization, ranking or publication is performed.",
        ],
    }
