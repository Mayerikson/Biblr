import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from vbp import alert_intelligence
from vbp.research_discovery import FetchResult, ResearchDiscoveryError
from vbp.source_ingestion import (
    DEFAULT_TREND_GEOS,
    TREND_LOCALES,
    SourceIngestionError,
    build_gdelt_url,
    build_wikimedia_url,
    collect,
    readiness,
    status,
)
from vbp.state import State


NOW = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
GDELT = {
    "timeline": [{
        "series": "Article Count",
        "data": [{"date": "20261218T000000Z", "value": 5, "norm": 100}],
    }]
}
WIKIMEDIA = {
    "items": [{
        "project": "pt.wikipedia.org",
        "article": "Rute",
        "granularity": "daily",
        "timestamp": "2026121800",
        "access": "all-access",
        "agent": "user",
        "views": 123,
    }]
}


class FakeFetcher:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def fetch(self, url):
        self.calls.append(url)
        for marker, response in self.routes:
            if marker in url:
                if isinstance(response, Exception):
                    raise response
                data, content_type = response
                return FetchResult(url=url, content_type=content_type, data=data)
        raise ResearchDiscoveryError("unconfigured test endpoint")


def response(value, content_type="application/json"):
    return json.dumps(value, separators=(",", ":")).encode(), content_type


def test_network_collection_requires_explicit_per_run_confirmation(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([])
    with pytest.raises(SourceIngestionError, match="explicit per-run confirmation"):
        collect(state, sources=["gdelt.events"], gdelt_queries=["Qumran"], fetcher=fetcher)
    assert fetcher.calls == []


def test_default_trends_markets_preserve_india_and_japan():
    assert DEFAULT_TREND_GEOS == ("BR", "US", "GB", "CA", "AU", "IN", "JP")
    assert TREND_LOCALES["IN"] == "en"
    assert TREND_LOCALES["JP"] == "ja"


def test_builders_bound_queries_dates_and_url_encoding():
    start = datetime(2026, 12, 11).date()
    end = datetime(2026, 12, 18).date()
    gdelt = urlsplit(build_gdelt_url('"Dead Sea Scrolls"', start, end))
    params = parse_qs(gdelt.query)
    assert gdelt.scheme == "https" and gdelt.netloc == "api.gdeltproject.org"
    assert params["mode"] == ["timelinevolraw"]
    assert params["format"] == ["json"]
    assert params["startdatetime"] == ["20261211000000"]
    assert params["enddatetime"] == ["20261218235959"]
    india_query = parse_qs(urlsplit(build_gdelt_url(
        '"Dead Sea Scrolls"', start, end, source_country="IN"
    )).query)["query"][0]
    assert "sourcecountry:india" in india_query

    wiki = build_wikimedia_url("pt.wikipedia", "Rute e Noemi", start, end)
    assert "Rute_e_Noemi" in wiki
    assert "https://wikimedia.org/api/rest_v1/" in wiki


def test_collects_gdelt_and_wikimedia_using_canonical_observation_contract(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([
        ("api.gdeltproject.org", response(GDELT)),
        ("wikimedia.org", response(WIKIMEDIA)),
    ])
    result = collect(
        state,
        sources=["gdelt.events", "wikimedia.pageviews"],
        gdelt_queries=['"Dead Sea Scrolls"'],
        gdelt_source_country="IN",
        wiki_pages=[{"project": "pt.wikipedia", "article": "Rute"}],
        network_authorized=True,
        fetcher=fetcher,
        now=NOW,
    )
    assert result["status"] == "ok"
    assert [row["status"] for row in result["sources"]] == ["ok", "ok"]
    assert len(fetcher.calls) == 2

    with state.conn() as conn:
        rows = conn.execute(
            """SELECT source_id,query,country,locale,metric,unit,window_start,window_end,
                      collected_at,payload_sha256,value,coverage,series_id,granularity,details_json
               FROM source_ingestion_observations ORDER BY source_id,metric"""
        ).fetchall()
    assert len(rows) == 3
    by_source = {}
    for row in rows:
        by_source.setdefault(row["source_id"], []).append(row)
    assert {row["metric"] for row in by_source["gdelt.events"]} == {
        "matching_articles", "monitored_articles"
    }
    assert by_source["wikimedia.pageviews"][0]["metric"] == "pageviews_user_all_access"
    assert by_source["wikimedia.pageviews"][0]["value"] == 123
    assert all(row["country"] == "ZZ" for source in by_source.values() for row in source)
    assert by_source["wikimedia.pageviews"][0]["locale"] == "pt-BR"
    assert by_source["gdelt.events"][0]["window_start"] == "2026-12-18"
    assert "query_sha256" in by_source["gdelt.events"][0]["details_json"]
    assert '"media_source_country_filter":"IN"' in by_source["gdelt.events"][0]["details_json"]
    assert by_source["gdelt.events"][0]["country"] == "ZZ"


def test_gdelt_rejects_duplicate_json_keys_and_unexpected_content_type(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    duplicate = b'{"timeline":[],"timeline":[]}'
    fetcher = FakeFetcher([("api.gdeltproject.org", (duplicate, "application/json"))])
    result = collect(
        state, sources=["gdelt.events"], gdelt_queries=["Qumran"],
        network_authorized=True, fetcher=fetcher, now=NOW,
    )
    assert result["sources"][0]["status"] == "error"

    fetcher = FakeFetcher([("api.gdeltproject.org", response(GDELT, "text/html"))])
    result = collect(
        state, sources=["gdelt.events"], gdelt_queries=["Qumran"],
        network_authorized=True, fetcher=fetcher, now=NOW,
    )
    assert result["sources"][0]["status"] == "error"


def test_each_provider_fails_independently(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([
        ("api.gdeltproject.org", ResearchDiscoveryError("upstream unavailable")),
        ("wikimedia.org", response(WIKIMEDIA)),
    ])
    result = collect(
        state,
        sources=["gdelt.events", "wikimedia.pageviews"],
        gdelt_queries=["Qumran"],
        wiki_pages=[{"project": "pt.wikipedia", "article": "Rute"}],
        network_authorized=True,
        fetcher=fetcher,
        now=NOW,
    )
    assert result["status"] == "partial"
    assert result["sources"][0]["status"] == "error"
    assert result["sources"][1]["status"] == "ok"


def test_india_trends_are_collected_and_checked_by_existing_registry(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    rss = b"""<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0" xmlns:ht="https://trends.google.com/trending/rss">
    <channel><title>Daily Search Trends</title><item>
    <title>Ancient Rome</title><pubDate>Wed, 09 Dec 2026 10:00:00 GMT</pubDate>
    <ht:approx_traffic>10000+</ht:approx_traffic>
    </item></channel></rss>"""
    result = collect(
        state, sources=["trends.rss"], geos=["IN"], network_authorized=True,
        trend_fetcher=lambda geo: rss, now=NOW,
    )
    assert result["sources"][0]["status"] == "ok"
    assert result["sources"][0]["records_new"] == 1
    with state.conn() as conn:
        row = conn.execute("SELECT * FROM source_ingestion_observations").fetchone()
    assert row["source_id"] == "trends.rss"
    assert row["country"] == "IN"
    assert row["locale"] == "en"
    assert row["query"] == "Ancient Rome"
    assert row["metric"] == "trending_item_presence"
    assert row["value"] == 1
    assert row["coverage"] == "feed_items_only"

    registry_path = Path(__file__).parents[1] / "config" / "intelligence-registry.example.json"
    report = readiness(state, registry_path, as_of=NOW.date())
    assert report["observations_read_from_sqlite"] == 1
    assert report["ranking_authorized"] is False
    assert report["status"] == "BLOCKED"
    assert "SOURCE_METADATA_INELIGIBLE" in report["observations"][0]["reasons"]


def test_alerts_without_registered_feeds_are_skipped_not_failed(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([])
    result = collect(
        state, sources=["alerts.rss"], network_authorized=True,
        fetcher=fetcher, now=NOW,
    )
    assert result["status"] == "skipped"
    assert result["sources"][0]["metadata"]["registered_feeds"] == 0
    assert fetcher.calls == []


def test_unconfigured_optional_sources_are_skipped(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([])
    result = collect(
        state, sources=["gdelt.events", "wikimedia.pageviews"],
        network_authorized=True, fetcher=fetcher, now=NOW,
    )
    assert result["status"] == "skipped"
    assert all(row["status"] == "skipped" for row in result["sources"])
    assert fetcher.calls == []


def test_trend_market_limit_is_checked_before_network_calls(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([])
    with pytest.raises(SourceIngestionError, match="market limit"):
        collect(
            state, sources=["trends.rss"], geos=[
                "AD","AE","AF","AG","AI","AL","AM","AO","AQ","AR","AS","AT","AU",
                "AW","AX","AZ","BA","BB","BD","BE","BF","BG","BH","BI","BJ","BL",
                "BM","BN","BO","BQ","BR","BS","BT"
            ],
            network_authorized=True, fetcher=fetcher, now=NOW,
        )
    assert fetcher.calls == []


def test_run_ledger_is_append_only_and_status_is_auditable(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([("api.gdeltproject.org", response(GDELT))])
    collect(
        state, sources=["gdelt.events"], gdelt_queries=["Qumran"],
        network_authorized=True, fetcher=fetcher, now=NOW,
    )
    report = status(state)
    assert report["observations_total"] == 2
    assert report["runs"][0]["source_id"] == "gdelt.events"
    assert report["runs"][0]["status"] == "ok"
    with state.conn() as conn:
        with pytest.raises(Exception, match="append-only"):
            conn.execute("DELETE FROM source_ingestion_runs")


def test_alert_feed_count_is_bounded_before_network(monkeypatch, tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([])
    monkeypatch.setattr(
        alert_intelligence,
        "list_feeds",
        lambda _state: [{"feed_id": f"feed-{index}"} for index in range(21)],
    )
    result = collect(
        state, sources=["alerts.rss"], network_authorized=True,
        fetcher=fetcher, now=NOW,
    )
    assert result["sources"][0]["status"] == "error"
    assert result["sources"][0]["error_code"] == "feed_count_exceeds_run_limit"
    assert result["sources"][0]["metadata"]["maximum_feeds_per_run"] == 20
    assert fetcher.calls == []


def test_invalid_geo_container_fails_closed_before_network(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([])
    with pytest.raises(SourceIngestionError, match="ISO country codes"):
        collect(
            state, sources=["trends.rss"], geos=[{"country": "IN"}],
            network_authorized=True, fetcher=fetcher, now=NOW,
        )
    assert fetcher.calls == []


def test_trends_market_without_curated_locale_fails_closed(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([])
    with pytest.raises(SourceIngestionError, match="curated locale mapping"):
        collect(
            state, sources=["trends.rss"], geos=["AD"],
            network_authorized=True, fetcher=fetcher, now=NOW,
        )
    assert fetcher.calls == []


def test_invalid_gdelt_source_country_fails_before_network(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([])
    with pytest.raises(SourceIngestionError, match="media-source country"):
        collect(
            state, sources=["gdelt.events"], gdelt_queries=["Qumran"],
            gdelt_source_country="ZZ", network_authorized=True,
            fetcher=fetcher, now=NOW,
        )
    assert fetcher.calls == []
