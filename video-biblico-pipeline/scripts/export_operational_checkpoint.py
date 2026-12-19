#!/usr/bin/env python3
"""Export a privacy-minimized, versionable operational snapshot from Biblr SQLite.

The source database is opened read-only. This exporter intentionally excludes
LLM cache payloads, source excerpts/URLs, raw event payloads, and local paths.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "biblr.operational-checkpoint.v1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json_object(value: Any) -> dict[str, Any]:
    if not isinstance(value, str):
        return {}
    try:
        parsed = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _table_names(connection: sqlite3.Connection) -> set[str]:
    return {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }


def _count(connection: sqlite3.Connection, tables: set[str], table: str) -> int:
    if table not in tables:
        return 0
    return int(connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0])


def _group_counts(
    connection: sqlite3.Connection,
    tables: set[str],
    table: str,
    column: str,
) -> dict[str, int]:
    if table not in tables:
        return {}
    return {
        str(row[0] if row[0] is not None else "UNKNOWN"): int(row[1])
        for row in connection.execute(
            f'SELECT "{column}", COUNT(*) FROM "{table}" GROUP BY "{column}"'
        )
    }


def _fetch_dicts(
    connection: sqlite3.Connection,
    tables: set[str],
    table: str,
    columns: tuple[str, ...],
    *,
    order_by: str | None = None,
) -> list[dict[str, Any]]:
    if table not in tables:
        return []
    selected = ", ".join(f'"{column}"' for column in columns)
    sql = f'SELECT {selected} FROM "{table}"'
    if order_by:
        sql += f' ORDER BY "{order_by}"'
    return [dict(row) for row in connection.execute(sql).fetchall()]


def _sample_summary(events: list[dict[str, Any]]) -> dict[str, Any] | None:
    candidates = [
        event for event in events
        if event["event"] == "sample_render_completed"
    ]
    if not candidates:
        return None
    event = candidates[-1]
    data = _json_object(event.get("data"))
    probe = data.get("probe") if isinstance(data.get("probe"), dict) else {}
    plugin = probe.get("plugin") if isinstance(probe.get("plugin"), dict) else {}
    container = probe.get("container") if isinstance(probe.get("container"), dict) else {}
    media = plugin or container
    video = media.get("video") if isinstance(media.get("video"), dict) else {}
    audio = media.get("audio") if isinstance(media.get("audio"), dict) else {}
    return {
        "event_id": event["id"],
        "created_at": event["ts"],
        "run_id": event.get("run_id"),
        "scene_ids": data.get("scene_ids", []),
        "approved_content_sha256": data.get("approved_content_hash"),
        "probe_valid": probe.get("valid"),
        "container_valid": container.get("valid"),
        "size_bytes": media.get("size_bytes"),
        "duration_seconds": media.get("duration_seconds"),
        "video": {
            "codec": video.get("codec"),
            "width": video.get("width"),
            "height": video.get("height"),
        },
        "audio": {"codec": audio.get("codec")},
        "subtitle_streams": media.get("subtitle_streams"),
    }


def build_snapshot(database: str | Path) -> dict[str, Any]:
    source = Path(database).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"SQLite database not found: {source}")

    # URI mode=ro guarantees that this command cannot alter the source database.
    connection = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        tables = _table_names(connection)
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        foreign_key_violations = len(
            connection.execute("PRAGMA foreign_key_check").fetchall()
        )
        if integrity != "ok":
            raise ValueError(f"SQLite integrity_check failed: {integrity}")
        if foreign_key_violations:
            raise ValueError(
                f"SQLite has {foreign_key_violations} foreign-key violation(s)"
            )

        episodes = _fetch_dicts(
            connection, tables, "episodes",
            ("id", "titulo", "status", "updated_at"), order_by="id",
        )
        approvals = _fetch_dicts(
            connection, tables, "approvals",
            ("episode_id", "decision", "approver", "content_hash", "ts"),
            order_by="id",
        )
        artifacts = _fetch_dicts(
            connection, tables, "artifacts",
            ("episode_id", "stage", "input_hash", "created_at"),
            order_by="stage",
        )
        events = _fetch_dicts(
            connection, tables, "events",
            ("id", "ts", "run_id", "episode_id", "stage", "event", "status", "data"),
            order_by="id",
        )

        image_events = []
        narration_events = []
        for event in events:
            data = _json_object(event.get("data"))
            if event["event"] == "images_done":
                image_events.append({
                    "event_id": event["id"],
                    "created_at": event["ts"],
                    "run_id": event.get("run_id"),
                    "provider": data.get("provedor"),
                    "generated": data.get("geradas", 0),
                    "reused": data.get("reaproveitadas", 0),
                    "scene_ids": data.get("cenas_selecionadas", []),
                })
            elif event["event"] == "narration_done":
                narration_events.append({
                    "event_id": event["id"],
                    "created_at": event["ts"],
                    "run_id": event.get("run_id"),
                    "provider": data.get("provedor"),
                    "profile": data.get("perfil"),
                    "generated": data.get("geradas", 0),
                    "reused": data.get("reaproveitadas", 0),
                    "calls": data.get("chamadas", 0),
                    "estimated_cost_usd": data.get("custo_estimado_usd"),
                    "cost_confirmed": data.get("custo_confirmado"),
                    "audio_preset": data.get("audio_preset"),
                })

        committed_scenes = []
        if "tts_jobs" in tables:
            committed_scenes = sorted({
                str(row[0])
                for row in connection.execute(
                    "SELECT DISTINCT scene FROM tts_jobs WHERE status='COMMITTED'"
                )
            })

        latest_event = None
        if events:
            latest = events[-1]
            latest_event = {
                "id": latest["id"],
                "created_at": latest["ts"],
                "event": latest["event"],
                "stage": latest.get("stage"),
                "status": latest.get("status"),
            }

        trend_tables = {
            "trend_snapshots", "trend_items", "trend_current",
            "trend_history", "trend_history_verified",
        }
        alert_tables = {
            "alert_feeds", "alert_runs", "alert_entries", "alert_imports",
        }
        current_trends = []
        current_trend_count = 0
        if {"trend_snapshots", "trend_items", "trend_current"}.issubset(tables):
            current_trend_count = int(connection.execute(
                "SELECT COUNT(*) FROM trend_current c "
                "JOIN trend_items i ON i.snapshot_id=c.snapshot_id AND i.geo=c.geo"
            ).fetchone()[0])
            current_trends = [
                dict(row) for row in connection.execute(
                    """
                    SELECT i.geo, i.title, i.traffic_label, i.published_at,
                           s.fetched_at, s.payload_sha256
                    FROM trend_current c
                    JOIN trend_snapshots s ON s.snapshot_id=c.snapshot_id
                    JOIN trend_items i ON i.snapshot_id=s.snapshot_id AND i.geo=s.geo
                    ORDER BY i.geo, i.title
                    LIMIT 500
                    """
                ).fetchall()
            ]

        latest_alert_run = None
        if "alert_runs" in tables:
            row = connection.execute(
                """
                SELECT run_id, fetched_at, status, entries_seen, entries_new, error_code
                FROM alert_runs ORDER BY fetched_at DESC, run_id DESC LIMIT 1
                """
            ).fetchone()
            if row:
                latest_alert_run = dict(row)

        return {
            "schema_version": SCHEMA_VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "source_database": {
                "filename": source.name,
                "size_bytes": source.stat().st_size,
                "sha256": _sha256(source),
                "integrity_check": integrity,
                "foreign_key_violations": foreign_key_violations,
            },
            "privacy": {
                "mode": "allowlist_export",
                "excluded": [
                    "local filesystem paths",
                    "LLM cache prompts and responses",
                    "raw event payloads",
                    "source URLs and excerpts",
                    "credentials and environment variables",
                ],
                "excluded_llm_cache_entries": _count(connection, tables, "llm_cache"),
            },
            "episodes": episodes,
            "approvals": approvals,
            "artifacts": artifacts,
            "editorial_intelligence": {
                "trend_schema_present": trend_tables.issubset(tables),
                "trend_snapshots": _count(connection, tables, "trend_snapshots"),
                "trend_items": _count(connection, tables, "trend_items"),
                "trend_current_markets": _count(connection, tables, "trend_current"),
                "trend_history_observations": _count(connection, tables, "trend_history"),
                "trend_history_verified": _count(
                    connection, tables, "trend_history_verified"
                ),
                "trend_latest_snapshot_at": (
                    connection.execute(
                        "SELECT MAX(fetched_at) FROM trend_snapshots"
                    ).fetchone()[0]
                    if "trend_snapshots" in tables else None
                ),
                "current_trend_count": current_trend_count,
                "current_trends_truncated": current_trend_count > len(current_trends),
                "current_trends": current_trends,
                "alert_schema_present": alert_tables.issubset(tables),
                "alert_feeds": _count(connection, tables, "alert_feeds"),
                "alert_runs": _count(connection, tables, "alert_runs"),
                "alert_entries": _count(connection, tables, "alert_entries"),
                "alert_imports": _count(connection, tables, "alert_imports"),
                "alert_run_status": _group_counts(
                    connection, tables, "alert_runs", "status"
                ),
                "latest_alert_run": latest_alert_run,
                "privacy_note": (
                    "Alert feed URLs, labels and entry titles are intentionally excluded "
                    "because feed URLs may contain private account identifiers."
                ),
            },
            "research": {
                "sources": _count(connection, tables, "research_sources"),
                "source_verification_status": _group_counts(
                    connection, tables, "research_sources", "verification_status"
                ),
                "evidences": _count(connection, tables, "research_evidences"),
                "claims": _count(connection, tables, "research_claims"),
                "claim_assessments": _count(
                    connection, tables, "research_claim_assessments"
                ),
                "assessment_review_status": _group_counts(
                    connection, tables, "research_claim_assessments", "review_status"
                ),
                "assessment_support_status": _group_counts(
                    connection, tables, "research_claim_assessments", "support_status"
                ),
                "source_reviews": _count(
                    connection, tables, "research_source_reviews"
                ),
                "source_review_decisions": _group_counts(
                    connection, tables, "research_source_reviews", "decision"
                ),
                "claim_reviews": _count(
                    connection, tables, "research_claim_reviews"
                ),
                "claim_review_decisions": _group_counts(
                    connection, tables, "research_claim_reviews", "decision"
                ),
                "citations": _count(connection, tables, "research_citations"),
                "profile_scopes": _count(
                    connection, tables, "research_source_scopes"
                ),
            },
            "media": {
                "image_events": image_events,
                "narration_events": narration_events,
                "tts_run_count": _count(connection, tables, "tts_runs"),
                "tts_run_status": _group_counts(
                    connection, tables, "tts_runs", "status"
                ),
                "tts_job_status": _group_counts(
                    connection, tables, "tts_jobs", "status"
                ),
                "committed_tts_scenes": committed_scenes,
                "tts_receipts": _count(connection, tables, "tts_receipts"),
                "reviewed_tts_retries": _count(
                    connection, tables, "tts_reviewed_retries"
                ),
                "sample_render": _sample_summary(events),
            },
            "events": {
                "total": len(events),
                "latest": latest_event,
                "status_counts": _group_counts(
                    connection, tables, "events", "status"
                ),
            },
        }
    finally:
        connection.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export a privacy-minimized Biblr operational checkpoint."
    )
    parser.add_argument("--db", required=True, help="Path to the source SQLite database.")
    parser.add_argument("--output", required=True, help="Path to the JSON snapshot.")
    args = parser.parse_args(argv)

    snapshot = build_snapshot(args.db)
    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": "PASS",
        "output": str(output),
        "source_sha256": snapshot["source_database"]["sha256"],
        "source_size_bytes": snapshot["source_database"]["size_bytes"],
        "episodes": len(snapshot["episodes"]),
        "events": snapshot["events"]["total"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
