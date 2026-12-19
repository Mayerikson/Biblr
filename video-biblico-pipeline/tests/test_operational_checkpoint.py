import json
import sqlite3

import pytest

from scripts.export_operational_checkpoint import build_snapshot


def make_database(path):
    connection = sqlite3.connect(path)
    connection.executescript(
        """
        CREATE TABLE episodes (
            id TEXT PRIMARY KEY, titulo TEXT, status TEXT, updated_at TEXT
        );
        CREATE TABLE approvals (
            id INTEGER PRIMARY KEY, episode_id TEXT, decision TEXT,
            approver TEXT, content_hash TEXT, ts TEXT
        );
        CREATE TABLE artifacts (
            episode_id TEXT, stage TEXT, path TEXT, input_hash TEXT, created_at TEXT
        );
        CREATE TABLE events (
            id INTEGER PRIMARY KEY, ts TEXT, run_id TEXT, episode_id TEXT,
            stage TEXT, event TEXT, status TEXT, data TEXT
        );
        CREATE TABLE llm_cache (
            key TEXT PRIMARY KEY, provider TEXT, model TEXT,
            response TEXT, created_at TEXT
        );
        CREATE TABLE research_sources (
            source_id TEXT PRIMARY KEY, verification_status TEXT
        );
        CREATE TABLE research_evidences (evidence_id TEXT PRIMARY KEY);
        CREATE TABLE research_claims (claim_id TEXT PRIMARY KEY);
        CREATE TABLE research_claim_assessments (
            assessment_id TEXT PRIMARY KEY, review_status TEXT, support_status TEXT
        );
        CREATE TABLE research_source_reviews (
            review_id TEXT PRIMARY KEY, decision TEXT
        );
        CREATE TABLE research_claim_reviews (
            review_id TEXT PRIMARY KEY, decision TEXT
        );
        CREATE TABLE research_citations (citation_id TEXT PRIMARY KEY);
        CREATE TABLE research_source_scopes (source_id TEXT PRIMARY KEY);
        CREATE TABLE tts_runs (
            id TEXT PRIMARY KEY, episode_id TEXT, provider TEXT, observer_run_id TEXT,
            created_at TEXT, finished_at TEXT, status TEXT, reason TEXT,
            estimated_microusd INTEGER, ceiling_microusd INTEGER, planned_calls INTEGER
        );
        CREATE TABLE tts_jobs (run_id TEXT, scene TEXT, status TEXT);
        CREATE TABLE tts_receipts (run_id TEXT, scene TEXT);
        CREATE TABLE tts_reviewed_retries (original_run_id TEXT, scene TEXT);
        """
    )
    connection.execute(
        "INSERT INTO episodes VALUES ('DSS001', 'Sample', 'APROVADO', '2026-12-18')"
    )
    connection.execute(
        "INSERT INTO approvals VALUES (1, 'DSS001', 'APROVADO', 'owner', ?, '2026-12-18')",
        ("a" * 64,),
    )
    connection.execute(
        "INSERT INTO artifacts VALUES ('DSS001', 'ROTEIRO', 'C:/Users/private/roteiro.json', ?, '2026-12-18')",
        ("b" * 64,),
    )
    connection.execute(
        "INSERT INTO llm_cache VALUES ('k', 'provider', 'model', 'CACHE_SECRET_DO_NOT_EXPORT', '2026-12-18')"
    )
    connection.execute("INSERT INTO research_sources VALUES ('src1', 'UNVERIFIED')")
    connection.execute("INSERT INTO research_evidences VALUES ('ev1')")
    connection.execute("INSERT INTO research_claims VALUES ('claim1')")
    connection.execute(
        "INSERT INTO research_claim_assessments VALUES ('assessment1', 'PENDING_HUMAN', 'DIRECT')"
    )
    connection.execute(
        "INSERT INTO tts_runs VALUES ('run1', 'DSS001', 'gemini', NULL, '2026-12-18', '2026-12-18', 'PASS', NULL, 0, 0, 0)"
    )
    connection.execute("INSERT INTO tts_jobs VALUES ('run1', 'cena_001', 'COMMITTED')")
    sample = {
        "sample": "C:/Users/private/video.mp4",
        "scene_ids": [1, 2, 3, 4],
        "approved_content_hash": "c" * 64,
        "probe": {
            "valid": True,
            "plugin": {
                "valid": True,
                "size_bytes": 1234,
                "duration_seconds": 86.5,
                "video": {"codec": "h264", "width": 1920, "height": 1080},
                "audio": {"codec": "aac"},
                "subtitle_streams": 1,
            },
            "container": {"valid": True},
        },
    }
    connection.execute(
        "INSERT INTO events VALUES (1, '2026-12-18T21:00:00-03:00', 'run1', 'DSS001', 'RENDER', 'sample_render_completed', 'PASS', ?)",
        (json.dumps(sample),),
    )
    connection.commit()
    connection.close()


def test_snapshot_is_read_only_and_contains_safe_operational_facts(tmp_path):
    database = tmp_path / "estado.sqlite3"
    make_database(database)
    before = database.read_bytes()

    snapshot = build_snapshot(database)

    assert database.read_bytes() == before
    assert snapshot["source_database"]["integrity_check"] == "ok"
    assert snapshot["episodes"][0]["status"] == "APROVADO"
    assert snapshot["research"]["sources"] == 1
    assert snapshot["editorial_intelligence"]["trend_schema_present"] is False
    assert snapshot["editorial_intelligence"]["alert_schema_present"] is False
    assert snapshot["research"]["evidences"] == 1
    assert snapshot["media"]["committed_tts_scenes"] == ["cena_001"]
    assert snapshot["media"]["sample_render"]["duration_seconds"] == 86.5
    assert snapshot["media"]["sample_render"]["video"]["codec"] == "h264"


def test_snapshot_excludes_local_paths_and_cache_payloads(tmp_path):
    database = tmp_path / "estado.sqlite3"
    make_database(database)

    encoded = json.dumps(build_snapshot(database), ensure_ascii=False)

    assert "C:/Users/private" not in encoded
    assert "CACHE_SECRET_DO_NOT_EXPORT" not in encoded
    assert '"sample":' not in encoded
    assert "excluded_llm_cache_entries" in encoded


def test_missing_database_is_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        build_snapshot(tmp_path / "missing.sqlite3")


def test_snapshot_exports_public_trend_titles_but_not_private_alert_data(tmp_path):
    database = tmp_path / "estado.sqlite3"
    make_database(database)
    connection = sqlite3.connect(database)
    connection.executescript(
        """
        CREATE TABLE trend_snapshots (
            snapshot_id TEXT PRIMARY KEY, geo TEXT, fetched_at TEXT,
            source_url TEXT, item_count INTEGER, payload_sha256 TEXT
        );
        CREATE TABLE trend_items (
            id INTEGER PRIMARY KEY, snapshot_id TEXT, geo TEXT, title TEXT,
            traffic_label TEXT, published_at TEXT, news_json TEXT,
            normalized_title TEXT
        );
        CREATE TABLE trend_current (
            geo TEXT PRIMARY KEY, snapshot_id TEXT, observed_at TEXT
        );
        CREATE TABLE trend_history (
            geo TEXT, term TEXT, normalized_term TEXT, period TEXT,
            interest REAL, imported_at TEXT
        );
        CREATE TABLE trend_history_verified (
            geo TEXT, normalized_term TEXT, period TEXT, source_sha256 TEXT,
            original_header TEXT, qualifier TEXT
        );
        CREATE TABLE alert_feeds (
            feed_id TEXT PRIMARY KEY, feed_url TEXT, label TEXT,
            editorial_profile_id TEXT, created_at TEXT
        );
        CREATE TABLE alert_runs (
            run_id TEXT PRIMARY KEY, feed_id TEXT, fetched_at TEXT,
            status TEXT, entries_seen INTEGER, entries_new INTEGER,
            payload_sha256 TEXT, error_code TEXT
        );
        CREATE TABLE alert_entries (
            entry_id TEXT PRIMARY KEY, feed_id TEXT, source_key_hash TEXT,
            title TEXT, article_url TEXT, published_at TEXT, summary TEXT,
            payload_sha256 TEXT, first_seen_at TEXT
        );
        CREATE TABLE alert_imports (
            entry_id TEXT PRIMARY KEY, research_source_id TEXT, imported_at TEXT
        );
        """
    )
    connection.execute(
        "INSERT INTO trend_snapshots VALUES ('snap1', 'BR', '2026-12-18T12:00:00Z', 'https://trends.google.com/public-rss', 1, ?)",
        ("d" * 64,),
    )
    connection.execute(
        "INSERT INTO trend_items VALUES (1, 'snap1', 'BR', 'História de Roma', '2K+', '2026-12-18', '{}', 'historia de roma')"
    )
    connection.execute(
        "INSERT INTO trend_current VALUES ('BR', 'snap1', '2026-12-18T12:00:00Z')"
    )
    private_feed = "https://www.google.com/alerts/feeds/private-account-token"
    connection.execute(
        "INSERT INTO alert_feeds VALUES ('feed1', ?, 'Private Alert Label', 'biblr-biblical', '2026-12-18')",
        (private_feed,),
    )
    connection.execute(
        "INSERT INTO alert_runs VALUES ('alert-run1', 'feed1', '2026-12-18T13:00:00Z', 'ok', 1, 1, ?, NULL)",
        ("e" * 64,),
    )
    connection.execute(
        "INSERT INTO alert_entries VALUES ('entry1', 'feed1', 'f', 'Private Alert Title', 'https://example.com/article', NULL, 'private summary', ?, '2026-12-18')",
        ("f" * 64,),
    )
    connection.commit()
    connection.close()

    snapshot = build_snapshot(database)
    editorial = snapshot["editorial_intelligence"]
    encoded = json.dumps(snapshot, ensure_ascii=False)

    assert editorial["trend_schema_present"] is True
    assert editorial["trend_snapshots"] == 1
    assert editorial["current_trend_count"] == 1
    assert editorial["current_trends"][0]["title"] == "História de Roma"
    assert editorial["alert_schema_present"] is True
    assert editorial["alert_feeds"] == 1
    assert editorial["alert_entries"] == 1
    assert editorial["latest_alert_run"]["status"] == "ok"
    assert private_feed not in encoded
    assert "Private Alert Label" not in encoded
    assert "Private Alert Title" not in encoded
    assert "private summary" not in encoded
