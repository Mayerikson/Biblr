"""Single reviewed Wikimedia/Crossref operator round, not a scheduler.

Live use requires a separately trusted review, explicit confirmation and
permitted runtime. Tests inject a fake HTTPS transport. No proxy bypass,
automatic retries, new plan, source promotion, or publication.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import time
from typing import Callable
from urllib.request import getproxies

from .research_discovery import DEFAULT_FETCH_TIMEOUT, SafeWebFetcher
from .source_pilot import CROSSREF, MAX_FIXTURE_BYTES, WIKI, build_plan
from .source_pilot_dispatch import dispatch_reviewed_one
from .source_pilot_preflight import MAX_OPERATOR_SPACING_SECONDS, MAX_REVIEW_BYTES, check_review
from .source_pilot_quota import PilotQuota, QuotaDenied
from .state import State

ARTIFACT_DIRECTORY = "source-pilot-artifacts"


def require_credential_free_egress() -> None:
    """Fail closed on a configured proxy; never turn it off or route around it.

    This is not proof that a direct route is authorized or available. The
    external egress review must establish that separately. No proxy values
    are logged, and no DNS/network request is made here.
    """
    if any(key.lower() != "no" and value for key, value in getproxies().items()):
        raise QuotaDenied("proxy configured; credential-free direct runtime review required")


def read_review(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("review must be a regular local file")
    with path.open("rb") as stream:
        return stream.read(MAX_REVIEW_BYTES + 1)


def _write_new(path: Path, content: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def _capture(directory: Path, request_id: str, payload: bytes, converted: object, audit: dict) -> str:
    # Canonical IDs only; do not construct filenames from remote titles.
    if hashlib.sha256(payload).hexdigest() != audit["payload_sha256"]:
        raise ValueError("payload does not match validated capture")
    normalized = json.dumps({
        "metadata": audit, "converted": converted,
        "source_homologated": False, "ranking_authorized": False,
    }, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("utf-8")
    # Crossref's envelope may contain fields outside the selected work items.
    # Keep only allowlisted normalized metadata plus the exact payload digest;
    # do not retain potentially extraneous raw bibliographic content.
    if audit["source_id"] == WIKI:
        _write_new(directory / f"{request_id}.payload.json", payload)
    _write_new(directory / f"{request_id}.evidence.json", normalized)
    return hashlib.sha256(normalized).hexdigest()


def validate_operator_review(review_bytes: bytes, *, trusted_review_sha256: str,
                             as_of: date, now: datetime, confirm_network: bool):
    """Preflight without State or network; never synthesize approval evidence."""
    if confirm_network is not True:
        raise QuotaDenied("explicit network confirmation required")
    grants = check_review(review_bytes, expected_sha256=trusted_review_sha256,
                          as_of=as_of, now=now)
    if any(g.min_spacing_seconds > MAX_OPERATOR_SPACING_SECONDS for g in grants):
        raise QuotaDenied("review spacing exceeds bounded operator-round wait")
    return grants


def _run_reviewed_round(
    state: State, *, as_of: date, review_bytes: bytes, trusted_review_sha256: str,
    confirm_network: bool, fetcher: SafeWebFetcher, clock: Callable[[], datetime],
    sleep: Callable[[float], None],
) -> dict:
    """Compose existing gates and preserve validated payloads locally.

    No live transport is constructed here. The public operator entry point
    checks runtime egress restrictions before constructing its safe fetcher.
    The clock and transport are injected in tests.
    """
    grants = validate_operator_review(
        review_bytes, trusted_review_sha256=trusted_review_sha256,
        as_of=as_of, now=clock(), confirm_network=confirm_network)
    if (type(fetcher) is not SafeWebFetcher or fetcher.max_redirects != 0
            or fetcher.max_bytes != MAX_FIXTURE_BYTES
            or type(fetcher.timeout) not in (int, float)
            or fetcher.timeout != DEFAULT_FETCH_TIMEOUT):
        raise QuotaDenied("fetcher does not match reviewed profile")
    plan = build_plan(as_of, second_source=CROSSREF)
    limits = {grant.source_id: grant for grant in grants}
    quota = PilotQuota(state, {
        source: tuple(r.request_sha256 for r in plan.requests if r.source_id == source)
        for source in (WIKI, CROSSREF)
    })
    directory = state.db_path.parent / ARTIFACT_DIRECTORY
    if directory.exists() or directory.is_symlink():
        raise QuotaDenied("pilot artifact directory already exists; no reset")
    # Atomically consume the round even if the process subsequently crashes or
    # cannot write evidence. No duplicate CLI execution can restart it.
    quota.begin_reviewed_round(trusted_review_sha256, now=clock())
    directory.mkdir(mode=0o700, exist_ok=False)
    seen = {WIKI: 0, CROSSREF: 0}
    finished = {}
    stopped = False
    results = []
    for request in plan.requests:
        source = request.source_id
        identity = {"id": request.id, "source_id": source,
                    "request_sha256": request.request_sha256}
        if stopped:
            results.append({**identity, "status": "SKIPPED_ROUND_STOPPED"})
            continue
        grant = limits[source]
        if seen[source] >= grant.attempts:
            results.append({**identity, "status": "SKIPPED_REVIEW_LIMIT"})
            continue
        if source in finished:
            earliest = finished[source] + timedelta(seconds=grant.min_spacing_seconds)
            wait = (earliest - clock()).total_seconds()
            if wait > MAX_OPERATOR_SPACING_SECONDS:
                results.append({**identity, "status": "BLOCKED_CLOCK_OR_SPACING"})
                stopped = True
                continue
            if wait > 0:
                sleep(wait)
        try:
            result = dispatch_reviewed_one(
                state, as_of, request.id, review_bytes=review_bytes,
                trusted_review_sha256=trusted_review_sha256, fetcher=fetcher,
                clock=clock, separately_authorized=True,
                capture_sink=lambda rid, payload, doc, audit: _capture(directory, rid, payload, doc, audit),
            )
        except ValueError:
            results.append({**identity, "status": "BLOCKED_REVIEW_OR_QUOTA"})
            stopped = True
            continue
        seen[source] += 1
        finished[source] = clock()
        results.append({**identity, **result, "status": result["outcome"].upper()})
        if result["outcome"] != "ok":
            stopped = True
    report = {
        "schema_version": 1, "pilot_id": plan.pilot_id,
        "plan_sha256": plan.report()["plan_sha256"],
        "review_sha256": trusted_review_sha256,
        "status": "PARTIAL_OR_BLOCKED" if stopped else "PASS",
        "reserved_attempts_returned": sum(seen.values()),
        "max_allowed_attempts": sum(g.attempts for g in grants),
        "cost_ceiling_brl": 0,
        "source_homologated": False, "ranking_authorized": False,
        "actual_audience_market": None,
        "results": results,
    }
    _write_new(directory / "round-report.json", json.dumps(
        report, ensure_ascii=True, allow_nan=False, indent=2).encode("utf-8"))
    return report


def run_operator_round(
    state: State, *, as_of: date, review_bytes: bytes, trusted_review_sha256: str,
    confirm_network: bool = False,
) -> dict:
    """Explicit one-shot entry point for a permitted, reviewed runtime only."""
    clock = lambda: datetime.now(timezone.utc)
    validate_operator_review(review_bytes, trusted_review_sha256=trusted_review_sha256,
                             as_of=as_of, now=clock(), confirm_network=confirm_network)
    require_credential_free_egress()
    fetcher = SafeWebFetcher(timeout=DEFAULT_FETCH_TIMEOUT,
                             max_bytes=MAX_FIXTURE_BYTES, max_redirects=0)
    return _run_reviewed_round(state, as_of=as_of, review_bytes=review_bytes,
                               trusted_review_sha256=trusted_review_sha256,
                               confirm_network=confirm_network, fetcher=fetcher,
                               clock=clock, sleep=time.sleep)
