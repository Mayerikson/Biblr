"""Provider-neutral, bounded, read-only collection for public intelligence sources.

Network collection is opt-in per invocation. Every source fails independently;
raw provider metrics remain distinct and unverified until a separate review.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import re
import sqlite3
import uuid
from urllib.parse import quote, urlencode

from . import alert_intelligence, gdelt_observations, trend_intelligence, wikimedia_observations
from .intelligence_registry import LOCALES
from .research_discovery import ResearchDiscoveryError, SafeWebFetcher
from .state import State

SOURCE_IDS = (
    "trends.rss",
    "alerts.rss",
    "gdelt.events",
    "wikimedia.pageviews",
    "github.repositories",
)
DEFAULT_TREND_GEOS = ("BR", "US", "GB", "ES")
TREND_LOCALES = {
    "BR": "pt-BR",
    "US": "en",
    "GB": "en",
    "CA": "en",
    "AU": "en",
    "IN": "en",
    "ES": "es",
    "MX": "es",
    "CN": "zh-CN",
    "RU": "ru",
}
MAX_QUERIES = 5
MAX_WIKI_PAGES = 10
MAX_GITHUB_RESULTS = 30
MAX_WINDOW_DAYS = 90
MAX_JSON_BYTES = 2 * 1024 * 1024

SCHEMA = """
CREATE TABLE IF NOT EXISTS source_ingestion_runs (
    run_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('ok','partial','error','skipped')),
    records_seen INTEGER NOT NULL CHECK(records_seen >= 0),
    records_new INTEGER NOT NULL CHECK(records_new >= 0),
    payload_sha256 TEXT,
    request_context_sha256 TEXT,
    error_code TEXT,
    metadata_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_source_ingestion_runs_source_time
ON source_ingestion_runs(source_id, completed_at);
CREATE TABLE IF NOT EXISTS source_ingestion_observations (
    observation_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    record_key TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    country TEXT NOT NULL,
    locale TEXT NOT NULL,
    metric TEXT NOT NULL,
    unit TEXT NOT NULL,
    value REAL,
    coverage TEXT NOT NULL,
    series_id TEXT NOT NULL,
    payload_sha256 TEXT NOT NULL,
    details_json TEXT NOT NULL,
    UNIQUE(source_id, record_key, payload_sha256)
);
CREATE INDEX IF NOT EXISTS idx_source_ingestion_observations_source_time
ON source_ingestion_observations(source_id, observed_at);
CREATE TRIGGER IF NOT EXISTS source_ingestion_runs_immutable_update
BEFORE UPDATE ON source_ingestion_runs
BEGIN SELECT RAISE(ABORT, 'source ingestion runs are append-only'); END;
CREATE TRIGGER IF NOT EXISTS source_ingestion_runs_immutable_delete
BEFORE DELETE ON source_ingestion_runs
BEGIN SELECT RAISE(ABORT, 'source ingestion runs are append-only'); END;
CREATE TRIGGER IF NOT EXISTS source_ingestion_observations_immutable_update
BEFORE UPDATE ON source_ingestion_observations
BEGIN SELECT RAISE(ABORT, 'source ingestion observations are append-only'); END;
CREATE TRIGGER IF NOT EXISTS source_ingestion_observations_immutable_delete
BEFORE DELETE ON source_ingestion_observations
BEGIN SELECT RAISE(ABORT, 'source ingestion observations are append-only'); END;
"""


class SourceIngestionError(ValueError):
    """Invalid source configuration or provider payload."""


def _stamp(value: datetime | None = None) -> str:
    value = value or datetime.now(timezone.utc)
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise SourceIngestionError("timezone-aware timestamp required")
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha(value: bytes | str) -> str:
    raw = value.encode("utf-8") if isinstance(value, str) else value
    return hashlib.sha256(raw).hexdigest()


def initialize(state: State) -> None:
    with state.conn() as conn:
        conn.executescript(SCHEMA)


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("non-finite JSON number")


def _load_json(payload: bytes) -> dict:
    if not isinstance(payload, bytes) or not 0 < len(payload) <= MAX_JSON_BYTES:
        raise SourceIngestionError("invalid JSON payload size")
    try:
        value = json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=_unique_pairs,
            parse_constant=_reject_constant,
        )
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise SourceIngestionError("invalid JSON payload") from exc
    if not isinstance(value, dict):
        raise SourceIngestionError("JSON root must be an object")
    return value


def _require_json_response(response, *, allowed_types=("application/json", "application/vnd.github+json")) -> bytes:
    if response.content_type.lower() not in allowed_types:
        raise SourceIngestionError("provider returned an unsupported content type")
    return response.data


def _date_window(days: int, now: datetime) -> tuple[date, date]:
    if isinstance(days, bool) or not isinstance(days, int) or not 8 <= days <= MAX_WINDOW_DAYS:
        raise SourceIngestionError("window must contain 8 to 90 completed UTC days")
    if not isinstance(now, datetime) or now.utcoffset() is None:
        raise SourceIngestionError("timezone-aware timestamp required")
    end = now.astimezone(timezone.utc).date() - timedelta(days=1)
    return end - timedelta(days=days - 1), end


def build_gdelt_url(query: str, start: date, end: date) -> str:
    if not isinstance(query, str) or not query.strip() or len(query.strip()) > 500:
        raise SourceIngestionError("invalid GDELT query")
    if type(start) is not date or type(end) is not date or not 8 <= (end - start).days + 1 <= MAX_WINDOW_DAYS:
        raise SourceIngestionError("invalid GDELT date window")
    params = {
        "query": query.strip(),
        "mode": "timelinevolraw",
        "format": "json",
        "startdatetime": start.strftime("%Y%m%d") + "000000",
        "enddatetime": end.strftime("%Y%m%d") + "235959",
        "timelinesmooth": "0",
    }
    return "https://api.gdeltproject.org/api/v2/doc/doc?" + urlencode(params)


def build_wikimedia_url(project: str, article: str, start: date, end: date) -> str:
    if project not in wikimedia_observations.PROJECT_LOCALES:
        raise SourceIngestionError("unsupported Wikimedia project")
    if not isinstance(article, str) or not article.strip() or len(article.strip()) > 500:
        raise SourceIngestionError("invalid Wikimedia article")
    if type(start) is not date or type(end) is not date or end < start:
        raise SourceIngestionError("invalid Wikimedia date window")
    if (end - start).days + 1 > MAX_WINDOW_DAYS:
        raise SourceIngestionError("Wikimedia date window exceeds limit")
    title = article.strip().replace(" ", "_")
    encoded = quote(title, safe="")
    return (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"{project}.org/all-access/user/{encoded}/daily/"
        f"{start:%Y%m%d}/{end:%Y%m%d}"
    )


def build_github_search_url(query: str, per_page: int = 20) -> str:
    if not isinstance(query, str) or not query.strip() or len(query.strip()) > 256:
        raise SourceIngestionError("invalid GitHub repository query")
    if isinstance(per_page, bool) or not isinstance(per_page, int) or not 1 <= per_page <= MAX_GITHUB_RESULTS:
        raise SourceIngestionError("GitHub result limit must be between 1 and 30")
    params = {"q": query.strip(), "sort": "updated", "order": "desc", "per_page": str(per_page)}
    return "https://api.github.com/search/repositories?" + urlencode(params)


def _record_observations(state: State, source_id: str, rows: list[dict]) -> int:
    if len(rows) > 1000:
        raise SourceIngestionError("observation limit exceeded")
    inserted = 0
    with state.conn() as conn:
        conn.execute("BEGIN IMMEDIATE")
        for row in rows:
            required = {
                "record_key", "observed_at", "country", "locale", "metric", "unit",
                "value", "coverage", "series_id", "payload_sha256", "details",
            }
            if not isinstance(row, dict) or set(row) != required:
                raise SourceIngestionError("invalid normalized observation contract")
            if row["country"] != "ZZ" and not re.fullmatch(r"[A-Z]{2}", row["country"]):
                raise SourceIngestionError("invalid observation country")
            if row["locale"] not in LOCALES:
                raise SourceIngestionError("unsupported observation locale")
            if not re.fullmatch(r"[0-9a-f]{64}", row["payload_sha256"]):
                raise SourceIngestionError("invalid observation payload digest")
            observation_id = _sha(f"{source_id}\0{row['record_key']}\0{row['payload_sha256']}")
            details_json = json.dumps(row["details"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            cur = conn.execute(
                """INSERT OR IGNORE INTO source_ingestion_observations
                (observation_id,source_id,record_key,observed_at,country,locale,metric,unit,value,
                 coverage,series_id,payload_sha256,details_json)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    observation_id, source_id, row["record_key"], row["observed_at"],
                    row["country"], row["locale"], row["metric"], row["unit"], row["value"],
                    row["coverage"], row["series_id"], row["payload_sha256"], details_json,
                ),
            )
            inserted += max(cur.rowcount, 0)
    return inserted


def _bundle_rows(body: dict, *, source_id: str, query_hash: str, detail: dict) -> list[dict]:
    result = []
    for item in body.get("observations", []):
        metric = item["metric"]
        start = item["window_start"]
        end = item["window_end"]
        series = item["series_id"]
        key = _sha(f"{query_hash}|{series}|{metric}|{start}|{end}")
        result.append({
            "record_key": key,
            "observed_at": item["collected_at"],
            "country": item["country"],
            "locale": item["locale"],
            "metric": metric,
            "unit": item["unit"],
            "value": item["value"],
            "coverage": item["coverage"],
            "series_id": series,
            "payload_sha256": item["payload_sha256"],
            "details": {
                **detail,
                "window_start": start,
                "window_end": end,
                "granularity": item["granularity"],
            },
        })
    return result


def _record_run(
    state: State, *, source_id: str, started_at: str, completed_at: str,
    status: str, records_seen: int, records_new: int, payload_sha256: str | None,
    request_context_sha256: str | None, error_code: str | None, metadata: dict,
) -> None:
    run_id = uuid.uuid4().hex
    with state.conn() as conn:
        conn.execute(
            """INSERT INTO source_ingestion_runs
            VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                run_id, source_id, started_at, completed_at, status, records_seen,
                records_new, payload_sha256, request_context_sha256, error_code,
                json.dumps(metadata, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
            ),
        )


def _collect_trends(state: State, geos: list[str], now: datetime, trend_fetcher=None) -> dict:
    trend_timestamp = now.astimezone(timezone.utc).isoformat(timespec="seconds")
    kwargs = {"geos": geos, "fetched_at": trend_timestamp}
    if trend_fetcher is not None:
        kwargs["fetcher"] = trend_fetcher
    result = trend_intelligence.collect(state, **kwargs)
    rows = []
    with state.conn() as conn:
        current = conn.execute(
            """SELECT s.snapshot_id,s.geo,c.observed_at,s.payload_sha256
               FROM trend_current c JOIN trend_snapshots s ON s.snapshot_id=c.snapshot_id
               WHERE c.observed_at=? AND s.geo IN ({})""".format(",".join("?" for _ in geos)),
            (trend_timestamp, *geos),
        ).fetchall() if geos else []
        for snapshot in current:
            locale = TREND_LOCALES.get(snapshot["geo"])
            if locale is None:
                continue
            items = conn.execute(
                """SELECT title,traffic_label,published_at,news_json,normalized_title
                   FROM trend_items WHERE snapshot_id=?""",
                (snapshot["snapshot_id"],),
            ).fetchall()
            for item in items:
                news = json.loads(item["news_json"])
                rows.append({
                    "record_key": _sha(f"{snapshot['geo']}|{item['normalized_title']}"),
                    "observed_at": snapshot["observed_at"],
                    "country": snapshot["geo"],
                    "locale": locale,
                    "metric": "trending_item_presence",
                    "unit": "presence",
                    "value": 1,
                    "coverage": "unknown",
                    "series_id": f"google-trends-rss:{snapshot['geo']}",
                    "payload_sha256": snapshot["payload_sha256"],
                    "details": {
                        "title": item["title"],
                        "traffic_label": item["traffic_label"],
                        "published_at": item["published_at"],
                        "news_items": len(news),
                    },
                })
    inserted = _record_observations(state, "trends.rss", rows) if rows else 0
    return {
        "status": result["status"],
        "records_seen": len(rows),
        "records_new": inserted,
        "payload_sha256": _sha("|".join(sorted({r["payload_sha256"] for r in rows}))) if rows else None,
        "request_context_sha256": _sha("|".join(sorted(geos))),
        "metadata": {
            "markets_requested": len(geos),
            "markets_succeeded": len(result["countries"]),
            "markets_failed": len(result["errors"]),
            "items_reported": result["items"],
            "unsupported_locale_items_excluded": True,
        },
        "error_code": "upstream_partial" if result["errors"] else None,
    }


def _collect_alerts(state: State, fetcher) -> dict:
    feeds = alert_intelligence.list_feeds(state)
    if not feeds:
        return {
            "status": "skipped", "records_seen": 0, "records_new": 0,
            "payload_sha256": None, "request_context_sha256": None,
            "metadata": {"registered_feeds": 0}, "error_code": None,
        }
    results = [
        alert_intelligence.collect_feed(state, feed["feed_id"], fetcher=fetcher)
        for feed in feeds
    ]
    good = [row for row in results if row["status"] == "ok"]
    errors = [row for row in results if row["status"] != "ok"]
    return {
        "status": "partial" if good and errors else "error" if errors else "ok",
        "records_seen": sum(row["entries_seen"] for row in good),
        "records_new": sum(row["entries_new"] for row in good),
        "payload_sha256": _sha("|".join(sorted(row["payload_sha256"] for row in good if row.get("payload_sha256")))) if good else None,
        "request_context_sha256": _sha("|".join(sorted(row["feed_id"] for row in feeds))),
        "metadata": {
            "registered_feeds": len(feeds),
            "feeds_succeeded": len(good),
            "feeds_failed": len(errors),
            "feed_ids": sorted(row["feed_id"] for row in feeds),
        },
        "error_code": "feed_collection_failed" if errors else None,
    }


def _collect_gdelt(state: State, queries: list[str], locale: str, days: int, now: datetime, fetcher) -> dict:
    if not queries:
        return {
            "status": "skipped", "records_seen": 0, "records_new": 0,
            "payload_sha256": None, "request_context_sha256": None,
            "metadata": {"reason": "gdelt_queries_not_configured"}, "error_code": None,
        }
    start, end = _date_window(days, now)
    seen = new = 0
    payload_hashes, query_hashes, errors = [], [], 0
    for query in queries[:MAX_QUERIES]:
        query_hash = _sha(query.strip())
        query_hashes.append(query_hash)
        try:
            url = build_gdelt_url(query, start, end)
            response = fetcher.fetch(url)
            payload = _require_json_response(response, allowed_types=("application/json", "text/plain"))
            body, audit = gdelt_observations.convert(
                payload, request_url=url, locale=locale, collected_at=now,
            )
            rows = _bundle_rows(
                body, source_id="gdelt.events", query_hash=query_hash,
                detail={"query_sha256": query_hash, "source_metric_family": "media_coverage"},
            )
            seen += len(rows)
            new += _record_observations(state, "gdelt.events", rows) if rows else 0
            payload_hashes.append(audit["payload_sha256"])
        except (ValueError, OSError, ResearchDiscoveryError, sqlite3.Error):
            errors += 1
    return {
        "status": "partial" if errors and payload_hashes else "error" if errors else "ok",
        "records_seen": seen, "records_new": new,
        "payload_sha256": _sha("|".join(sorted(payload_hashes))) if payload_hashes else None,
        "request_context_sha256": _sha("|".join(sorted(query_hashes))),
        "metadata": {"queries_requested": len(queries[:MAX_QUERIES]), "queries_succeeded": len(payload_hashes),
                     "queries_failed": errors, "window_start": start.isoformat(), "window_end": end.isoformat()},
        "error_code": "provider_query_failed" if errors else None,
    }


def _collect_wikimedia(state: State, pages: list[dict], days: int, now: datetime, fetcher) -> dict:
    if not pages:
        return {
            "status": "skipped", "records_seen": 0, "records_new": 0,
            "payload_sha256": None, "request_context_sha256": None,
            "metadata": {"reason": "wikimedia_pages_not_configured"}, "error_code": None,
        }
    start, end = _date_window(days, now)
    seen = new = 0
    payload_hashes, page_hashes, errors = [], [], 0
    for page in pages[:MAX_WIKI_PAGES]:
        if not isinstance(page, dict) or set(page) != {"project", "article"}:
            errors += 1
            continue
        project, article = page["project"], page["article"]
        page_hash = _sha(f"{project}|{article}")
        page_hashes.append(page_hash)
        try:
            url = build_wikimedia_url(project, article, start, end)
            response = fetcher.fetch(url)
            payload = _require_json_response(response)
            body, audit = wikimedia_observations.convert(
                payload, project=project, article=article, start=start, end=end, collected_at=now,
            )
            rows = _bundle_rows(
                body, source_id="wikimedia.pageviews", query_hash=page_hash,
                detail={"page_sha256": page_hash, "edition": project, "metric_family": "page_attention"},
            )
            seen += len(rows)
            new += _record_observations(state, "wikimedia.pageviews", rows) if rows else 0
            payload_hashes.append(audit["payload_sha256"])
        except (ValueError, OSError, ResearchDiscoveryError, sqlite3.Error):
            errors += 1
    return {
        "status": "partial" if errors and payload_hashes else "error" if errors else "ok",
        "records_seen": seen, "records_new": new,
        "payload_sha256": _sha("|".join(sorted(payload_hashes))) if payload_hashes else None,
        "request_context_sha256": _sha("|".join(sorted(page_hashes))),
        "metadata": {"pages_requested": len(pages[:MAX_WIKI_PAGES]), "pages_succeeded": len(payload_hashes),
                     "pages_failed": errors, "window_start": start.isoformat(), "window_end": end.isoformat()},
        "error_code": "provider_page_failed" if errors else None,
    }


def _github_rows(payload: bytes, query: str, locale: str, collected_at: datetime) -> tuple[list[dict], dict]:
    doc = _load_json(payload)
    total = doc.get("total_count")
    incomplete = doc.get("incomplete_results")
    items = doc.get("items")
    if type(total) is not int or total < 0 or type(incomplete) is not bool or not isinstance(items, list):
        raise SourceIngestionError("invalid GitHub search response")
    if len(items) > MAX_GITHUB_RESULTS:
        raise SourceIngestionError("GitHub response exceeds result limit")
    digest = _sha(payload)
    query_hash = _sha(query.strip())
    stamp = _stamp(collected_at)
    rows = []
    seen = set()
    for rank, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise SourceIngestionError("invalid GitHub repository item")
        full_name = item.get("full_name")
        html_url = item.get("html_url")
        if not isinstance(full_name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}", full_name):
            raise SourceIngestionError("invalid GitHub repository identity")
        if full_name.casefold() in seen:
            raise SourceIngestionError("duplicate GitHub repository identity")
        seen.add(full_name.casefold())
        if not isinstance(html_url, str) or html_url != f"https://github.com/{full_name}":
            raise SourceIngestionError("unexpected GitHub repository URL")
        stars, forks = item.get("stargazers_count"), item.get("forks_count")
        archived = item.get("archived")
        if type(stars) is not int or stars < 0 or type(forks) is not int or forks < 0 or type(archived) is not bool:
            raise SourceIngestionError("invalid GitHub repository counters")
        for key in ("created_at", "updated_at"):
            raw = item.get(key)
            if not isinstance(raw, str):
                raise SourceIngestionError("missing GitHub repository timestamp")
            try:
                parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError as exc:
                raise SourceIngestionError("invalid GitHub repository timestamp") from exc
            if parsed.utcoffset() is None:
                raise SourceIngestionError("timezone missing from GitHub timestamp")
        pushed = item.get("pushed_at")
        if pushed is not None:
            if not isinstance(pushed, str):
                raise SourceIngestionError("invalid GitHub pushed_at")
            try:
                parsed = datetime.fromisoformat(pushed.replace("Z", "+00:00"))
            except ValueError as exc:
                raise SourceIngestionError("invalid GitHub pushed_at") from exc
            if parsed.utcoffset() is None:
                raise SourceIngestionError("timezone missing from GitHub pushed_at")
        language = item.get("language")
        if language is not None and not isinstance(language, str):
            raise SourceIngestionError("invalid GitHub repository language")
        license_data = item.get("license")
        license_key = license_data.get("spdx_id") if isinstance(license_data, dict) else None
        if license_key is not None and not isinstance(license_key, str):
            raise SourceIngestionError("invalid GitHub repository license metadata")
        branch = item.get("default_branch")
        if not isinstance(branch, str) or not branch:
            raise SourceIngestionError("invalid GitHub default branch")
        rows.append({
            "record_key": full_name.casefold(),
            "observed_at": stamp,
            "country": "ZZ",
            "locale": locale,
            "metric": "repository_stars_snapshot",
            "unit": "stars",
            "value": stars,
            "coverage": "search_result",
            "series_id": f"github-repository-search:{query_hash}",
            "payload_sha256": digest,
            "details": {
                "full_name": full_name,
                "html_url": html_url,
                "search_rank": rank,
                "forks_count": forks,
                "created_at": item["created_at"],
                "updated_at": item["updated_at"],
                "pushed_at": pushed,
                "language": language,
                "license_spdx_id": license_key,
                "archived": archived,
                "default_branch": branch,
            },
        })
    return rows, {"total_count": total, "incomplete_results": incomplete, "payload_sha256": digest,
                  "query_sha256": query_hash}


def _collect_github(state: State, queries: list[str], locale: str, per_page: int, now: datetime, fetcher) -> dict:
    if not queries:
        return {
            "status": "skipped", "records_seen": 0, "records_new": 0,
            "payload_sha256": None, "request_context_sha256": None,
            "metadata": {"reason": "github_queries_not_configured"}, "error_code": None,
        }
    seen = new = 0
    payload_hashes, query_hashes, errors, incomplete = [], [], 0, 0
    for query in queries[:MAX_QUERIES]:
        query_hashes.append(_sha(query.strip()))
        try:
            url = build_github_search_url(query, per_page=per_page)
            response = fetcher.fetch(url)
            payload = _require_json_response(response)
            rows, audit = _github_rows(payload, query, locale, now)
            seen += len(rows)
            new += _record_observations(state, "github.repositories", rows) if rows else 0
            payload_hashes.append(audit["payload_sha256"])
            incomplete += int(audit["incomplete_results"])
        except (ValueError, OSError, ResearchDiscoveryError, sqlite3.Error):
            errors += 1
    status = "partial" if (errors or incomplete) and payload_hashes else "error" if errors and not payload_hashes else "ok"
    return {
        "status": status, "records_seen": seen, "records_new": new,
        "payload_sha256": _sha("|".join(sorted(payload_hashes))) if payload_hashes else None,
        "request_context_sha256": _sha("|".join(sorted(query_hashes))),
        "metadata": {"queries_requested": len(queries[:MAX_QUERIES]), "queries_succeeded": len(payload_hashes),
                     "queries_failed": errors, "incomplete_searches": incomplete},
        "error_code": "github_search_incomplete_or_failed" if errors or incomplete else None,
    }


def collect(
    state: State, *, sources: list[str], geos: list[str] | None = None,
    gdelt_queries: list[str] | None = None, gdelt_locale: str = "en",
    wiki_pages: list[dict] | None = None, github_queries: list[str] | None = None,
    github_locale: str = "en", github_limit: int = 20, window_days: int = 14,
    network_authorized: bool = False, fetcher=None, trend_fetcher=None,
    now: datetime | None = None,
) -> dict:
    """Run selected read-only collectors; explicit per-run network confirmation is mandatory."""
    if network_authorized is not True:
        raise SourceIngestionError("network collection requires explicit per-run confirmation")
    if (not isinstance(sources, list) or not sources
            or any(not isinstance(source, str) for source in sources)
            or len(set(sources)) != len(sources)):
        raise SourceIngestionError("select one or more unique source IDs")
    unknown = set(sources) - set(SOURCE_IDS)
    if unknown:
        raise SourceIngestionError("unsupported source ID")
    if gdelt_locale not in LOCALES or github_locale not in LOCALES:
        raise SourceIngestionError("unsupported locale")
    if isinstance(github_limit, bool) or not isinstance(github_limit, int) or not 1 <= github_limit <= MAX_GITHUB_RESULTS:
        raise SourceIngestionError("invalid GitHub result limit")
    geos = list(dict.fromkeys(geos or DEFAULT_TREND_GEOS))
    gdelt_queries = list(gdelt_queries or [])
    github_queries = list(github_queries or [])
    wiki_pages = list(wiki_pages or [])
    if len(gdelt_queries) > MAX_QUERIES or len(github_queries) > MAX_QUERIES or len(wiki_pages) > MAX_WIKI_PAGES:
        raise SourceIngestionError("configured source query/page limit exceeded")
    if any(not isinstance(q, str) or not q.strip() for q in gdelt_queries + github_queries):
        raise SourceIngestionError("queries must be nonempty text")
    if any(not isinstance(page, dict) or set(page) != {"project", "article"}
           or not isinstance(page["project"], str) or not isinstance(page["article"], str)
           for page in wiki_pages):
        raise SourceIngestionError("Wikimedia pages must contain project and article text")
    now = now or datetime.now(timezone.utc)
    started_at = _stamp(now)
    fetcher = fetcher or SafeWebFetcher(timeout=15, max_bytes=MAX_JSON_BYTES)
    initialize(state)
    results = []
    for source_id in sources:
        source_started = _stamp(datetime.now(timezone.utc))
        try:
            if source_id == "trends.rss":
                result = _collect_trends(state, geos, now, trend_fetcher=trend_fetcher)
            elif source_id == "alerts.rss":
                result = _collect_alerts(state, fetcher)
            elif source_id == "gdelt.events":
                result = _collect_gdelt(state, gdelt_queries, gdelt_locale, window_days, now, fetcher)
            elif source_id == "wikimedia.pageviews":
                result = _collect_wikimedia(state, wiki_pages, window_days, now, fetcher)
            elif source_id == "github.repositories":
                result = _collect_github(state, github_queries, github_locale, github_limit, now, fetcher)
            else:
                raise SourceIngestionError("unsupported source ID")
        except (ValueError, OSError, sqlite3.Error, ResearchDiscoveryError) as exc:
            result = {
                "status": "error", "records_seen": 0, "records_new": 0,
                "payload_sha256": None, "request_context_sha256": None,
                "metadata": {}, "error_code": type(exc).__name__,
            }
        completed_at = _stamp(datetime.now(timezone.utc))
        _record_run(
            state, source_id=source_id, started_at=source_started, completed_at=completed_at,
            status=result["status"], records_seen=result["records_seen"], records_new=result["records_new"],
            payload_sha256=result["payload_sha256"], request_context_sha256=result["request_context_sha256"],
            error_code=result["error_code"], metadata=result["metadata"],
        )
        results.append({"source_id": source_id, **result, "started_at": source_started, "completed_at": completed_at})
    statuses = [row["status"] for row in results]
    overall = (
        "partial" if "partial" in statuses or ("error" in statuses and len(set(statuses)) > 1)
        or ("ok" in statuses and "skipped" in statuses)
        else "error" if statuses and all(value == "error" for value in statuses)
        else "skipped" if statuses and all(value == "skipped" for value in statuses)
        else "error" if "error" in statuses else "ok"
    )
    return {"status": overall, "started_at": started_at, "sources": results}


def status(state: State, *, limit: int = 30) -> dict:
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise SourceIngestionError("status limit must be between 1 and 100")
    initialize(state)
    with state.conn() as conn:
        runs = conn.execute(
            """SELECT run_id,source_id,started_at,completed_at,status,records_seen,records_new,
                      payload_sha256,request_context_sha256,error_code,metadata_json
               FROM source_ingestion_runs ORDER BY completed_at DESC,run_id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM source_ingestion_observations").fetchone()[0]
    return {
        "runs": [
            {**dict(row), "metadata": json.loads(row["metadata_json"])}
            for row in runs
        ],
        "observations_total": total,
        "source_ids": list(SOURCE_IDS),
    }
