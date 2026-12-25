"""Offline country-top discovery: censored Wikimedia attention, not topic demand.

The source reports approximate view counts and provider ranks across projects.
No network, ranking authorization, new source grant or Observation promotion.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote

from .intelligence_registry import CanonicalTopicRegistry
from .registry_reporting import _pairs, _reject_constant
from .source_ingestion import SUPPORTED_TREND_GEOS
from .wikimedia_observations import PROJECT_LOCALES

SOURCE_ID = "wikimedia.country_top"
PILOT_ID = "wikimedia-country-discovery-v1"
DEFAULT_COUNTRIES = ("BR", "US")
MAX_COUNTRIES = 2
MAX_ROWS = 1000
# Offline parsing limit only: not an authorized live transport byte budget.
MAX_BYTES = 512 * 1024
MAX_RAW_TITLE = 1500
MIN_DAY = date(2021, 1, 1)
DAY_LAG = 2
PROJECT_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,62}(?:\.[a-z0-9][a-z0-9-]{0,62}){1,3}", re.ASCII)
EDITION_LOCALES = {**PROJECT_LOCALES, "ja.wikipedia": "ja"}
# Single-label projects seen in real BR responses on 2026-12-25; anything else still fails closed.
BARE_PROJECTS = frozenset({"mediawiki", "wikifunctions", "wikisource"})
ENDPOINT = "https://wikimedia.org/api/rest_v1/metrics/pageviews/top-per-country"
ACCESS = "all-access"


def _country(country: str) -> str:
    if not isinstance(country, str) or country not in SUPPORTED_TREND_GEOS:
        raise ValueError("unsupported pilot country")
    return country


def _day(day: date) -> date:
    if type(day) is not date or day < MIN_DAY:
        raise ValueError("invalid supported country-top day")
    return day


def _stamp(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("timezone-aware capture timestamp required")
    return value.astimezone(timezone.utc)


def _project(value: str) -> str:
    if isinstance(value, str) and value in BARE_PROJECTS:
        return value
    if not isinstance(value, str) or not PROJECT_RE.fullmatch(value):
        raise ValueError("invalid Wikimedia project")
    # A domain suffix is not a different project identity.
    normalized = value.removesuffix(".org")
    if not PROJECT_RE.fullmatch(normalized):
        raise ValueError("invalid normalized Wikimedia project")
    return normalized


def _title(value: str) -> str:
    if (not isinstance(value, str) or not 0 < len(value) <= MAX_RAW_TITLE
            or re.search(r"%(?![0-9A-Fa-f]{2})", value)):
        raise ValueError("invalid encoded article title")
    try:
        decoded = unquote(value, encoding="utf-8", errors="strict").replace("_", " ")
    except UnicodeError as exc:
        raise ValueError("invalid encoded article title") from exc
    if not decoded.strip() or len(decoded) > 500 or not decoded.isprintable():
        raise ValueError("invalid decoded article title")
    return decoded


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_url(country: str, day: date) -> str:
    _country(country)
    _day(day)
    return f"{ENDPOINT}/{country}/{ACCESS}/{day:%Y/%m/%d}"


def plan(as_of: date, countries=DEFAULT_COUNTRIES) -> dict:
    """One same-day query per country, at most two for the candidate pilot."""
    _day(as_of)
    if (not isinstance(countries, (list, tuple)) or not 1 <= len(countries) <= MAX_COUNTRIES
            or any(not isinstance(country, str) for country in countries)):
        raise ValueError("pilot requires one or two supported countries")
    for country in countries:
        _country(country)
    if len(set(countries)) != len(countries):
        raise ValueError("duplicate pilot countries")
    day = _day(as_of - timedelta(days=DAY_LAG))
    requests = []
    for country in countries:
        url = build_url(country, day)
        requests.append({
            "country": country, "day": day.isoformat(), "url": url,
            "request_sha256": _sha(url.encode("ascii")),
            "fixture": f"country-{country}-{day:%Y%m%d}.json",
        })
    body = {
        "schema_version": 1, "pilot_id": PILOT_ID, "source_id": SOURCE_ID,
        "mode": "offline_country_plan", "as_of_utc": as_of.isoformat(),
        "day": day.isoformat(), "planned_requests": len(requests),
        "single_provider_max_attempts": MAX_COUNTRIES,
        "max_rows_per_response": MAX_ROWS, "max_offline_bytes_per_response": MAX_BYTES,
        "max_incremental_brl": 0, "live_requests": 0, "live_authorized": False,
        "source_homologated": False, "ranking_authorized": False,
        "requests": requests,
    }
    return {**body, "plan_sha256": _sha(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode("ascii"))}


@dataclass(frozen=True)
class CountryArticle:
    project: str
    title_encoded: str
    title: str
    provider_rank: int
    views_ceil: int


@dataclass(frozen=True)
class CountrySnapshot:
    country: str
    day: date
    captured_at: datetime
    payload_sha256: str
    request_sha256: str
    articles: tuple[CountryArticle, ...]
    envelope_available: bool

    def report(self) -> dict:
        return {
            "schema_version": 1, "source_id": SOURCE_ID, "country": self.country,
            "day": self.day.isoformat(), "captured_at_claimed": self.captured_at.isoformat(),
            "payload_sha256": self.payload_sha256, "request_sha256": self.request_sha256,
            "coverage": "censored_top_list", "view_metric": "approximate_views_ceil",
            "status": "AVAILABLE" if self.articles else "NO_LIST_DATA_UNKNOWN",
            "envelope_available": self.envelope_available,
            "returned_articles": len(self.articles), "articles": [asdict(a) for a in self.articles],
            "source_homologated": False, "ranking_authorized": False,
        }


def convert(payload: bytes, *, country: str, day: date,
            captured_at: datetime) -> CountrySnapshot:
    """Strictly bind a local provider response to its claimed country/day."""
    url = build_url(country, day)
    stamp = _stamp(captured_at)
    if day >= stamp.date():
        raise ValueError("requested day must be completed before capture")
    if not isinstance(payload, bytes) or not 0 < len(payload) <= MAX_BYTES:
        raise ValueError("invalid or oversized country-top payload")
    try:
        doc = json.loads(payload.decode("utf-8"), object_pairs_hook=_pairs,
                         parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid country-top JSON") from exc
    if (not isinstance(doc, dict) or set(doc) != {"items"}
            or not isinstance(doc["items"], list) or len(doc["items"]) > 1):
        raise ValueError("unexpected country-top response")
    rows = []
    if doc["items"]:
        envelope = doc["items"][0]
        if (not isinstance(envelope, dict) or set(envelope) != {
                "country", "access", "year", "month", "day", "articles"}
                or envelope["country"] != country or envelope["access"] != ACCESS
                or (envelope["year"], envelope["month"], envelope["day"]) != (
                    f"{day:%Y}", f"{day:%m}", f"{day:%d}")
                or not isinstance(envelope["articles"], list)
                or len(envelope["articles"]) > MAX_ROWS):
            raise ValueError("response does not match requested country/day/access or bounds")
        seen_pages, seen_ranks = set(), {}
        for row in envelope["articles"]:
            if not isinstance(row, dict) or set(row) != {"article", "project", "rank", "views_ceil"}:
                raise ValueError("invalid country-top article record")
            title, project = _title(row["article"]), _project(row["project"])
            rank, views = row["rank"], row["views_ceil"]
            if (type(rank) is not int or not 1 <= rank <= MAX_ROWS or seen_ranks.get(rank, views) != views
                    or type(views) is not int or not 1000 < views <= 2**63 - 1
                    or (project, title) in seen_pages):
                raise ValueError("invalid, duplicate or privacy-threshold article value")
            seen_ranks[rank] = views  # the provider gives tied pages the same rank
            seen_pages.add((project, title))
            rows.append(CountryArticle(project, row["article"], title, rank, views))
    return CountrySnapshot(country, day, stamp, _sha(payload), _sha(url.encode("ascii")),
                           tuple(sorted(rows, key=lambda row: row.provider_rank)), bool(doc["items"]))


def page_membership(snapshot: CountrySnapshot, *, project: str, article: str) -> dict:
    """A page missing from a censored list has unknown views/rank, not zero."""
    project, title = _project(project), _title(article)
    for row in snapshot.articles:
        if (row.project, row.title) == (project, title):
            return {"status": "LISTED", "provider_rank": row.provider_rank,
                    "views_ceil": row.views_ceil}
    return {"status": "NOT_LISTED_UNKNOWN", "provider_rank": None, "views_ceil": None}


def match_topics(snapshot: CountrySnapshot, registry: CanonicalTopicRegistry) -> dict:
    """Exact curated alias matching by project edition, never country language."""
    matches = []
    counts = {"MATCHED": 0, "AMBIGUOUS": 0, "UNRESOLVED": 0, "UNSUPPORTED_EDITION": 0}
    for row in snapshot.articles:
        locale = EDITION_LOCALES.get(row.project)
        if locale is None:
            counts["UNSUPPORTED_EDITION"] += 1
            continue
        result = registry.resolve(row.title, locale)
        counts[result["status"]] += 1
        if result["status"] in ("MATCHED", "AMBIGUOUS"):
            matches.append({
                "project": row.project, "edition_alias_locale": locale,
                "title": row.title, "provider_rank": row.provider_rank,
                "views_ceil": row.views_ceil, "identity": result,
            })
    return {"country": snapshot.country, "day": snapshot.day.isoformat(),
            "counts": counts, "matches": matches,
            "method": "curated_exact_locale_alias_v1", "ranking_authorized": False}


def candidate_matrix(packet: dict, snapshots: dict[str, CountrySnapshot], *,
                     registry: CanonicalTopicRegistry | None = None,
                     registry_sha256: str | None = None) -> dict:
    """Compare exact page identities in the same-day lists, not editorial scores.

    Only validated snapshots from this local replay enter this read model.
    Unresolved pages are retained for later editorial screening. Never merge
    different language editions, count missing pages as zero, or sum views.
    """
    day = date.fromisoformat(packet["day"])
    countries, index, metadata = [], {}, []
    for request in packet["requests"]:
        country = request["country"]
        countries.append(country)
        snap = snapshots.get(country)
        if snap is None:
            metadata.append({"country": country, "status": "FIXTURE_UNAVAILABLE_OR_INVALID",
                             "payload_sha256": None, "request_sha256": request["request_sha256"],
                             "returned_articles": None})
            index[country] = {}
            continue
        if (snap.country != country or snap.day != day
                or snap.request_sha256 != request["request_sha256"]):
            raise ValueError("candidate matrix snapshot does not match plan")
        index[country] = {(row.project, row.title): row for row in snap.articles}
        metadata.append({"country": country, "status": "AVAILABLE" if snap.articles else "NO_LIST_DATA_UNKNOWN",
                         "payload_sha256": snap.payload_sha256, "request_sha256": snap.request_sha256,
                         "returned_articles": len(snap.articles)})
    pages = sorted({key for rows in index.values() for key in rows})
    candidates, counts = [], {k: 0 for k in ("MATCHED", "AMBIGUOUS", "UNRESOLVED",
                                             "UNSUPPORTED_EDITION", "REGISTRY_NOT_PROVIDED")}
    for project, title in pages:
        locale = EDITION_LOCALES.get(project)
        if locale is None:
            identity = {"status": "UNSUPPORTED_EDITION", "topic_id": None}
        elif registry is None:
            identity = {"status": "REGISTRY_NOT_PROVIDED", "topic_id": None}
        else:
            identity = registry.resolve(title, locale)
        counts[identity["status"]] += 1
        key = (project, title)
        evidence = []
        for country in countries:
            row = index[country].get(key)
            if row is None:
                evidence.append({"country": country,
                                 "status": "NOT_LISTED_UNKNOWN" if index[country] else "COUNTRY_LIST_UNAVAILABLE_UNKNOWN",
                                 "provider_rank": None, "views_ceil": None})
            else:
                evidence.append({"country": country, "status": "LISTED",
                                 "provider_rank": row.provider_rank, "views_ceil": row.views_ceil})
        candidates.append({"page_id": _sha(json.dumps(key, ensure_ascii=True, separators=(",", ":")).encode("ascii")),
                           "project": project, "title": title, "edition_alias_locale": locale,
                           "identity": identity, "editorial_state": "REVIEW_REQUIRED",
                           "country_evidence": evidence})
    return {"schema_version": 1, "day": day.isoformat(), "source_id": SOURCE_ID,
            "plan_sha256": packet["plan_sha256"], "registry_sha256": registry_sha256,
            "country_lists": metadata, "candidate_count": len(candidates), "identity_counts": counts,
            "candidates": candidates, "ordering": "project_then_title_not_ranked",
            "metric": "approximate_views_ceil", "coverage": "censored_top_list",
            "editorial_score_computed": False, "source_homologated": False,
            "ranking_authorized": False, "live_requests": 0}


def replay(as_of: date, countries, directory: Path, *, captured_at: datetime,
           registry: CanonicalTopicRegistry | None = None,
           registry_sha256: str | None = None, include_candidate_matrix: bool = False) -> dict:
    """Bounded local replay. Every requested country is reported independently."""
    packet = plan(as_of, countries)
    stamp = _stamp(captured_at)
    day = date.fromisoformat(packet["day"])
    if day >= stamp.date():
        raise ValueError("requested day must be completed before capture")
    results, snapshots = [], {}
    for request in packet["requests"]:
        path = directory / request["fixture"]
        try:
            if path.is_symlink() or not path.is_file():
                raise OSError("missing regular fixture")
            with path.open("rb") as stream:
                payload = stream.read(MAX_BYTES + 1)
            snap = convert(payload, country=request["country"], day=day, captured_at=stamp)
            result = snap.report()
            if registry is not None:
                result["topic_matching"] = match_topics(snap, registry)
                result["registry_sha256"] = registry_sha256
            snapshots[request["country"]] = snap
        except (OSError, ValueError):
            result = {
                "country": request["country"], "day": packet["day"],
                "request_sha256": request["request_sha256"],
                "status": "FIXTURE_UNAVAILABLE_OR_INVALID", "returned_articles": None,
                "rank": None, "views_ceil": None,
            }
        results.append(result)
    report = {
        **packet, "mode": "offline_country_replay", "results": results,
        "status": "PASS" if all(row["status"] == "AVAILABLE" for row in results) else "PARTIAL",
    }
    if include_candidate_matrix:
        report["candidate_matrix"] = candidate_matrix(packet, snapshots, registry=registry,
                                                      registry_sha256=registry_sha256)
    return report
