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
        "Category: All categories\n"
        "Month,Ancient Rome\n"
        "2012-01,80\n"
        "2013-01,60\n"
        "2012-02,20\n"
        "2013-02,40\n",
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
    csv_path.write_text("Month,Term\n2020-01,101\n", encoding="utf-8")
    with pytest.raises(TrendIntelligenceError):
        import_history_csv(state, csv_path)


def test_report_validates_month_and_limit(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    with pytest.raises(TrendIntelligenceError):
        report(state, target_month="January 2027")
    with pytest.raises(TrendIntelligenceError):
        report(state, limit=0)


@pytest.mark.parametrize("payload", [
    b"", b"<rss><channel/></rss>", b"<html><item><title>Errado</title></item></html>",
    b"<!DOCTYPE rss [<!ENTITY x 'expanded'>]><rss><channel/></rss>",
    b"x" * 2_000_001,
])
def test_invalid_feed_never_creates_snapshot(tmp_path, payload):
    state = State(tmp_path / "state.sqlite3")
    result = collect(state, ["BR"], fetcher=lambda _: payload)
    assert result["status"] == "error"
    assert status(state)["snapshots"] == 0


def test_total_network_failure_and_invalid_market(tmp_path):
    state = State(tmp_path / "state.sqlite3")

    def offline(_):
        raise TimeoutError("simulated")

    assert collect(state, ["BR"], fetcher=offline)["status"] == "error"
    with pytest.raises(TrendIntelligenceError, match="geográfico"):
        collect(state, ["XX"], fetcher=offline)


def test_collection_is_idempotent_and_current_tracks_reused_payload(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    def take(payload, day):
        return collect(state, ["BR"], fetcher=lambda _: payload,
                       fetched_at=f"2026-12-{day}T12:00:00+00:00")["countries"][0]

    original = take(RSS, "09")
    take(RSS.replace(b"Ancient Rome", b"Athenian Agora"), "10")
    reused = take(RSS, "11")
    assert reused["snapshot_id"] == original["snapshot_id"]
    assert reused["reused"]
    assert status(state)["snapshots"] == 2
    result = report(state)
    assert [item["topic"] for item in result["candidates"]] == ["Ancient Rome"]
    assert result["snapshots_used"][0]["observed_at"].startswith("2026-12-11")


def test_concurrent_duplicate_collection_and_database_failure_isolation(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    state = State(tmp_path / "state.sqlite3")
    status(state)
    barrier = Barrier(2)

    def fetch(_):
        barrier.wait(timeout=5)
        return RSS

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: collect(state, ["BR"], fetcher=fetch), range(2)))
    assert all(result["status"] == "ok" for result in results)
    assert status(state)["snapshots"] == 1
    with state.conn() as conn:
        conn.execute("""CREATE TRIGGER reject_us BEFORE INSERT ON trend_items
                        WHEN NEW.geo='US' BEGIN SELECT RAISE(ABORT, 'test'); END""")
    result = collect(state, ["US", "GB"], fetcher=lambda _: RSS)
    assert result["status"] == "partial"
    assert status(state)["countries_collected"] == ["BR", "GB"]


@pytest.mark.parametrize("delimiter", [",", ";", "\t"])
def test_csv_metadata_delimiter_missing_and_reimport(tmp_path, delimiter):
    state = State(tmp_path / "state.sqlite3")
    source = tmp_path / "trends.csv"
    source.write_text("\ufeffCategory: All categories\n\n" + delimiter.join([
        "Week", "Ancient Rome: (Brazil)", "Pompeii",
    ]) + "\n" + "\n".join(delimiter.join(row) for row in [
        ("2020-01-03", "<1", "0"),
        ("2020-01-10", "", "10"),
        ("2020-01-17", "7", "N/A"),
    ]) + "\n", encoding="utf-8")
    first = import_history_csv(state, source)
    again = import_history_csv(state, source)
    assert first["observations"] == 4
    assert first["missing_cells"] == 2 and first["below_one"] == 1
    assert again["inserted"] == again["verified"] == 0
    with state.conn() as conn:
        rows = conn.execute("SELECT term, period, interest FROM trend_history ORDER BY interest").fetchall()
    assert [tuple(row) for row in rows][:2] == [
        ("Pompeii", "2020-01-03", 0), ("Ancient Rome", "2020-01-03", 0.5)
    ]


@pytest.mark.parametrize("content,reason", [
    ("Unknown,A\n2020-01,1\n", "cabeçalho"),
    ("Month,A\n2020-13,1\n", "data"),
    ("Day,A\n2020-02-30,1\n", "data"),
    ("Date,A\n02/03/2020,1\n", "ambígua"),
    ("Month,A\n2020-01,nan\n", "índice"),
    ("Month,A\n2020-01,-5\n", "índice"),
    ("Month,A\n2020-01,102\n", "0–100"),
    ("Month,A\n2020-01,2,3\n", "colunas"),
    ('Month,A\n2020-01,"2\n', "malformado"),
    ("Month,A: (United States)\n2020-01,2\n", "mercado"),
])
def test_bad_csv_leaves_previous_data_intact(tmp_path, content, reason):
    state = State(tmp_path / "state.sqlite3")
    source = tmp_path / "history.csv"
    source.write_text("Month,A\n2019-01,2\n")
    import_history_csv(state, source)
    source.write_text(content)
    with pytest.raises(TrendIntelligenceError, match=reason):
        import_history_csv(state, source)
    assert status(state)["historical_observations"] == 1


def test_csv_bounds_and_transactional_conflict(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    source = tmp_path / "trends.csv"
    source.write_bytes(b"x" * 10_000_001)
    with pytest.raises(TrendIntelligenceError, match="10 MB"):
        import_history_csv(state, source)
    source.write_text("Month,A\n2000-01,7\n")
    import_history_csv(state, source)
    source.write_text("Month,A\n1999-01,5\n2000-01,8\n")
    with pytest.raises(TrendIntelligenceError, match="revertida"):
        import_history_csv(state, source)
    with state.conn() as conn:
        assert [tuple(row) for row in conn.execute("SELECT period, interest FROM trend_history")] == [
            ("2000-01", 7)
        ]


def test_accent_and_punctuation_keep_distinct_terms():
    from vbp.trend_intelligence import normalize_term

    assert normalize_term("  ROMA  ANTIGA ") == "roma antiga"
    assert normalize_term("a\u0301rvore") == normalize_term("árvore")
    assert normalize_term("avó") != normalize_term("avô")
    assert normalize_term("C++") != normalize_term("C")
    assert normalize_term("日本") == "日本"


def test_single_market_no_history_and_cross_market_weights(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    collect(state, ["US"], fetcher=lambda _: RSS)
    result = report(state)
    assert result["markets"] == ["US"]
    single = result["candidates"][0]
    assert single["seasonality"]["coverage_status"] == "missing"
    assert single["seasonality"]["average_interest"] is None
    assert single["score_components"]["international_breadth_max_40"] == 0
    collect(state, ["BR"], fetcher=lambda _: RSS)
    candidate = report(state)["candidates"][0]
    assert candidate["present_in_brazil"] and candidate["international_signal"]
    assert candidate["score_components"]["distinct_news_max_10"] == 2
    assert candidate["score_components"]["international_breadth_max_40"] == 0
    assert candidate["score_components"]["brazil_and_international_max_20"] == 20
    collect(state, ["GB"], fetcher=lambda _: RSS)
    assert report(state)["candidates"][0]["score_components"]["international_breadth_max_40"] == 10


def test_seasonal_coverage_by_market_and_no_future_or_legacy_rows(tmp_path):
    from vbp.trend_intelligence import initialize

    state = State(tmp_path / "state.sqlite3")
    initialize(state)
    with state.conn() as conn:
        conn.execute("INSERT INTO trend_history VALUES ('BR', 'Ancient Rome', 'ancient rome', '2010-01', 0, 'old')")
    source = tmp_path / "history.csv"
    source.write_text("Month,Ancient Rome,Ancient-Rome\n2012-01,0,100\n2013-01,60,80\n2027-01,90,20\n")
    import_history_csv(state, source)
    collect(state, ["BR"], fetcher=lambda _: RSS)
    result = report(state, target_month="2027-01")
    seasonal = result["candidates"][0]["seasonality"]
    assert result["legacy_history_unverified"] == 1
    assert seasonal["years_observed"] == ["2012", "2013"]
    assert seasonal["average_interest"] == 30
    assert seasonal["coverage_status"] == "insufficient"
    assert result["candidates"][0]["score_components"]["historical_recurrence_max_30"] == 0


def test_cli_exit_codes_and_no_overwrite(tmp_path, cfg, monkeypatch, capsys):
    from argparse import Namespace
    from vbp import cli, trend_intelligence

    output = tmp_path / "report.json"
    args = Namespace(action="report", target_month="2027-01", limit=10, output=output)
    assert cli.cmd_trends(cfg, args) == 4
    assert not output.exists()
    args.target_month = "2027-13"
    assert cli.cmd_trends(cfg, args) == 2

    def fetch(geo):
        if geo == "US":
            raise OSError("offline")
        return RSS

    monkeypatch.setattr(trend_intelligence, "fetch_rss", fetch)
    assert cli.cmd_trends(cfg, Namespace(action="collect", geo=["US"])) == 1
    assert cli.cmd_trends(cfg, Namespace(action="collect", geo=["US", "BR"])) == 3
    assert cli.cmd_trends(cfg, Namespace(action="collect", geo=["BR"])) == 0
    output.write_text('{"cenas":[]}')
    args.target_month = "2027-01"
    assert cli.cmd_trends(cfg, args) == 2
    assert output.read_text() == '{"cenas":[]}'
    output.unlink()
    assert cli.cmd_trends(cfg, args) == 0
    assert cli.cmd_trends(cfg, args) == 0
    assert "trends:" in capsys.readouterr().err


def test_monthly_recurrence_does_not_treat_index_as_volume(tmp_path):
    state = State(tmp_path / "state.sqlite3")
    source = tmp_path / "history.csv"
    source.write_text("Month,Ancient Rome\n2012-01,0\n2013-01,1\n2014-01,<1\n")
    import_history_csv(state, source)
    collect(state, ["BR"], fetcher=lambda _: RSS)
    candidate = report(state)["candidates"][0]
    assert candidate["seasonality"]["coverage_status"] == "sufficient"
    assert candidate["score_components"]["historical_recurrence_max_30"] == 20
    assert candidate["seasonality"]["series"][0]["below_one_observations"] == 1


def test_import_many_observations_and_verify_an_existing_compatible_row(tmp_path):
    from datetime import date, timedelta
    from vbp.trend_intelligence import initialize

    state = State(tmp_path / "state.sqlite3")
    initialize(state)
    with state.conn() as conn:
        conn.execute("INSERT INTO trend_history VALUES ('BR', 'Rome', 'rome', '2000-01-01', 1, 'old')")
    source = tmp_path / "large.csv"
    dates = (date(2000, 1, 1) + timedelta(days=i) for i in range(5000))
    source.write_text("Day,Rome\n" + "".join(f"{day},1\n" for day in dates))
    imported = import_history_csv(state, source)
    assert imported["inserted"] == 4999 and imported["verified"] == 5000
    assert import_history_csv(state, source)["verified"] == 0
