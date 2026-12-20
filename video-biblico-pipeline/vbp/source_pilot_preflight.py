"""Offline review contract for the fixed Wikimedia/Crossref pilot.

A digest is an integrity pin, not a signature or permission. The caller must
obtain it from a separately trusted reviewer; this module makes no requests
and grants no live access. The CLI only prepares/checks review evidence.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from .registry_reporting import _pairs, _reject_constant
from .research_discovery import DEFAULT_FETCH_TIMEOUT, FETCH_ACCEPT, FETCH_USER_AGENT
from .source_pilot import CROSSREF, MAX_FIXTURE_BYTES, MAX_PER_SOURCE, WIKI, build_plan
from .source_pilot_quota import SHA, SourceGrant

MAX_REVIEW_BYTES = 16 * 1024
MAX_REVIEW_AGE = timedelta(days=7)
MAX_OPERATOR_SPACING_SECONDS = 60
SOURCES = {
    WIKI: {
        "host": "wikimedia.org",
        "path_prefix": "/api/rest_v1/metrics/pageviews/per-article/",
        "spacing_seconds": 15,
        "policy_urls": (
            "https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html",
            "https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits",
        ),
    },
    CROSSREF: {
        "host": "api.crossref.org",
        "path_prefix": "/works",
        "spacing_seconds": 2,
        "policy_urls": (
            "https://www.crossref.org/documentation/retrieve-metadata/rest-api/",
            "https://www.crossref.org/blog/announcing-changes-to-rest-api-rate-limits/",
        ),
    },
}
EVIDENCE_FIELDS = (
    "policy_evidence_sha256", "quota_evidence_sha256",
    "egress_evidence_sha256", "headers_evidence_sha256",
)
REVIEW_FIELDS = {
    "schema_version", "plan_sha256", "profile_sha256", "approved",
    "reviewed_at", "valid_until", "sources",
}
SOURCE_FIELDS = {
    "source_id", "cost_micros_brl", "attempts", "min_spacing_seconds",
    *EVIDENCE_FIELDS,
}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _hash(value: object) -> bool:
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def _utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("explicit UTC-aware time required")
    return value.astimezone(timezone.utc)


def _parse_utc(value: object) -> datetime:
    if not isinstance(value, str):
        raise ValueError("review time must be a UTC ISO timestamp")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() != timedelta(0):
        raise ValueError("review times must be UTC")
    return parsed


def prepare(as_of: date) -> dict:
    """Produce a deterministic, credential-free packet; no DNS, HTTP or State."""
    plan = build_plan(as_of, second_source=CROSSREF)
    requests = []
    for req in plan.requests:
        policy = SOURCES[req.source_id]
        parsed = urlsplit(req.url)
        if (parsed.scheme != "https" or parsed.netloc != policy["host"]
                or not parsed.path.startswith(policy["path_prefix"])
                or parsed.fragment or parsed.username or parsed.password):
            raise ValueError("canonical request no longer matches outbound scope")
        if req.source_id == CROSSREF and parsed.path != "/works":
            raise ValueError("Crossref path outside reviewed public pool")
        requests.append({"source_id": req.source_id, "id": req.id,
                         "url": req.url, "request_sha256": req.request_sha256})
    profile = {
        "method": "GET", "scheme": "https",
        "user_agent": FETCH_USER_AGENT, "accept": FETCH_ACCEPT,
        "socket_timeout_seconds": DEFAULT_FETCH_TIMEOUT,
        "response_content_type": "application/json",
        "max_response_bytes": MAX_FIXTURE_BYTES, "max_redirects": 0,
        "max_retries": 0, "max_total_attempts": len(requests),
        "concurrency": 1, "credentials": "none",
        "environment_proxy_review_required": True,
        "operator_round_limit": 1,
        "operator_stop_on_any_failed_attempt": True,
        "operator_max_spacing_seconds": MAX_OPERATOR_SPACING_SECONDS,
        "operator_proxy_policy": "reject_configured_proxy_no_bypass",
        "operator_capture_policy": "local_wiki_payload_crossref_normalized_only",
        "stop_entire_pilot_on": ["billing", "unsettled_attempt"],
        "stop_source_on": ["forbidden", "rate_limited", "invalid", "unknown"],
        "sources": [{"source_id": source, **policy, "policy_urls": list(policy["policy_urls"])}
                    for source, policy in SOURCES.items()],
        "requests": requests,
    }
    plan_hash = plan.report()["plan_sha256"]
    profile_hash = _sha(json.dumps(profile, sort_keys=True, separators=(",", ":")).encode())
    return {
        "status": "REVIEW_REQUIRED",
        "mode": "offline_preflight",
        "live_requests": 0,
        "live_authorized": False,
        "source_grants_issued": False,
        "ranking_authorized": False,
        "plan_sha256": plan_hash,
        "profile_sha256": profile_hash,
        "profile": profile,
        "review_template": {
            "schema_version": 1, "plan_sha256": plan_hash,
            "profile_sha256": profile_hash, "approved": False,
            "reviewed_at": None, "valid_until": None,
            "sources": [{
                "source_id": source, "cost_micros_brl": 0, "attempts": MAX_PER_SOURCE,
                "min_spacing_seconds": policy["spacing_seconds"],
                **dict.fromkeys(EVIDENCE_FIELDS),
            } for source, policy in SOURCES.items()],
        },
    }


def check_review(payload: bytes, *, expected_sha256: str, as_of: date,
                 now: datetime) -> tuple[SourceGrant, ...]:
    """Validate an externally reviewed packet and derive bounded grant values.

    The expected digest must come from an independently trusted approval path;
    computing it from the untrusted packet is not approval. Returned values
    are for integration testing/preparation, not a live transport enablement.
    No grants are persisted and no provider is called here.
    """
    if (not isinstance(payload, bytes) or not 0 < len(payload) <= MAX_REVIEW_BYTES
            or not _hash(expected_sha256) or _sha(payload) != expected_sha256):
        raise ValueError("review does not match pinned bytes or size limit")
    try:
        doc = json.loads(payload.decode("utf-8"), object_pairs_hook=_pairs,
                         parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid review JSON") from exc
    packet = prepare(as_of)
    if (not isinstance(doc, dict) or set(doc) != REVIEW_FIELDS
            or type(doc["schema_version"]) is not int or doc["schema_version"] != 1
            or doc["approved"] is not True
            or doc["plan_sha256"] != packet["plan_sha256"]
            or doc["profile_sha256"] != packet["profile_sha256"]):
        raise ValueError("review missing approval or exact pilot/profile binding")
    ts = _utc(now)
    verified, expires = _parse_utc(doc["reviewed_at"]), _parse_utc(doc["valid_until"])
    if not verified <= ts < expires or expires - verified > MAX_REVIEW_AGE:
        raise ValueError("review stale, future or exceeds seven days")
    rows = doc["sources"]
    if not isinstance(rows, list) or len(rows) != len(SOURCES):
        raise ValueError("review must contain exactly two source grants")
    grants = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != SOURCE_FIELDS:
            raise ValueError("unexpected source review fields")
        source = row["source_id"]
        if not isinstance(source, str) or source not in SOURCES or source in grants:
            raise ValueError("unsupported or duplicate reviewed source")
        spacing, attempts, cost = row["min_spacing_seconds"], row["attempts"], row["cost_micros_brl"]
        if (type(spacing) is not int or not SOURCES[source]["spacing_seconds"] <= spacing <= 86400
                or type(attempts) is not int or not 1 <= attempts <= MAX_PER_SOURCE
                or type(cost) is not int or cost != 0
                or not all(_hash(row[key]) for key in EVIDENCE_FIELDS)):
            raise ValueError("source review lacks bounded zero-cost evidence")
        grants[source] = SourceGrant(source, expected_sha256, verified, expires,
                                     attempts, spacing, cost, True)
    if grants.keys() != SOURCES.keys():
        raise ValueError("review missing required source")
    return tuple(grants[source] for source in SOURCES)


def validate_file(path: Path, *, expected_sha256: str, as_of: date, now: datetime) -> dict:
    """Offline CLI report: never returns authorization or a serialized grant."""
    if path.is_symlink() or not path.is_file():
        raise ValueError("review must be a regular local file")
    with path.open("rb") as stream:
        payload = stream.read(MAX_REVIEW_BYTES + 1)
    grants = check_review(payload, expected_sha256=expected_sha256, as_of=as_of, now=now)
    return {
        "status": "REVIEW_CONTRACT_PASS",
        "mode": "offline_review_check",
        "review_sha256": expected_sha256,
        "sources_checked": [grant.source_id for grant in grants],
        "live_requests": 0, "live_authorized": False,
        "source_grants_issued": False, "ranking_authorized": False,
        "external_approval_verified": False,
    }
