"""Read-only opportunity discovery from persisted Trends RSS observations.

Use the existing ingestion contract, not a new collector. Feed membership is
censored search-trend evidence, not absolute demand or an editorial rank.
"""
from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
import re
import sqlite3

from . import country_opportunities as briefs, source_ingestion
from .intelligence_registry import normalize_alias, LOCALES
from .registry_reporting import RegistryManifest

MAX_MARKETS = 2
MAX_ROWS = 500


def _latest(conn, country: str, as_of: date) -> dict:
    """Select an exact latest timestamp, without mixing snapshots or dates."""
    base = ("source_id='trends.rss' AND country=? "
            "AND substr(collected_at,1,10)<=?")
    stamp = conn.execute(
        "SELECT max(collected_at) FROM source_ingestion_observations WHERE " + base,
        (country, as_of.isoformat())).fetchone()[0]
    if stamp is None:
        return {"country": country, "status": "NO_SNAPSHOT_UNKNOWN", "items": []}
    rows = conn.execute(
        "SELECT query,locale,metric,unit,window_start,window_end,collected_at,"
        "payload_sha256,value,coverage,series_id,granularity "
        "FROM source_ingestion_observations WHERE " + base +
        " AND collected_at=? ORDER BY query LIMIT ?",
        (country, as_of.isoformat(), stamp, MAX_ROWS + 1)).fetchall()
    if len(rows) > MAX_ROWS or not rows:
        return {"country": country, "status": "BOUND_EXCEEDED_OR_INVALID_UNKNOWN", "items": []}
    try:
        moment = datetime.fromisoformat(stamp)
        if moment.utcoffset() is None or moment.utcoffset().total_seconds() != 0:
            raise ValueError("not UTC")
        day = moment.astimezone(timezone.utc).date()
        if day > as_of:
            raise ValueError("future snapshot")
        digests = {row["payload_sha256"] for row in rows}
        if len(digests) != 1 or not all(isinstance(d, str) and re.fullmatch(r"[0-9a-f]{64}", d)
                                        for d in digests):
            raise ValueError("ambiguous snapshot payload")
        seen = set()
        items = []
        for row in rows:
            title = row["query"]
            if (not isinstance(title, str) or not title.strip() or len(title) > 500
                    or not title.isprintable()
                    or row["locale"] != source_ingestion.TREND_LOCALES[country]
                    or row["metric"] != "trending_item_presence" or row["unit"] != "presence"
                    or row["value"] != 1 or row["coverage"] != "feed_items_only"
                    or row["series_id"] != f"google-trends-rss:{country}"
                    or row["granularity"] != "snapshot"
                    or row["window_start"] != day.isoformat() or row["window_end"] != day.isoformat()):
                raise ValueError("invalid snapshot observation")
            normalized = normalize_alias(title)
            if normalized in seen:
                raise ValueError("duplicate term")
            seen.add(normalized)
            items.append({"term": title, "locale": row["locale"], "country": country,
                          "metric": "trending_item_presence", "collected_at": stamp,
                          "payload_sha256": row["payload_sha256"],
                          "verification": "PERSISTED_METADATA_ONLY",
                          "demand_volume": None, "ranking_authorized": False})
    except (ValueError, TypeError, OverflowError):
        return {"country": country, "status": "INVALID_OR_AMBIGUOUS_SNAPSHOT_UNKNOWN", "items": []}
    return {"country": country, "status": "SNAPSHOT_AVAILABLE", "items": items,
            "collected_at": stamp, "freshness_days": (as_of - day).days,
            "coverage": "feed_items_only"}


def _load(db_path: Path, countries, as_of):
    if db_path.is_symlink() or not db_path.is_file():
        raise ValueError("existing State unavailable")
    with closing(sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only=ON")
        conn.execute("BEGIN")
        names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"episodes", "events"} <= names:
            raise ValueError("not a recognized Biblr State")
        if "source_ingestion_observations" not in names:
            return [{"country": c, "status": "NO_SNAPSHOT_UNKNOWN", "items": []} for c in countries]
        return [_latest(conn, c, as_of) for c in countries]


def review(as_of: date, countries, *, db_path: Path, manifest: RegistryManifest | None = None,
           topic: str | None = None, locale: str | None = None, limit: int = 20) -> dict:
    if type(as_of) is not date or type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("invalid report date or limit")
    if (not isinstance(countries, (tuple, list)) or not 1 <= len(countries) <= MAX_MARKETS
            or any(not isinstance(c, str) or c not in source_ingestion.SUPPORTED_TREND_GEOS for c in countries)
            or len(set(countries)) != len(countries)):
        raise ValueError("select up to two supported distinct markets")
    if manifest is not None and not isinstance(manifest, RegistryManifest):
        raise ValueError("invalid registry")
    if topic is None and locale is not None:
        raise ValueError("proposal locale requires a topic")
    if topic is not None:
        topic = briefs._topic_text(topic)
        locale = "pt-BR" if locale is None else locale
        if not isinstance(locale, str) or locale not in LOCALES:
            raise ValueError("unsupported proposal locale")
    markets = _load(db_path, countries, as_of)
    groups = {}
    for market in markets:
        for signal in market["items"]:
            resolved = (manifest.topics.resolve(signal["term"], signal["locale"])
                        if manifest else {"status": "REGISTRY_NOT_PROVIDED", "topic_id": None})
            key = ("topic", resolved["topic_id"]) if resolved["status"] == "MATCHED" else (
                "term", signal["country"], signal["locale"], normalize_alias(signal["term"]))
            group = groups.setdefault(key, {"identity": resolved, "signals": []})
            group["signals"].append(signal)
    cards = []
    for key, group in sorted(groups.items(), key=lambda item: (item[0][0] != "topic", item[0])):
        first = group["signals"][0]
        card = briefs._card(first["term"], [], identity=group["identity"],
                            key=":".join(key), owner_selected=False, scope="TREND_REVIEW_CANDIDATE")
        card["trend_evidence"] = group["signals"]
        card["market_presence"] = [
            {"country": market["country"],
             "status": ("LISTED" if any(s["country"] == market["country"] for s in group["signals"])
                        else "SNAPSHOT_UNAVAILABLE_UNKNOWN" if market["status"] != "SNAPSHOT_AVAILABLE"
                        else "IDENTITY_NOT_RESOLVED_UNKNOWN" if key[0] == "term"
                        else "NOT_LISTED_UNKNOWN")}
            for market in markets
        ]
        cards.append(card)
    owner = None
    if topic is not None:
        owner = briefs._owner_card(topic, locale, manifest, {"candidates": []}, {})
        same = groups.get(("topic", owner["identity"]["topic_id"])) if owner["identity"]["status"] == "MATCHED" else None
        owner["trend_evidence"] = same["signals"] if same else []
        owner["identity_review_candidates"] = [
            {**s, "status": "EXACT_TEXT_ONLY_REVIEW_REQUIRED"}
            for key, group in groups.items() if key[0] == "term"
            for s in group["signals"] if s["locale"] == locale and normalize_alias(s["term"]) == normalize_alias(topic)]
        owner["trend_evidence_status"] = "LINKED_FOR_REVIEW" if same else "UNKNOWN_NO_CURATED_LINK"
    return {
        "schema_version": 1, "mode": "offline_market_trend_opportunities",
        "as_of": as_of.isoformat(), "status": "INSUFFICIENT_DATA",
        "markets": [{**{k: v for k, v in m.items() if k != "items"}, "items_seen": len(m["items"])}
                    for m in markets],
        "discovery": {"total_cards": len(cards), "returned_cards": min(len(cards), limit),
                      "ordering": "canonical_identity_then_exact_market_term_not_ranked",
                      "cards": cards[:limit], "recommendation": None},
        "owner_proposal": owner, "comparison": {"recommended_topic": None, "owner_topic_rejected": False},
        "market_demand": "UNKNOWN", "source_homologated": False,
        "ranking_authorized": False, "recommendation_authorized": False,
        "live_authorized": False, "network_requests": 0,
        "limitations": [
            "RSS lists are censored trending search terms, not absolute demand.",
            "Snapshots may differ in time; no cross-market aggregation or ranking.",
            "Persisted observations are metadata-only, not reverified raw captures.",
            "A missing term or snapshot means unknown, not zero interest.",
        ],
    }
