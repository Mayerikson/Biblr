"""Internal quota-to-fetch integration, exercised with simulated HTTP.

SourceGrant evidence must be verified separately before operational use.
Never retry or follow redirects.
"""
from __future__ import annotations

from datetime import date, datetime
import re
from typing import Callable
from urllib.error import HTTPError

from . import crossref_bibliography, gdelt_observations, wikimedia_observations
from .research_discovery import ResearchDiscoveryError, SafeWebFetcher
from .source_pilot import CROSSREF, GDELT, MAX_FIXTURE_BYTES, WIKI, build_plan
from .source_pilot_quota import PilotQuota, QuotaDenied, SourceGrant
from .state import State


def dispatch_one(
    state: State, as_of: date, request_id: str, grant: SourceGrant | None,
    *, fetcher: SafeWebFetcher, clock: Callable[[], datetime],
    second_source: str = GDELT,
    capture_sink: Callable[[str, bytes, object, dict], str] | None = None,
) -> dict:
    """Reserve the exact canonical request, dispatch once and settle the ledger.

    The caller supplies an explicitly configured single-request fetcher and a
    UTC-aware clock. No default transport, retries, fallback, live enablement,
    or observation promotion. Unknown settlement failures propagate: a pending
    attempt remains blocked on restart.
    """
    if (type(fetcher) is not SafeWebFetcher or fetcher.max_redirects != 0
            or not 1 <= fetcher.max_bytes <= MAX_FIXTURE_BYTES):
        raise QuotaDenied("pilot requires a bounded fetcher without redirects")
    plan = build_plan(as_of, second_source=second_source)
    request = next((r for r in plan.requests if r.id == request_id), None)
    if request is None:
        raise QuotaDenied("request not in canonical pilot")
    # Additional conservative local floor for the explicit bibliographic plan:
    # Wikimedia 15s (below even the unidentified 10/min limit), Crossref 2s
    # (below the stricter documented public list limit). These do not grant access.
    if second_source == CROSSREF:
        floor = 15 if request.source_id == WIKI else 2
        if (not isinstance(grant, SourceGrant)
                or type(grant.min_spacing_seconds) is not int
                or grant.min_spacing_seconds < floor):
            raise QuotaDenied("bibliographic pilot source spacing is below the local floor")
    quota = PilotQuota(state, {
        source: tuple(r.request_sha256 for r in plan.requests if r.source_id == source)
        for source in (WIKI, second_source)
    })
    attempt = quota.reserve(request.source_id, request.request_sha256, grant, now=clock())
    row = {
        "attempt_id": attempt, "request_sha256": request.request_sha256,
        "source_id": request.source_id, "source_homologated": False,
        "ranking_authorized": False,
    }
    outcome = "unknown"
    try:
        fetched = fetcher.fetch(request.url)
    except ResearchDiscoveryError as exc:
        cause = exc.__cause__
        if isinstance(cause, HTTPError):
            outcome = {402: "billing", 403: "forbidden", 429: "rate_limited"}.get(
                cause.code, "unknown"
            )
    except Exception:
        # An exception is not a zero observation and is never a retry signal.
        pass
    else:
        try:
            if (fetched.url != request.url or fetched.content_type != "application/json"
                    or not isinstance(fetched.data, bytes)
                    or not 0 < len(fetched.data) <= MAX_FIXTURE_BYTES):
                raise ValueError("unexpected response")
            captured = clock()
            if request.source_id == WIKI:
                converted, audit = wikimedia_observations.convert(
                    fetched.data, project=request.edition, article=request.term,
                    start=plan.start, end=plan.end, collected_at=captured,
                )
            elif request.source_id == GDELT:
                converted, audit = gdelt_observations.convert(
                    fetched.data, request_url=request.url, locale=request.locale,
                    collected_at=captured,
                )
            else:
                converted, audit = crossref_bibliography.convert(fetched.data)
            row.update(payload_sha256=audit["payload_sha256"], bytes=len(fetched.data))
            if request.source_id == CROSSREF:
                row.update(bibliographic_records=audit["bibliographic_records"],
                           signal_kind=audit["signal_kind"])
            else:
                row.update(observations=audit["observations"], missing_days=audit["missing_days"])
            if capture_sink is not None:
                try:
                    capture_sha = capture_sink(request.id, fetched.data, converted, {
                        **row, "captured_at": captured.isoformat(),
                        "audit": audit,
                    })
                    if not isinstance(capture_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", capture_sha):
                        raise ValueError("capture sink did not return evidence digest")
                    row["capture_sha256"] = capture_sha
                except Exception:
                    # A failed local evidence write is not an accepted attempt.
                    outcome = "unknown"
                else:
                    outcome = "ok"
            else:
                outcome = "ok"
        except (ValueError, TypeError, KeyError):
            outcome = "invalid"
    quota.record_outcome(attempt, outcome, now=clock())
    return {**row, "outcome": outcome}


def dispatch_reviewed_one(
    state: State, as_of: date, request_id: str, *,
    review_bytes: bytes, trusted_review_sha256: str,
    fetcher: SafeWebFetcher, clock: Callable[[], datetime],
    separately_authorized: bool = False,
    capture_sink: Callable[[str, bytes, object, dict], str] | None = None,
) -> dict:
    """Bind a simulated dispatch to the externally reviewed exact public plan.

    A trusted operator must
    establish the review digest and separate authorization outside this code;
    neither a digest nor this function establishes reviewer identity.
    """
    from .research_discovery import DEFAULT_FETCH_TIMEOUT
    from .source_pilot_preflight import check_review

    if separately_authorized is not True:
        raise QuotaDenied("separate authorization required")
    if (type(fetcher) is not SafeWebFetcher or fetcher.max_redirects != 0
            or fetcher.max_bytes != MAX_FIXTURE_BYTES
            or type(fetcher.timeout) not in (int, float)
            or fetcher.timeout != DEFAULT_FETCH_TIMEOUT):
        raise QuotaDenied("fetcher does not match reviewed outbound profile")
    grants = check_review(review_bytes, expected_sha256=trusted_review_sha256,
                          as_of=as_of, now=clock())
    plan = build_plan(as_of, second_source=CROSSREF)
    request = next((req for req in plan.requests if req.id == request_id), None)
    if request is None:
        raise QuotaDenied("request not in reviewed pilot")
    grant = next(g for g in grants if g.source_id == request.source_id)
    # dispatch_one reserves with a fresh clock, rechecking the grant expiration.
    result = dispatch_one(state, as_of, request_id, grant, fetcher=fetcher,
                          clock=clock, second_source=CROSSREF, capture_sink=capture_sink)
    return {**result, "review_sha256": trusted_review_sha256}
