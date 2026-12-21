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
from .intelligence_registry import LOCALES, Observation
from .research_discovery import ResearchDiscoveryError, SafeWebFetcher
from .state import State

SOURCE_IDS = (
    "trends.rss",
    "alerts.rss",
    "gdelt.events",
    "wikimedia.pageviews",
)
# Preserve Biblr's established seven-market RSS baseline, including India.
DEFAULT_TREND_GEOS = trend_intelligence.DEFAULT_GEOS
TREND_LOCALES = {
    "BR": "pt-BR",
    "US": "en",
    "GB": "en",
    "CA": "en",
    "AU": "en",
    "IN": "en",
    "JP": "ja",
    "ES": "es",
    "MX": "es",
    "CN": "zh-CN",
    "RU": "ru",
}
SUPPORTED_TREND_GEOS = frozenset(TREND_LOCALES)
GDELT_SOURCE_COUNTRIES = {
    "BR": "brazil", "US": "unitedstates", "GB": "unitedkingdom",
    "CA": "canada", "AU": "australia", "IN": "india", "JP": "japan",
    "ES": "spain", "MX": "mexico", "CN": "china", "RU": "russia",
}
MAX_QUERIES = 5
MAX_WIKI_PAGES = 10
MAX_ALERT_FEEDS = 20
MAX_TREND_MARKETS = 32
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
    query TEXT NOT NULL,
    country TEXT NOT NULL,
    locale TEXT NOT NULL,
    metric TEXT NOT NULL,
    unit TEXT NOT NULL,
    window_start TEXT NOT NULL,
    window_end TEXT NOT NULL,
    collected_at TEXT NOT NULL,
    payload_sha256 TEXT NOT NULL,
    value REAL,
    coverage TEXT NOT NULL,
    series_id TEXT NOT NULL,
    granularity TEXT NOT NULL,
    details_json TEXT NOT NULL,
    UNIQUE(source_id,query,country,locale,metric,unit,window_start,window_end,series_id,granularity,payload_sha256)
);
CREATE INDEX IF NOT EXISTS idx_source_ingestion_observations_source_time
ON source_ingestion_observations(source_id, collected_at);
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


def _require_json_response(response, *, allowed_types=("application/json",)) -> bytes:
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


def build_gdelt_url(query: str, start: date, end: date, *, source_country: str | None = None) -> str:
    if not isinstance(query, str) or not query.strip() or len(query.strip()) > 500:
        raise SourceIngestionError("invalid GDELT query")
    if source_country is not None and source_country not in GDELT_SOURCE_COUNTRIES:
        raise SourceIngestionError("unsupported GDELT media-source country filter")
    effective_query = query.strip()
    if source_country is not None:
        effective_query = f"{effective_query} sourcecountry:{GDELT_SOURCE_COUNTRIES[source_country]}"
    if len(effective_query) > 500:
        raise SourceIngestionError("GDELT query including filters exceeds limit")
    if type(start) is not date or type(end) is not date or not 8 <= (end - start).days + 1 <= MAX_WINDOW_DAYS:
        raise SourceIngestionError("invalid GDELT date window")
    params = {
        "query": effective_query,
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


def _record_observations(state: State, rows: list[dict]) -> int:
    """Validate and persist the existing canonical Observation contract."""
    if len(rows) > 1000:
        raise SourceIngestionError("observation limit exceeded")
    inserted = 0
    with state.conn() as conn:
        conn.execute("BEGIN IMMEDIATE")
        for row in rows:
            required = {
                "source_id", "query", "country", "locale", "metric", "unit",
                "window_start", "window_end", "collected_at", "payload_sha256",
                "value", "coverage", "series_id", "granularity", "details",
            }
            if not isinstance(row, dict) or set(row) != required:
                raise SourceIngestionError("invalid canonical observation contract")
            try:
                observation = Observation(
                    source_id=row["source_id"],
                    query=row["query"],
                    country=row["country"],
                    locale=row["locale"],
                    metric=row["metric"],
                    unit=row["unit"],
                    window_start=date.fromisoformat(row["window_start"]),
                    window_end=date.fromisoformat(row["window_end"]),
                    collected_at=datetime.fromisoformat(row["collected_at"].replace("Z", "+00:00")),
                    payload_sha256=row["payload_sha256"],
                    value=row["value"],
                    coverage=row["coverage"],
                    series_id=row["series_id"],
                    granularity=row["granularity"],
                )
            except (ValueError, TypeError, KeyError) as exc:
                raise SourceIngestionError("invalid canonical observation") from exc
            if not isinstance(row["details"], dict):
                raise SourceIngestionError("observation details must be an object")
            identity = {
                "source_id": observation.source_id,
                "query": observation.query,
                "country": observation.country,
                "locale": observation.locale,
                "metric": observation.metric,
                "unit": observation.unit,
                "window_start": observation.window_start.isoformat(),
                "window_end": observation.window_end.isoformat(),
                "series_id": observation.series_id,
                "granularity": observation.granularity,
                "payload_sha256": observation.payload_sha256,
            }
            observation_id = _sha(json.dumps(identity, sort_keys=True, separators=(",", ":")))
            details_json = json.dumps(
                row["details"], ensure_ascii=False, sort_keys=True, separators=(",", ":")
            )
            cur = conn.execute(
                """INSERT OR IGNORE INTO source_ingestion_observations
                (observation_id,source_id,query,country,locale,metric,unit,window_start,window_end,
                 collected_at,payload_sha256,value,coverage,series_id,granularity,details_json)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    observation_id, observation.source_id, observation.query, observation.country,
                    observation.locale, observation.metric, observation.unit,
                    observation.window_start.isoformat(), observation.window_end.isoformat(),
                    observation.collected_at.astimezone(timezone.utc).isoformat(timespec="seconds"),
                    observation.payload_sha256, observation.value, observation.coverage,
                    observation.series_id, observation.granularity, details_json,
                ),
            )
            inserted += max(cur.rowcount, 0)
    return inserted


def _bundle_rows(body: dict, *, source_id: str, query_hash: str, detail: dict) -> list[dict]:
    result = []
    if not isinstance(body, dict) or body.get("schema_version") != 1:
        raise SourceIngestionError("unsupported canonical observation bundle")
    for item in body.get("observations", []):
        if not isinstance(item, dict) or item.get("source_id") != source_id:
            raise SourceIngestionError("provider observation source identity mismatch")
        fields = (
            "source_id", "query", "country", "locale", "metric", "unit",
            "window_start", "window_end", "collected_at", "payload_sha256",
            "value", "coverage", "series_id", "granularity",
        )
        if any(field not in item for field in fields):
            raise SourceIngestionError("provider observation is missing canonical fields")
        result.append({
            **{field: item[field] for field in fields},
            "details": {
                **detail,
                "source_native_series_id": item["series_id"],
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
    successes = {entry["geo"]: entry for entry in result["countries"]}
    markets = {}
    with state.conn() as conn:
        for geo in geos:
            capture = successes.get(geo)
            markets[geo] = {
                "country": geo, "collection_status": "OK" if capture else "FAILED",
                "items_reported": capture["items"] if capture else 0,
                "canonical_observations_matched": 0,
                "projection_status": "CURRENT_CAPTURE_NOT_PROJECTED" if capture else "NOT_RUN",
            }
            if capture is None:
                continue
            # The pointer can still refer to a different run in the same
            # second, or a newer capture. Only project this run's success.
            snapshot = conn.execute(
                """SELECT s.snapshot_id,s.geo,c.observed_at,s.payload_sha256,s.item_count
                   FROM trend_current c JOIN trend_snapshots s ON s.snapshot_id=c.snapshot_id
                   WHERE c.geo=? AND s.geo=? AND c.observed_at=? AND s.snapshot_id=?""",
                (geo, geo, trend_timestamp, capture["snapshot_id"]),
            ).fetchone()
            locale = TREND_LOCALES.get(geo)
            if snapshot is None or locale is None:
                continue
            items = conn.execute(
                """SELECT title,traffic_label,published_at,news_json,normalized_title
                   FROM trend_items WHERE snapshot_id=?""",
                (snapshot["snapshot_id"],),
            ).fetchall()
            if len(items) != snapshot["item_count"] or len(items) != capture["items"]:
                continue
            observed_day = date.fromisoformat(snapshot["observed_at"][:10]).isoformat()
            for item in items:
                news = json.loads(item["news_json"])
                rows.append({
                    "source_id": "trends.rss",
                    "query": item["title"],
                    "country": snapshot["geo"],
                    "locale": locale,
                    "metric": "trending_item_presence",
                    "unit": "presence",
                    "window_start": observed_day,
                    "window_end": observed_day,
                    "collected_at": snapshot["observed_at"],
                    "payload_sha256": snapshot["payload_sha256"],
                    "value": 1,
                    "coverage": "feed_items_only",
                    "series_id": f"google-trends-rss:{snapshot['geo']}",
                    "granularity": "snapshot",
                    "details": {
                        "title": item["title"],
                        "traffic_label": item["traffic_label"],
                        "published_at": item["published_at"],
                        "news_items": len(news),
                        "metric_semantics": "presence_only_not_search_volume",
                    },
                })
    inserted = _record_observations(state, rows) if rows else 0
    # Read back the exact country/day/payload. Same-day deduplication keeps
    # the earlier timestamp, so records_new=0 need not mean a failed write.
    with state.conn() as conn:
        for geo, market in markets.items():
            expected = [row for row in rows if row["country"] == geo]
            if not expected:
                continue
            first = expected[0]
            titles = {row["query"] for row in expected}
            stored = conn.execute(
                """SELECT query FROM source_ingestion_observations
                   WHERE source_id='trends.rss' AND country=? AND locale=?
                     AND window_start=? AND window_end=? AND payload_sha256=?
                     AND metric='trending_item_presence' AND unit='presence'
                     AND coverage='feed_items_only' AND series_id=?
                     AND granularity='snapshot' AND value=1 LIMIT ?""",
                (geo, first["locale"], first["window_start"], first["window_end"],
                 first["payload_sha256"], first["series_id"], len(titles) + 1),
            ).fetchall()
            matched = titles.intersection(row["query"] for row in stored)
            market["canonical_observations_matched"] = len(matched)
            if len(stored) == len(titles) == len(matched):
                market["projection_status"] = "CANONICAL_PERSISTENCE_MATCH"
            else:
                market["projection_status"] = "CANONICAL_PERSISTENCE_MISMATCH"
    projected = sum(m["projection_status"] == "CANONICAL_PERSISTENCE_MATCH"
                    for m in markets.values())
    status = "ok" if projected == len(geos) else "partial" if projected else "error"
    return {
        "status": status,
        "records_seen": len(rows),
        "records_new": inserted,
        "payload_sha256": _sha("|".join(sorted({r["payload_sha256"] for r in rows}))) if rows else None,
        "request_context_sha256": _sha("|".join(sorted(geos))),
        "metadata": {
            "markets_requested": len(geos),
            "markets_succeeded": len(result["countries"]),
            "markets_failed": len(result["errors"]),
            "items_reported": result["items"],
            "markets_with_curated_locale": len({row["country"] for row in rows}),
            "unsupported_locale_items_excluded": True,
            "markets_with_verified_projection": projected,
            "market_results": list(markets.values()),
            "verification": "LOCAL_CANONICAL_METADATA_ONLY",
            "source_homologated": False,
            "ranking_authorized": False,
        },
        "error_code": ("upstream_partial" if result["errors"] else
                       "canonical_projection_incomplete" if status != "ok" else None),
    }


def _collect_alerts(state: State, fetcher) -> dict:
    feeds = alert_intelligence.list_feeds(state)
    if len(feeds) > MAX_ALERT_FEEDS:
        return {
            "status": "error", "records_seen": 0, "records_new": 0,
            "payload_sha256": None, "request_context_sha256": None,
            "metadata": {"registered_feeds": len(feeds), "maximum_feeds_per_run": MAX_ALERT_FEEDS},
            "error_code": "feed_count_exceeds_run_limit",
        }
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


def _collect_gdelt(
    state: State, queries: list[str], locale: str, days: int, now: datetime,
    fetcher, source_country: str | None = None,
) -> dict:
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
        query_hash = _sha(f"{query.strip()}|source_country={source_country or 'ALL'}")
        query_hashes.append(query_hash)
        try:
            url = build_gdelt_url(query, start, end, source_country=source_country)
            response = fetcher.fetch(url)
            payload = _require_json_response(response, allowed_types=("application/json", "text/plain"))
            body, audit = gdelt_observations.convert(
                payload, request_url=url, locale=locale, collected_at=now,
            )
            rows = _bundle_rows(
                body, source_id="gdelt.events", query_hash=query_hash,
                detail={
                    "query_sha256": query_hash,
                    "source_metric_family": "media_coverage",
                    "media_source_country_filter": source_country,
                    "media_country_filter_semantics": "publisher_country_not_audience_country",
                },
            )
            seen += len(rows)
            new += _record_observations(state, rows) if rows else 0
            payload_hashes.append(audit["payload_sha256"])
        except (ValueError, OSError, ResearchDiscoveryError, sqlite3.Error):
            errors += 1
    return {
        "status": "partial" if errors and payload_hashes else "error" if errors else "ok",
        "records_seen": seen, "records_new": new,
        "payload_sha256": _sha("|".join(sorted(payload_hashes))) if payload_hashes else None,
        "request_context_sha256": _sha("|".join(sorted(query_hashes))),
        "metadata": {"queries_requested": len(queries[:MAX_QUERIES]), "queries_succeeded": len(payload_hashes),
                     "queries_failed": errors, "window_start": start.isoformat(), "window_end": end.isoformat(),
                     "media_source_country_filter": source_country},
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
            new += _record_observations(state, rows) if rows else 0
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


def collect(
    state: State, *, sources: list[str], geos: list[str] | None = None,
    gdelt_queries: list[str] | None = None, gdelt_locale: str = "en",
    gdelt_source_country: str | None = None,
    wiki_pages: list[dict] | None = None, window_days: int = 14,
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
    if gdelt_locale not in LOCALES:
        raise SourceIngestionError("unsupported GDELT locale")
    if gdelt_source_country is not None and gdelt_source_country not in GDELT_SOURCE_COUNTRIES:
        raise SourceIngestionError("unsupported GDELT media-source country filter")
    requested_geos = geos or DEFAULT_TREND_GEOS
    if (not isinstance(requested_geos, (list, tuple)) or not requested_geos
            or any(not isinstance(geo, str) or not geo.strip() for geo in requested_geos)):
        raise SourceIngestionError("geos must be a nonempty list of ISO country codes")
    if gdelt_queries is not None and not isinstance(gdelt_queries, (list, tuple)):
        raise SourceIngestionError("GDELT queries must be a list")
    if wiki_pages is not None and not isinstance(wiki_pages, (list, tuple)):
        raise SourceIngestionError("Wikimedia pages must be a list")
    geos = list(dict.fromkeys(geo.strip().upper() for geo in requested_geos))
    if len(geos) > MAX_TREND_MARKETS:
        raise SourceIngestionError("trend market limit exceeded")
    unsupported_geos = sorted(set(geos) - SUPPORTED_TREND_GEOS)
    if unsupported_geos:
        raise SourceIngestionError("selected Trends market has no curated locale mapping")
    gdelt_queries = list(gdelt_queries or [])
    wiki_pages = list(wiki_pages or [])
    if len(gdelt_queries) > MAX_QUERIES or len(wiki_pages) > MAX_WIKI_PAGES:
        raise SourceIngestionError("configured source query/page limit exceeded")
    if any(not isinstance(q, str) or not q.strip() for q in gdelt_queries):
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
                result = _collect_gdelt(
                    state, gdelt_queries, gdelt_locale, window_days, now, fetcher,
                    source_country=gdelt_source_country,
                )
            elif source_id == "wikimedia.pageviews":
                result = _collect_wikimedia(state, wiki_pages, window_days, now, fetcher)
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


def readiness(state: State, registry_path, *, as_of: date, limit: int = 500) -> dict:
    """Evaluate persisted observations through Biblr's existing Source/Topic registry."""
    if type(as_of) is not date:
        raise SourceIngestionError("as_of must be a date")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise SourceIngestionError("readiness limit must be between 1 and 500")
    from .registry_reporting import build_registry_readiness, load_registry_manifest

    initialize(state)
    manifest = load_registry_manifest(registry_path)
    with state.conn() as conn:
        rows = conn.execute(
            """SELECT source_id,query,country,locale,metric,unit,window_start,window_end,
                      collected_at,payload_sha256,value,coverage,series_id,granularity
               FROM source_ingestion_observations
               ORDER BY collected_at DESC,observation_id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    observations = []
    for row in rows:
        observations.append(Observation(
            source_id=row["source_id"],
            query=row["query"],
            country=row["country"],
            locale=row["locale"],
            metric=row["metric"],
            unit=row["unit"],
            window_start=date.fromisoformat(row["window_start"]),
            window_end=date.fromisoformat(row["window_end"]),
            collected_at=datetime.fromisoformat(row["collected_at"]),
            payload_sha256=row["payload_sha256"],
            value=row["value"],
            coverage=row["coverage"],
            series_id=row["series_id"],
            granularity=row["granularity"],
        ))
    canonical = [
        {
            "source_id": item.source_id, "query": item.query, "country": item.country,
            "locale": item.locale, "metric": item.metric, "unit": item.unit,
            "window_start": item.window_start.isoformat(), "window_end": item.window_end.isoformat(),
            "collected_at": item.collected_at.isoformat(), "payload_sha256": item.payload_sha256,
            "value": item.value, "coverage": item.coverage, "series_id": item.series_id,
            "granularity": item.granularity,
        }
        for item in observations
    ]
    observations_sha256 = _sha(json.dumps(canonical, sort_keys=True, separators=(",", ":")))
    report = build_registry_readiness(
        manifest, observations, observations_sha256=observations_sha256, as_of=as_of,
    )
    report["observations_read_from_sqlite"] = len(observations)
    report["source_ingestion_is_not_source_homologation"] = True
    return report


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
