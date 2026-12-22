"""Offline evidence projection for the existing two-way opportunity brief.

Receipt verification and registry readiness remain the authorities for their
respective technical contracts. A comparable sequence is not a score, source
homologation, market demand volume, or proof of candidate relevance.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import median

from . import registry_reporting, source_pilot, source_pilot_diagnostics
from .wikimedia_observations import PROJECT_LOCALES
from .published_search_observations import SOURCE_ID as PUBLISHED_SOURCE, METRIC as PUBLISHED_METRIC, UNIT as PUBLISHED_UNIT

# Only metrics whose semantics already have an implemented adapter. Do not
# infer a new provider's units from a caller-supplied metric string.
MAX_OBSERVATION_BUNDLES = 4
ObservationPaths = Path | list[Path] | tuple[Path, ...] | None

SERIES_METRICS = {
    ("trends.csv", "relative_search_interest", "index_0_100"): "RELATIVE_SEARCH_INTEREST",
    ("wikimedia.pageviews", "pageviews_user_all_access", "views"): "EDITION_ATTENTION",
    (PUBLISHED_SOURCE, PUBLISHED_METRIC, PUBLISHED_UNIT): "PUBLISHED_MONTHLY_SEARCH_ESTIMATE",
}


def _complete_window(row) -> bool:
    if row.granularity == "day":
        return row.window_start == row.window_end
    if row.granularity == "week":
        return (row.window_end - row.window_start).days == 6
    if row.granularity == "month":
        return (row.window_start.day == 1
                and (row.window_end + timedelta(days=1)).day == 1
                and row.window_start.month == row.window_end.month
                and row.window_start.year == row.window_end.year)
    return False


def _value_valid(row, kind) -> bool:
    if kind == "RELATIVE_SEARCH_INTEREST":
        return row.country != "ZZ" and row.value is not None and 0 <= row.value <= 100
    if kind == "EDITION_ATTENTION":
        return row.country == "ZZ" and type(row.value) is int and row.value >= 0
    if kind == "PUBLISHED_MONTHLY_SEARCH_ESTIMATE":
        return (row.country in {"BR", "US"} and row.locale == "en" and row.granularity == "month"
                and row.coverage == "unknown"
                and type(row.value) is int and 0 <= row.value <= 2**63 - 1)
    return False


# Descriptive review windows, not calibrated demand/seasonality thresholds.
# Compare the latest two equal-length groups of completed periods in one
# export. Never combine normalized indices from distinct captures.
INTEREST_COMPARISON_PERIODS = {"day": 14, "week": 4, "month": 6}


def _interest_slice(rows) -> dict:
    values = [row.value for row, _ in rows]
    typical = median(values)
    peak = max(values)
    return {
        "start": rows[0][0].window_start.isoformat(),
        "end": rows[-1][0].window_end.isoformat(),
        "period_count": len(values),
        "median_index": typical,
        "min_index": min(values),
        "max_index": peak,
        "periods_at_max_index": values.count(peak),
        "peak_minus_median_index_points": round(peak - typical, 6),
        "zero_index_periods": values.count(0),
        "positive_index_periods": sum(value > 0 for value in values),
    }


def _interest_profile(ordered, *, kind: str, structural: bool, as_of: date) -> dict:
    """Describe a single relative-index export; never infer market demand."""
    if kind != "RELATIVE_SEARCH_INTEREST":
        return {"status": "NOT_APPLICABLE", "consistent_demand": "UNKNOWN"}
    span = INTEREST_COMPARISON_PERIODS.get(ordered[0][0].granularity)
    profile = {
        "status": "NOT_COMPARABLE" if not structural else "INSUFFICIENT_PERIODS",
        "comparison_scope": "WITHIN_ONE_EXPORT_ONLY",
        "periods_per_window": span,
        "minimum_periods": 2 * span if span is not None else None,
        "latest_window_end_age_days": (as_of - ordered[-1][0].window_end).days if structural else None,
        "previous_window": None,
        "latest_window": None,
        "median_change_index_points": None,
        "consistent_demand": "UNKNOWN",
        "ranking_authorized": False,
    }
    if not structural or span is None or len(ordered) < 2 * span:
        return profile
    previous = _interest_slice(ordered[-2 * span:-span])
    latest = _interest_slice(ordered[-span:])
    profile.update(
        status="DESCRIPTIVE_COMPARISON_AVAILABLE",
        previous_window=previous,
        latest_window=latest,
        median_change_index_points=round(latest["median_index"] - previous["median_index"], 6),
    )
    return profile



def _published_estimate_profile(ordered, *, kind: str, structural: bool, as_of: date) -> dict:
    """Descriptive, separately labeled third-party estimates, not measured demand."""
    if kind != "PUBLISHED_MONTHLY_SEARCH_ESTIMATE":
        return {"status": "NOT_APPLICABLE", "consistent_demand": "UNKNOWN"}
    span = INTEREST_COMPARISON_PERIODS["month"]
    profile = {"status": "NOT_COMPARABLE" if not structural else "INSUFFICIENT_PERIODS",
               "comparison_scope": "WITHIN_ONE_PUBLISHED_SNAPSHOT_ONLY",
               "periods_per_window": span, "minimum_periods": 2 * span,
               "latest_window_end_age_days": (as_of - ordered[-1][0].window_end).days if structural else None,
               "previous_window": None, "latest_window": None,
               "median_change_estimated_searches": None, "consistent_demand": "UNKNOWN",
               "source_homologated": False, "source_rights_verified": False,
               "ranking_authorized": False}
    if not structural or len(ordered) != 2 * span:
        return profile
    def describe(group):
        points = [row.value for row, _ in group]
        return {"start": group[0][0].window_start.isoformat(),
                "end": group[-1][0].window_end.isoformat(), "period_count": len(points),
                "median_estimated_searches": median(points),
                "min_estimated_searches": min(points), "max_estimated_searches": max(points),
                "positive_estimate_periods": sum(value > 0 for value in points)}
    old, latest = describe(ordered[:span]), describe(ordered[span:])
    profile.update(status="DESCRIPTIVE_ESTIMATE_COMPARISON_AVAILABLE",
                   previous_window=old, latest_window=latest,
                   median_change_estimated_searches=latest["median_estimated_searches"] - old["median_estimated_searches"])
    return profile




def _series(rows, *, verification: str, as_of: date) -> dict:
    """Only compare exact source/query/market/locale/unit/export/granularity."""
    first = rows[0][0]
    kind = SERIES_METRICS.get((first.source_id, first.metric, first.unit), "UNCLASSIFIED")
    ordered = sorted(rows, key=lambda item: item[0].window_start)
    problems = set()
    if len(ordered) < 2:
        problems.add("INSUFFICIENT_WINDOWS")
    if kind == "UNCLASSIFIED":
        problems.add("UNSUPPORTED_METRIC_SEMANTICS")
    if kind == "PUBLISHED_MONTHLY_SEARCH_ESTIMATE" and len(ordered) != 12:
        problems.add("INCOMPLETE_PUBLISHED_SNAPSHOT")
    previous = None
    for observation, readiness in ordered:
        if not _value_valid(observation, kind):
            problems.add("MISSING_OR_INVALID_VALUE")
        if not _complete_window(observation):
            problems.add("INCOMPATIBLE_WINDOW")
        if (observation.collected_at.astimezone(timezone.utc).date() > as_of
                or observation.window_end >= observation.collected_at.astimezone(timezone.utc).date()):
            problems.add("INCOMPLETE_OR_FUTURE_WINDOW")
        if previous is not None and (observation.window_start - previous.window_end).days != 1:
            problems.add("GAP_OR_OVERLAP")
        previous = observation
    structural = not problems

    from .temporal_classification import classify_temporal

    temporal = {
        "status": "INSUFFICIENT_DATA",
        "classifications": [],
        "experimental": True,
        "predicted_views": None,
        "recommendation": None,
        "reason": "UNSUPPORTED_OR_INCOMPLETE_SERIES",
    }

    if (
        structural
        and kind == "RELATIVE_SEARCH_INTEREST"
        and first.source_id == "trends.csv"
        and first.granularity == "month"
        and first.country != "ZZ"
    ):
        current_month = as_of.replace(day=1)
        last_month = current_month - timedelta(days=1)

        if ordered[-1][0].window_end != last_month:
            temporal["reason"] = "STALE_OR_INCOMPLETE_MONTH"
        else:
            temporal = classify_temporal(
                [
                    (
                        row.window_start.strftime("%Y-%m"),
                        row.value,
                    )
                    for row, _ in ordered
                ],
                source_id=first.source_id,
                market=first.country,
                term=first.query,
            )

    temporal["source_homologated"] = False
    temporal["ranking_authorized"] = False
    temporal["series_combined"] = False
    temporal["payload_sha256"] = first.payload_sha256
    temporal["verification"] = verification

    return {
        "source_id": first.source_id, "query": first.query,
        "country": first.country, "locale": first.locale,
        "metric": first.metric, "unit": first.unit, "signal_kind": kind,
        "series_id": first.series_id, "granularity": first.granularity,
        "payload_sha256": first.payload_sha256,
        "collected_at": first.collected_at.astimezone(timezone.utc).isoformat(),
        "verification": verification, "period_count": len(ordered),
        "data_review_required": True,
        "temporal_classification": temporal,
        "comparability": "STRUCTURALLY_COMPARABLE" if structural else "NOT_COMPARABLE",
        "comparability_blockers": sorted(problems),
        "relative_interest_profile": _interest_profile(
            ordered, kind=kind, structural=structural, as_of=as_of),
        "published_estimate_profile": _published_estimate_profile(
            ordered, kind=kind, structural=structural, as_of=as_of),
        "metadata_eligible_count": sum(r["status"] == "METADATA_ELIGIBLE" for _, r in ordered),
        "readiness_reasons": sorted({reason for _, r in ordered for reason in r["reasons"]}),
        "points": [{"start": row.window_start.isoformat(), "end": row.window_end.isoformat(),
                    "value": row.value, "coverage": row.coverage,
                    "metadata_status": readiness["status"]} for row, readiness in ordered],
        "ranking_authorized": False,
        "actual_audience_market": None,
    }


def _add_series(index, rows, readiness, *, verification, as_of, countries,
                expected_topic=None, bundle_sha256=None, owner_query=None,
                owner_review=None) -> int:
    grouped = defaultdict(list)
    review_groups = defaultdict(list)
    unattached = 0
    scoped_countries = {*countries, "ZZ"}
    for row, ready in zip(rows, readiness["observations"], strict=True):
        topic_id = ready["topic_id"]
        if (ready["topic_resolution"]["status"] != "MATCHED"
                or (expected_topic is not None and topic_id != expected_topic)
                or row.country not in scoped_countries):
            unattached += 1
            # Literal query evidence can be inspected without making an
            # ambiguous or new topic a canonical match. Only the owner's
            # exact text and locale, selected market, and implemented
            # national search-series semantics qualify. Exclude future
            # captures from an as-of review, and never use pilot aliases.
            if (owner_review is not None and owner_query == (row.query, row.locale)
                    and row.country in countries and row.country != "ZZ"
                    and ready["topic_resolution"]["status"] in {"UNRESOLVED", "AMBIGUOUS"}
                    and SERIES_METRICS.get((row.source_id, row.metric, row.unit))
                    in {"RELATIVE_SEARCH_INTEREST", "PUBLISHED_MONTHLY_SEARCH_ESTIMATE"}
                    and row.collected_at.astimezone(timezone.utc).date() <= as_of):
                key = (*row.comparable_series(), row.payload_sha256,
                       row.collected_at.astimezone(timezone.utc).isoformat())
                review_groups[key].append((row, ready))
            continue
        # Even a reused series_id cannot merge different exports or captures.
        key = (topic_id, *row.comparable_series(), row.payload_sha256,
               row.collected_at.astimezone(timezone.utc).isoformat())
        grouped[key].append((row, ready))
    for key, group in sorted(grouped.items()):
        series = _series(group, verification=verification, as_of=as_of)
        series["observation_bundle_sha256"] = bundle_sha256
        index[key[0]]["temporal_series"].append(series)
    for _, group in sorted(review_groups.items()):
        series = _series(group, verification=verification, as_of=as_of)
        series.update(observation_bundle_sha256=bundle_sha256,
                      match_kind="EXACT_QUERY_ONLY_NOT_TOPIC_IDENTITY",
                      identity_review_required=True)
        owner_review.append(series)
    return unattached


def _new_entry():
    return {"bibliography": [], "temporal_series": []}


def _pilot_observations(converted):
    # Already validated by receipt verifier from original Wikimedia bytes.
    from .intelligence_registry import Observation
    return tuple(Observation(**{**row,
        "window_start": date.fromisoformat(row["window_start"]),
        "window_end": date.fromisoformat(row["window_end"]),
        "collected_at": datetime.fromisoformat(row["collected_at"])})
        for row in converted["observations"])


def _load_bundles(paths: ObservationPaths):
    """Load separate bounded bundles without splicing or counting an export twice."""
    if paths is None:
        return []
    paths = paths if isinstance(paths, (list, tuple)) else [paths]
    if not 1 <= len(paths) <= MAX_OBSERVATION_BUNDLES:
        raise ValueError("select one to four observation bundles")
    loaded = {}
    prior_exports = set()
    total = 0
    for path in paths:
        rows, digest = registry_reporting.load_observations(path)
        if digest in loaded:
            raise ValueError("duplicate observation bundle")
        # A repeated original payload/query/market is not independent evidence
        # even if someone changed the series ID, capture timestamp or JSON.
        exports = {(r.source_id, r.country, r.locale, r.query, r.metric, r.unit,
                    r.granularity, r.payload_sha256) for r in rows}
        if prior_exports.intersection(exports):
            raise ValueError("repeated export identity across observation bundles")
        prior_exports.update(exports)
        total += len(rows)
        if total > registry_reporting.MAX_ROWS:
            raise ValueError("combined observation rows exceed limit")
        loaded[digest] = rows
    return sorted(loaded.items())


def build_index(*, manifest, as_of: date, countries, observations_path: ObservationPaths = None,
                pilot_db: Path | None = None, pilot_as_of: date | None = None,
                owner_query: tuple[str, str] | None = None):
    """Return linked evidence and separately reviewable literal owner-query series."""
    if (pilot_db is None) != (pilot_as_of is None):
        raise ValueError("pilot database and pilot date must be supplied together")
    if (observations_path is not None or pilot_db is not None) and manifest is None:
        raise ValueError("evidence linking requires curated topic registry")
    if pilot_as_of is not None and (type(pilot_as_of) is not date or pilot_as_of > as_of):
        raise ValueError("pilot date must not follow report date")
    index = defaultdict(_new_entry)
    owner_review = []
    summary = {"observation_bundle_sha256": None, "observation_bundle_sha256s": [],
               "observation_rows": 0,
               "unattached_observation_rows": 0, "pilot_receipt_status": "NOT_PROVIDED",
               "pilot_captures": 0, "unattached_pilot_captures": 0,
               "unattached_pilot_observation_rows": 0,
               "source_homologated": False, "ranking_authorized": False}
    bundles = _load_bundles(observations_path)
    summary["observation_bundle_sha256s"] = [digest for digest, _ in bundles]
    if len(bundles) == 1:
        summary["observation_bundle_sha256"] = bundles[0][0]
    for digest, rows in bundles:
        readiness = registry_reporting.build_registry_readiness(
            manifest, rows, observations_sha256=digest, as_of=as_of)
        summary["observation_rows"] += len(rows)
        summary["unattached_observation_rows"] += _add_series(
            index, rows, readiness, verification="LOCAL_MANIFEST_METADATA_ONLY",
            as_of=as_of, countries=countries, bundle_sha256=digest,
            owner_query=owner_query, owner_review=owner_review)
    if pilot_db is not None:
        receipt = source_pilot_diagnostics.verify_receipt(
            pilot_as_of, db_path=pilot_db, include_evidence=True)
        plan = source_pilot.build_plan(pilot_as_of, second_source=source_pilot.CROSSREF)
        requests = {r.id: r for r in plan.requests}
        wiki_by_topic = {r.topic_id: r for r in plan.requests if r.source_id == source_pilot.WIKI}
        summary.update(pilot_receipt_status=receipt["status"],
                       pilot_captures=receipt["verified_successful_captures"])
        for capture in receipt["captures"]:
            request = requests[capture["id"]]
            evidence = capture["evidence"]
            wiki = wiki_by_topic[request.topic_id]
            identity = manifest.topics.resolve(wiki.term, PROJECT_LOCALES[wiki.edition])
            capture_day = datetime.fromisoformat(evidence["captured_at"]).date()
            # The plan pairs the two queries; a DOI title is not identity or
            # relevance proof. No guessing aliases, even for a built-in pilot.
            if identity["status"] != "MATCHED" or capture_day > as_of:
                summary["unattached_pilot_captures"] += 1
                continue
            topic_id = identity["topic_id"]
            if request.source_id == source_pilot.CROSSREF:
                index[topic_id]["bibliography"].append({
                    "source_id": request.source_id, "query": request.term,
                    "capture_sha256": evidence["capture_sha256"],
                    "request_sha256": evidence["request_sha256"],
                    "payload_sha256": evidence["payload_sha256"],
                    "captured_at": evidence["captured_at"],
                    "verification": "NORMALIZED_RECEIPT_VERIFIED_RAW_NOT_RETAINED",
                    "relevance": "REVIEW_REQUIRED",
                    "market": None, "ranking_authorized": False,
                    "records": evidence["converted"],
                })
            else:
                rows = _pilot_observations(evidence["converted"])
                readiness = registry_reporting.build_registry_readiness(manifest, rows, as_of=as_of)
                summary["unattached_pilot_observation_rows"] += _add_series(
                    index, rows, readiness, verification="RAW_RECEIPT_REVERIFIED",
                    as_of=as_of, countries=countries, expected_topic=topic_id)
    return dict(index), summary, owner_review


def for_identity(index: dict, identity: dict) -> dict:
    entry = index.get(identity.get("topic_id"), {}) if identity["status"] == "MATCHED" else {}
    bibliography = entry.get("bibliography", [])
    series = entry.get("temporal_series", [])
    return {
        "bibliography": bibliography,
        "bibliographic_candidate_count": len({
            record["doi"].casefold() for group in bibliography for record in group["records"]}),
        "temporal_series": series,
        "factual_feasibility": "RELEVANCE_REVIEW_REQUIRED" if bibliography else "UNKNOWN",
        "demand": "REVIEW_REQUIRED" if any(
            s["signal_kind"] == "RELATIVE_SEARCH_INTEREST" for s in series) else "UNKNOWN",
        "ranking_authorized": False,
    }
