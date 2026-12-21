"""Read-only opportunity discovery from persisted Trends RSS observations.

Use the existing ingestion contract, not a new collector. Feed membership is
censored search-trend evidence, not absolute demand or an editorial rank.
"""
from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import re
import sqlite3

from . import country_opportunities as briefs, opportunity_evidence, source_ingestion
from .intelligence_registry import normalize_alias, LOCALES
from .registry_reporting import RegistryManifest

MAX_MARKETS = 2
MAX_ROWS = 500
DEFAULT_LOOKBACK_DAYS = 14
MAX_LOOKBACK_DAYS = 30


def _snapshot(conn, country: str, stamp: str | None, as_of: date) -> dict:
    """Validate one exact persisted snapshot without mixing time or payload."""
    if stamp is None:
        return {"country": country, "status": "NO_SNAPSHOT_UNKNOWN", "items": []}
    rows = conn.execute(
        "SELECT query,locale,metric,unit,window_start,window_end,collected_at,"
        "payload_sha256,value,coverage,series_id,granularity "
        "FROM source_ingestion_observations WHERE source_id='trends.rss' "
        "AND country=? AND collected_at=? ORDER BY query LIMIT ?",
        (country, stamp, MAX_ROWS + 1)).fetchall()
    if len(rows) > MAX_ROWS or not rows:
        return {"country": country, "status": "BOUND_EXCEEDED_OR_INVALID_UNKNOWN", "items": []}
    try:
        moment = datetime.fromisoformat(stamp)
        if (moment.utcoffset() is None or moment.utcoffset().total_seconds() != 0
                or moment.isoformat(timespec="seconds") != stamp):
            raise ValueError("not canonical UTC timestamp")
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


def _latest(conn, country: str, as_of: date) -> dict:
    stamp = conn.execute(
        "SELECT max(collected_at) FROM source_ingestion_observations "
        "WHERE source_id='trends.rss' AND country=? AND substr(collected_at,1,10)<=?",
        (country, as_of.isoformat())).fetchone()[0]
    return _snapshot(conn, country, stamp, as_of)


def _daily(conn, country: str, start: date, as_of: date, latest: dict) -> list[dict]:
    """One most recent *persisted* observation snapshot per UTC date.

    Do not fill gaps, fall back after ambiguity, or treat repeated collection
    of unchanged payloads as additional independent evidence.
    """
    days = [(start + timedelta(days=i)).isoformat()
            for i in range((as_of - start).days + 1)]
    placeholders = ",".join("?" for _ in days)
    stamps = conn.execute(
        "SELECT substr(collected_at,1,10) AS day, max(collected_at) AS stamp "
        "FROM source_ingestion_observations WHERE source_id='trends.rss' AND country=? "
        f"AND substr(collected_at,1,10) IN ({placeholders}) GROUP BY day ORDER BY day",
        (country, *days)).fetchall()
    by_day = {row["day"]: row["stamp"] for row in stamps}
    result = []
    for day in days:
        stamp = by_day.get(day)
        snapshot = (latest if stamp is not None and latest.get("collected_at") == stamp
                    else _snapshot(conn, country, stamp, as_of))
        result.append({"day": day, "status": snapshot["status"], "items": snapshot["items"]})
    return result


def _load(db_path: Path, countries, start: date, as_of: date):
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
            markets = [{"country": c, "status": "NO_SNAPSHOT_UNKNOWN", "items": []} for c in countries]
            history = {c: [{"day": (start + timedelta(days=i)).isoformat(),
                            "status": "NO_SNAPSHOT_UNKNOWN", "items": []}
                           for i in range((as_of - start).days + 1)] for c in countries}
            return markets, history
        markets = [_latest(conn, c, as_of) for c in countries]
        history = {m["country"]: _daily(conn, m["country"], start, as_of, m) for m in markets}
        return markets, history


def _identity(signal: dict, manifest) -> tuple[tuple, dict]:
    resolved = (manifest.topics.resolve(signal["term"], signal["locale"])
                if manifest else {"status": "REGISTRY_NOT_PROVIDED", "topic_id": None})
    key = ("topic", resolved["topic_id"]) if resolved["status"] == "MATCHED" else (
        "term", signal["country"], signal["locale"], normalize_alias(signal["term"]))
    return key, resolved


def _history_index(history, manifest):
    """Index day and payload per exact market/curated identity only once."""
    coverage, listings, representatives = {}, {}, {}
    for country, days in history.items():
        valid = [day for day in days if day["status"] == "SNAPSHOT_AVAILABLE"]
        missing = [day["day"] for day in days if day["status"] == "NO_SNAPSHOT_UNKNOWN"]
        invalid = [day["day"] for day in days
                   if day["status"] not in {"SNAPSHOT_AVAILABLE", "NO_SNAPSHOT_UNKNOWN"}]
        coverage[country] = {
            "country": country, "valid_persisted_snapshot_days": len(valid),
            "missing_snapshot_dates": missing, "invalid_snapshot_dates": invalid,
            "valid_snapshot_dates": [day["day"] for day in valid],
            "coverage": "feed_items_only",
        }
        for day in valid:
            for signal in day["items"]:
                key, resolved = _identity(signal, manifest)
                # Multiple curated aliases on one date count only once.
                listings.setdefault((country, key), {})[day["day"]] = signal["payload_sha256"]
                # Retain one representative per market and identity. On an
                # equal timestamp, keep the first term in validated query order.
                pair = (country, key)
                previous = representatives.get(pair)
                if previous is None or signal["collected_at"] > previous[0]["collected_at"]:
                    representatives[pair] = (signal, resolved)
    return coverage, listings, representatives


def _temporal(key: tuple | None, coverage, listings) -> list[dict]:
    results = []
    for country, counts in coverage.items():
        valid = counts["valid_persisted_snapshot_days"]
        resolved = key is not None and (key[0] == "topic" or key[1] == country)
        observed = listings.get((country, key), {}) if resolved else {}
        dates = sorted(observed)
        payloads = len(set(observed.values()))
        if not resolved:
            status = "IDENTITY_NOT_RESOLVED_UNKNOWN"
        elif not valid:
            status = "NO_VALID_SNAPSHOT_UNKNOWN"
        elif not dates:
            status = "NO_LISTING_OBSERVED_UNKNOWN"
        elif len(dates) == 1:
            status = "SINGLE_LISTING_DAY"
        elif payloads == 1:
            status = "MULTIPLE_LISTING_DAYS_SAME_PAYLOAD"
        else:
            status = "MULTIPLE_LISTING_DAYS_DISTINCT_PAYLOADS"
        results.append({
            "country": country, "identity_scope": (
                "CURATED_TOPIC" if resolved and key[0] == "topic" else
                "EXACT_MARKET_TERM_ONLY" if resolved else "UNRESOLVED"),
            "status": status,
            "valid_persisted_snapshot_days": valid,
            "listed_dates": dates if resolved else None,
            "listing_day_count": len(dates) if resolved else None,
            "distinct_listing_payloads": payloads if resolved else None,
            "not_listed_snapshot_days_unknown": valid - len(dates) if resolved else None,
            "days_without_valid_snapshot_unknown": (
                len(counts["missing_snapshot_dates"]) + len(counts["invalid_snapshot_dates"])),
            "demand_volume": None, "consistent_demand": "UNKNOWN",
            "ranking_authorized": False,
        })
    return results


def review(as_of: date, countries, *, db_path: Path, manifest: RegistryManifest | None = None,
           topic: str | None = None, locale: str | None = None, limit: int = 20,
           lookback_days: int = DEFAULT_LOOKBACK_DAYS,
           observations_path: opportunity_evidence.ObservationPaths = None, pilot_db: Path | None = None,
           pilot_as_of: date | None = None, include_historical: bool = False) -> dict:
    if type(as_of) is not date or type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("invalid report date or limit")
    if type(lookback_days) is not int or not 1 <= lookback_days <= MAX_LOOKBACK_DAYS:
        raise ValueError("lookback days must be 1 to 30")
    if type(include_historical) is not bool:
        raise ValueError("invalid historical discovery flag")
    start = as_of - timedelta(days=lookback_days - 1)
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
    # The receipt stored in this State is opt-in; never reopen the pilot or
    # guess its date. A separate private existing State can be supplied.
    if pilot_as_of is not None and pilot_db is None:
        pilot_db = db_path
    evidence_index, evidence_summary, owner_series_review = opportunity_evidence.build_index(
        manifest=manifest, as_of=as_of, countries=countries,
        observations_path=observations_path, pilot_db=pilot_db, pilot_as_of=pilot_as_of,
        owner_query=(topic, locale) if topic is not None else None)
    markets, history = _load(db_path, countries, start, as_of)
    coverage, listings, representatives = _history_index(history, manifest)
    groups = {}
    for market in markets:
        for signal in market["items"]:
            key, resolved = _identity(signal, manifest)
            group = groups.setdefault(key, {"identity": resolved, "signals": []})
            group["signals"].append(signal)
    historical = {}
    if include_historical:
        for (_, key), (signal, resolved) in representatives.items():
            if key not in groups:
                group = historical.setdefault(key, {"identity": resolved, "signals": []})
                group["signals"].append(signal)
    cards = []
    # Latest persisted candidates first; canonical identity then exact term
    # within each partition. This is deterministic presentation, not rank.
    ordered = sorted(groups.items(), key=lambda item: (item[0][0] != "topic", item[0]))
    ordered += sorted(historical.items(), key=lambda item: (item[0][0] != "topic", item[0]))
    for key, group in ordered[:limit]:
        historical_only = key in historical
        first = group["signals"][0]
        card = briefs._card(first["term"], [], identity=group["identity"],
                            key=":".join(key), owner_selected=False,
                            scope=("HISTORICAL_TREND_REVIEW_CANDIDATE" if historical_only
                                   else "TREND_REVIEW_CANDIDATE"))
        card["trend_evidence"] = [] if historical_only else group["signals"]
        if include_historical:
            card["historical_listing_evidence"] = group["signals"] if historical_only else []
        card["temporal_presence"] = _temporal(key, coverage, listings)
        card["research_evidence"] = opportunity_evidence.for_identity(evidence_index, card["identity"])
        card["market_presence"] = [
            {"country": market["country"],
             "status": ("LISTED" if any(s["country"] == market["country"] for s in card["trend_evidence"])
                        else "SNAPSHOT_UNAVAILABLE_UNKNOWN" if market["status"] != "SNAPSHOT_AVAILABLE"
                        else "IDENTITY_NOT_RESOLVED_UNKNOWN" if key[0] == "term" and key[1] != market["country"]
                        else "NOT_LISTED_UNKNOWN")}
            for market in markets
        ]
        cards.append(card)
    owner = None
    if topic is not None:
        owner = briefs._owner_card(topic, locale, manifest, {"candidates": []}, {})
        same = groups.get(("topic", owner["identity"]["topic_id"])) if owner["identity"]["status"] == "MATCHED" else None
        owner["trend_evidence"] = same["signals"] if same else []
        historical_match = (historical.get(("topic", owner["identity"]["topic_id"]))
                            if owner["identity"]["status"] == "MATCHED" else None)
        owner["matches_discovered_candidate_id"] = owner["candidate_id"] if same or historical_match else None
        if include_historical:
            owner["historical_listing_evidence"] = historical_match["signals"] if historical_match else []
        owner["research_evidence"] = opportunity_evidence.for_identity(evidence_index, owner["identity"])
        owner["historical_exact_query_review_series"] = owner_series_review
        owner["identity_review_candidates"] = [
            {**s, "status": "EXACT_TEXT_ONLY_REVIEW_REQUIRED"}
            for key, group in groups.items() if key[0] == "term"
            for s in group["signals"] if s["locale"] == locale and normalize_alias(s["term"]) == normalize_alias(topic)]
        owner_key = (("topic", owner["identity"]["topic_id"])
                     if owner["identity"]["status"] == "MATCHED" else None)
        owner["temporal_presence"] = _temporal(owner_key, coverage, listings)
        owner["historical_exact_text_review_candidates"] = []
        if owner_key is None:
            # Text equality may help someone curate a new topic; do not
            # attach ambiguous or unregistered terms to the owner's topic.
            for country in countries:
                exact_key = ("term", country, locale, normalize_alias(topic))
                if (country, exact_key) in listings:
                    signal = next(row for row in _temporal(exact_key, coverage, listings)
                                  if row["country"] == country)
                    owner["historical_exact_text_review_candidates"].append({
                        **signal, "match_kind": "EXACT_TEXT_ONLY_NOT_TOPIC_IDENTITY",
                        "identity_review_required": True})
        owner["trend_evidence_status"] = (
            "LINKED_FOR_REVIEW" if same else
            "HISTORICAL_LISTING_LINKED_FOR_REVIEW" if any(
                row["listing_day_count"] for row in owner["temporal_presence"]) else
            "UNKNOWN_NO_CURATED_LINK")
        # The shared card helper also serves the Wikimedia page workflow.
        # Do not report a page-specific evidence status for the RSS mode.
        owner["evidence_status"] = (
            "CANONICAL_TREND_ITEMS_LISTED" if same else
            "HISTORICAL_CANONICAL_TREND_LISTING" if
            owner["trend_evidence_status"] == "HISTORICAL_LISTING_LINKED_FOR_REVIEW" else
            "NO_CANONICAL_TREND_EVIDENCE_UNKNOWN" if owner_key is not None else
            "TOPIC_IDENTITY_REVIEW_REQUIRED")
    return {
        "schema_version": 1, "mode": "offline_market_trend_opportunities",
        "as_of": as_of.isoformat(), "status": "INSUFFICIENT_DATA",
        "markets": [{**{k: v for k, v in m.items() if k != "items"}, "items_seen": len(m["items"])}
                    for m in markets],
        "temporal_window": {"start_utc": start.isoformat(), "end_utc": as_of.isoformat(),
                            "days": lookback_days,
                            "snapshot_selection": "latest_persisted_per_utc_day",
                            "window_semantics": "snapshot_selection_not_complete_day_coverage",
                            "market_coverage": list(coverage.values()),
                            "consistent_demand": "UNKNOWN"},
        "research_evidence_summary": evidence_summary,
        "discovery": {"total_cards": len(groups) + len(historical), "returned_cards": len(cards),
                      "ordering": ("latest_persisted_first_then_historical_only_not_ranked"
                                   if include_historical else "canonical_identity_then_exact_market_term_not_ranked"),
                      **({"latest_persisted_candidate_count": len(groups),
                          "historical_only_candidate_count": len(historical)}
                         if include_historical else {}),
                      "cards": cards, "recommendation": None},
        "owner_proposal": owner, "comparison": {"recommended_topic": None, "owner_topic_rejected": False},
        "market_demand": "UNKNOWN", "source_homologated": False,
        "ranking_authorized": False, "recommendation_authorized": False,
        "live_authorized": False, "network_requests": 0,
        "limitations": [
            "RSS lists are censored trending search terms, not absolute demand.",
            "Snapshots may differ in time; no cross-market aggregation or ranking.",
            "Persisted observations are metadata-only, not reverified raw captures.",
            "A missing term or snapshot means unknown, not zero interest.",
            "One saved snapshot per date is not full-day feed coverage.",
            "Daily feed membership is descriptive; repeated payloads and distinct payloads "
            "do not prove independent observations, momentum or consistent demand.",
            "Latest persisted observation may differ from the latest transport attempt; "
            "same-day identical payloads can be deduplicated by ingestion.",
            "Optional research evidence is linked only by curated identity; bibliography "
            "and edition attention are not market demand.",
            "Relative-interest series remain independent by exact source, term, market, "
            "locale, window and payload; structural comparability is not source approval.",
        ],
    }
