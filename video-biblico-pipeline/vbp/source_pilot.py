"""Deterministic Brazil source-pilot plan and offline-only contract replay."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from . import crossref_bibliography, gdelt_observations, source_ingestion, wikimedia_observations

PILOT_ID = "br-editorial-sources-v1"
EDITION = "pt.wikipedia"
WINDOW_DAYS = 14
MAX_TOTAL = 4
MAX_PER_SOURCE = 2
MAX_FIXTURE_BYTES = 256 * 1024
WIKI = "wikimedia.pageviews"
GDELT = "gdelt.events"
CROSSREF = crossref_bibliography.SOURCE_ID
BIBLIOGRAPHIC_PILOT_ID = "br-bibliographic-pilot-v1"
BIBLIOGRAPHIC_TERMS = {
    "rute-noemi": "Book of Ruth Naomi",
    "piramides-gize": "Pyramids of Giza",
}
TOPICS = (
    ("rute-noemi", "Livro de Rute", '"Book of Ruth" "Naomi"'),
    ("piramides-gize", "Necrópole de Gizé", '"pyramids of Giza"'),
)


def _digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


@dataclass(frozen=True, slots=True)
class Request:
    id: str
    source_id: str
    topic_id: str
    term: str
    locale: str
    edition: str | None
    publisher_country: str | None
    url: str

    @property
    def request_sha256(self) -> str:
        return _digest(self.url.encode("ascii"))


@dataclass(frozen=True, slots=True)
class Plan:
    as_of: date
    start: date
    end: date
    requests: tuple[Request, ...]
    pilot_id: str = PILOT_ID

    def report(self) -> dict:
        result = {
            "pilot_id": self.pilot_id,
            "mode": "plan_only",
            "as_of_utc": self.as_of.isoformat(),
            "window_start": self.start.isoformat(),
            "window_end": self.end.isoformat(),
            "editorial_market": "BR",
            "editorial_locale": "pt-BR",
            "observed_audience_market": None,
            "max_attempts_total": MAX_TOTAL,
            "max_attempts_per_source": MAX_PER_SOURCE,
            "planned_requests": len(self.requests),
            "max_incremental_brl": 0,
            "live_requests": 0,
            "dispatch_enabled": False,
            "ranking_authorized": False,
            "requests": [{
                **asdict(request), "request_sha256": request.request_sha256,
                "live_status": "NOT_AUTHORIZED_BY_PILOT",
            } for request in self.requests],
        }
        if self.pilot_id == BIBLIOGRAPHIC_PILOT_ID:
            result["window_applies_to"] = [WIKI]
            result["second_source_signal"] = "bibliographic_candidates_not_demand"
        result["plan_sha256"] = _digest(json.dumps(
            result, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
        ).encode("ascii"))
        return result


def build_plan(as_of: date, *, second_source: str = GDELT) -> Plan:
    if type(as_of) is not date or as_of.toordinal() <= WINDOW_DAYS:
        raise ValueError("a valid UTC date with at least 14 prior days is required")
    if second_source not in (GDELT, CROSSREF):
        raise ValueError("unsupported explicit pilot source")
    start = as_of - timedelta(days=WINDOW_DAYS)
    end = as_of - timedelta(days=1)
    requests = []
    # Interleave providers without adding sources, pages, guesses or variants.
    for topic, article, query in TOPICS:
        requests.append(
            Request(f"wiki-{topic}", WIKI, topic, article, "pt", EDITION, None,
                    source_ingestion.build_wikimedia_url(EDITION, article, start, end)),
        )
        if second_source == GDELT:
            requests.append(
                Request(f"gdelt-{topic}", GDELT, topic, query, "en", None, "BR",
                        source_ingestion.build_gdelt_url(query, start, end, source_country="BR")),
            )
        else:
            term = BIBLIOGRAPHIC_TERMS[topic]
            requests.append(
                Request(f"crossref-{topic}", CROSSREF, topic, term, "en", None, None,
                        crossref_bibliography.build_url(term)),
            )
    pilot_id = BIBLIOGRAPHIC_PILOT_ID if second_source == CROSSREF else PILOT_ID
    return Plan(as_of, start, end, tuple(requests), pilot_id)


class ReplayBudget:
    """Book each fixture attempt before I/O; this is not a live quota grant."""

    def __init__(self) -> None:
        self._seen: set[str] = set()
        self._by_source = {WIKI: 0, GDELT: 0}

    def reserve(self, request: Request) -> None:
        if request.source_id not in self._by_source:
            raise ValueError("source is not in the pilot")
        if request.request_sha256 in self._seen:
            raise ValueError("duplicate request")
        if (len(self._seen) >= MAX_TOTAL
                or self._by_source[request.source_id] >= MAX_PER_SOURCE):
            raise ValueError("pilot attempt limit exceeded")
        self._seen.add(request.request_sha256)
        self._by_source[request.source_id] += 1

    @property
    def attempted(self) -> int:
        return len(self._seen)


def _read_fixture(directory: Path, request: Request) -> bytes:
    path = directory / (request.id + ".json")
    if path.is_symlink() or not path.is_file():
        raise OSError("fixture missing or not a regular file")
    with path.open("rb") as stream:
        payload = stream.read(MAX_FIXTURE_BYTES + 1)
    if len(payload) > MAX_FIXTURE_BYTES:
        raise ValueError("fixture exceeds byte limit")
    return payload


def replay(as_of: date, directory: Path) -> dict:
    """Process only canonical fixture filenames; never dispatch or persist."""
    plan = build_plan(as_of)
    captured = datetime.combine(plan.as_of, time.min, tzinfo=timezone.utc)
    budget = ReplayBudget()
    stopped: set[str] = set()
    results = []
    for request in plan.requests:
        row = {"id": request.id, "source_id": request.source_id,
               "request_sha256": request.request_sha256}
        if request.source_id in stopped:
            results.append({**row, "status": "SKIPPED_SOURCE_STOPPED"})
            continue
        budget.reserve(request)
        try:
            payload = _read_fixture(directory, request)
            if request.source_id == WIKI:
                _, audit = wikimedia_observations.convert(
                    payload, project=EDITION, article=request.term, start=plan.start,
                    end=plan.end, collected_at=captured,
                )
            else:
                _, audit = gdelt_observations.convert(
                    payload, request_url=request.url, locale=request.locale,
                    collected_at=captured,
                )
        except (OSError, ValueError) as exc:
            stopped.add(request.source_id)
            reason = "FIXTURE_UNAVAILABLE" if isinstance(exc, OSError) else "FIXTURE_INVALID"
            results.append({**row, "status": reason})
            continue
        missing_days = audit["missing_days"]
        results.append({
            **row,
            "status": "PARTIAL_COVERAGE" if missing_days else "PASS",
            "payload_sha256": audit["payload_sha256"],
            "bytes": len(payload),
            "expected_days": audit["expected_days"],
            "missing_days": missing_days,
            "observations": audit["observations"],
        })
    complete = all(row["status"] == "PASS" for row in results)
    return {
        **plan.report(),
        "mode": "offline_fixture_replay",
        "status": "PASS" if complete else "PARTIAL",
        "fixture_attempts": budget.attempted,
        "fixture_results": results,
        "source_homologated": False,
    }
