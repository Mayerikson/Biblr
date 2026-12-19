import json
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlsplit

import pytest

from vbp.research_discovery import FetchResult, ResearchDiscoveryError
from vbp.source_ingestion import (
    SourceIngestionError,
    build_gdelt_url,
    build_github_search_url,
    build_wikimedia_url,
    collect,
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
GITHUB = {
    "total_count": 1,
    "incomplete_results": False,
    "items": [{
        "id": 123,
        "full_name": "example/topic-project",
        "html_url": "https://github.com/example/topic-project",
        "created_at": "2026-01-01T00:00:00Z",
        "updated_at": "2026-12-18T00:00:00Z",
        "pushed_at": "2026-12-18T00:00:00Z",
        "stargazers_count": 42,
        "forks_count": 7,
        "archived": False,
        "language": "Python",
        "license": {"spdx_id": "MIT"},
        "default_branch": "main",
    }],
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

    wiki = build_wikimedia_url("pt.wikipedia", "Rute e Noemi", start, end)
    assert "Rute_%C3%A9" not in wiki
    assert "Rute_e_Noemi" in wiki

    github = urlsplit(build_github_search_url("Bible language:Python", per_page=12))
    assert github.netloc == "api.github.com"
    assert parse_qs(github.query)["per_page"] == ["12"]
    with pytest.raises(SourceIngestionError):
        build_github_search_url("x", per_page=31)


def test_collects_gdelt_wikimedia_and_github_without_fusing_metrics(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([
        ("api.gdeltproject.org", response(GDELT)),
        ("wikimedia.org", response(WIKIMEDIA)),
        ("api.github.com", response(GITHUB)),
    ])
    result = collect(
        state,
        sources=["gdelt.events", "wikimedia.pageviews", "github.repositories"],
        gdelt_queries=['"Dead Sea Scrolls"'],
        wiki_pages=[{"project": "pt.wikipedia", "article": "Rute"}],
        github_queries=["Bible language:Python"],
        network_authorized=True,
        fetcher=fetcher,
        now=NOW,
    )
    assert result["status"] == "ok"
    assert [row["status"] for row in result["sources"]] == ["ok", "ok", "ok"]
    assert len(fetcher.calls) == 3

    with state.conn() as conn:
        rows = conn.execute(
            "SELECT source_id,country,locale,metric,unit,value,details_json FROM source_ingestion_observations ORDER BY source_id,metric"
        ).fetchall()
    assert len(rows) == 4
    by_source = {}
    for row in rows:
        by_source.setdefault(row["source_id"], []).append(row)
    assert {row["metric"] for row in by_source["gdelt.events"]} == {
        "matching_articles", "monitored_articles"
    }
    assert by_source["wikimedia.pageviews"][0]["metric"] == "pageviews_user_all_access"
    assert by_source["github.repositories"][0]["metric"] == "repository_stars_snapshot"
    assert by_source["github.repositories"][0]["value"] == 42
    assert all(row["country"] == "ZZ" for source in ("gdelt.events", "wikimedia.pageviews", "github.repositories") for row in by_source[source])
    assert by_source["wikimedia.pageviews"][0]["locale"] == "pt-BR"
    assert "query_sha256" in by_source["gdelt.events"][0]["details_json"]


def test_github_response_rejects_duplicate_json_keys_and_untrusted_urls(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    duplicate = b'{"total_count":1,"total_count":2,"incomplete_results":false,"items":[]}'
    fetcher = FakeFetcher([("api.github.com", (duplicate, "application/json"))])
    result = collect(
        state, sources=["github.repositories"], github_queries=["Bible"],
        network_authorized=True, fetcher=fetcher, now=NOW,
    )
    assert result["sources"][0]["status"] == "error"

    bad = dict(GITHUB)
    bad["items"] = [dict(GITHUB["items"][0], html_url="https://evil.example/repo")]
    fetcher = FakeFetcher([("api.github.com", response(bad))])
    result = collect(
        state, sources=["github.repositories"], github_queries=["Bible"],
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


def test_trends_rss_reuses_existing_collector_and_persists_presence_only(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    rss = b"""<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0" xmlns:ht="https://trends.google.com/trending/rss">
    <channel><title>Daily Search Trends</title><item>
    <title>Ancient Rome</title><pubDate>Wed, 09 Dec 2026 10:00:00 GMT</pubDate>
    <ht:approx_traffic>10000+</ht:approx_traffic>
    </item></channel></rss>"""
    result = collect(
        state, sources=["trends.rss"], geos=["BR"], network_authorized=True,
        trend_fetcher=lambda geo: rss, now=NOW,
    )
    assert result["sources"][0]["status"] == "ok"
    assert result["sources"][0]["records_new"] == 1
    with state.conn() as conn:
        row = conn.execute("SELECT * FROM source_ingestion_observations").fetchone()
    assert row["metric"] == "trending_item_presence"
    assert row["value"] == 1
    assert row["country"] == "BR"
    assert row["locale"] == "pt-BR"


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
        state, sources=["gdelt.events", "wikimedia.pageviews", "github.repositories"],
        network_authorized=True, fetcher=fetcher, now=NOW,
    )
    assert result["status"] == "skipped"
    assert all(row["status"] == "skipped" for row in result["sources"])
    assert fetcher.calls == []


def test_run_ledger_is_append_only_and_status_is_auditable(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    fetcher = FakeFetcher([("api.github.com", response(GITHUB))])
    collect(
        state, sources=["github.repositories"], github_queries=["Bible"],
        network_authorized=True, fetcher=fetcher, now=NOW,
    )
    report = status(state)
    assert report["observations_total"] == 1
    assert report["runs"][0]["source_id"] == "github.repositories"
    assert report["runs"][0]["status"] == "ok"
    with state.conn() as conn:
        with pytest.raises(Exception, match="append-only"):
            conn.execute("DELETE FROM source_ingestion_runs")
