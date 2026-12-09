from pathlib import Path

import pytest

from vbp.state import State
from vbp.trend_intelligence import (
    TrendIntelligenceError,
    collect,
    import_history_csv,
    parse_rss,
    report,
    status,
)


RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:ht="https://trends.google.com/trending/rss">
<channel><title>Daily Search Trends</title>
<item>
<title>Ancient Rome</title><pubDate>Wed, 09 Dec 2026 10:00:00 GMT</pubDate>
<ht:approx_traffic>10000+</ht:approx_traffic>
<ht:news_item><ht:news_item_title>New archaeological discovery</ht:news_item_title>
<ht:news_item_url>https://example.org/rome</ht:news_item_url>
<ht:news_item_source>Example News</ht:news_item_source></ht:news_item>
</item></channel></rss>"""


def test_parse_rss_extracts_trend_and_news():
    rows = parse_rss(RSS, "BR")
    assert len(rows) == 1
    assert rows[0]["title"] == "Ancient Rome"
    assert rows[0]["traffic_label"] == "10000+"
    assert rows[0]["news"][0]["url"] == "https://example.org/rome"
    assert rows[0]["normalized_title"] == "ancient rome"


def test_parse_rss_rejects_malformed_xml():
    with pytest.raises(TrendIntelligenceError):
        parse_rss(b"<rss>", "BR")


def test_collect_persists_snapshots_in_existing_state(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    result = collect(state, ["BR", "US"], fetcher=lambda geo: RSS,
                     fetched_at="2026-12-09T12:00:00+00:00")
    assert result["status"] == "ok"
    assert result["items"] == 2
    assert status(state) == {
        "snapshots": 2,
        "live_items": 2,
        "historical_observations": 0,
        "countries_collected": ["BR", "US"],
    }


def test_collect_reports_partial_country_failure(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    def fetch(geo):
        if geo == "US":
            raise OSError("offline")
        return RSS
    result = collect(state, ["BR", "US"], fetcher=fetch)
    assert result["status"] == "partial"
    assert result["items"] == 1
    assert result["errors"][0]["geo"] == "US"


def test_import_history_csv_and_seasonal_report(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    csv_path = tmp_path / "trends.csv"
    csv_path.write_text(
        "Category: All categories\\n"
        "Month,Ancient Rome\\n"
        "2012-01,80\\n"
        "2013-01,60\\n"
        "2012-02,20\\n"
        "2013-02,40\\n",
        encoding="utf-8",
    )
    imported = import_history_csv(state, csv_path, geo="BR")
    assert imported["observations"] == 4
    assert imported["first_period"] == "2012-01"
    assert imported["last_period"] == "2013-02"

    collect(state, ["BR"], fetcher=lambda geo: RSS,
            fetched_at="2026-12-09T12:00:00+00:00")
    result = report(state, target_month="2027-01")
    candidate = result["candidates"][0]
    assert candidate["topic"] == "Ancient Rome"
    assert candidate["seasonality"]["average_interest"] == 70
    assert candidate["seasonality"]["years_covered"] == 2
    assert candidate["editorial_review_required"] is True


def test_import_history_rejects_out_of_range_index(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    csv_path = tmp_path / "bad.csv"
    csv_path.write_text("Month,Term\\n2020-01,101\\n", encoding="utf-8")
    with pytest.raises(TrendIntelligenceError):
        import_history_csv(state, csv_path)


def test_report_validates_month_and_limit(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    with pytest.raises(TrendIntelligenceError):
        report(state, target_month="January 2027")
    with pytest.raises(TrendIntelligenceError):
        report(state, limit=0)
