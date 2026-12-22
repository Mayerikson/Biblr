"""Deterministic editorial opportunity assessment contracts.

This module scores evidence-backed editorial opportunities, not channels or
probabilities of virality. Source adapters must normalize each dimension
within a documented comparable series before passing it here.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


WEIGHTS_VERSION = "editorial-opportunity-weights-v0.1"
DIMENSION_WEIGHTS = {
    "demand": 20,
    "momentum": 15,
    "attention": 15,
    "audience_fit": 15,
    "editorial_gap": 10,
    "competition": 10,
    "timing": 5,
    "production_feasibility": 5,
    "factual_feasibility": 5,
}
REQUIRED_DIMENSIONS = frozenset({"demand", "audience_fit"})
ISOLATED_PROVIDER_IDS = frozenset({"youtube_api", "youtube_analytics_api"})
SOURCE_POLICIES = frozenset({
    "cross_source_composable",
    "manual_qualitative",
    "isolated",
    "not_approved",
})
CONFIDENCE_LEVELS = frozenset({"A", "B", "C", "D", "UNKNOWN"})
EXPERIMENT_REQUIRED = frozenset({
    "experiment_id", "topic_id", "hypothesis", "target_audience", "market",
    "locale", "format", "independent_variable", "control", "variant",
    "primary_metric", "minimum_effect", "duration_days", "minimum_sample",
    "stop_rule", "decision_rule",
})


class EditorialOpportunityError(ValueError):
    """Invalid editorial opportunity or experiment record."""


def _non_empty_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EditorialOpportunityError(f"{field} deve ser texto não vazio")
    return value.strip()


def _score(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EditorialOpportunityError(f"{field} deve ser número entre 0 e 100")
    if not 0 <= value <= 100:
        raise EditorialOpportunityError(f"{field} deve ser número entre 0 e 100")
    return float(value)


def assess_topic(
    topic: str,
    dimensions: Mapping[str, Mapping[str, Any]],
    *,
    owner_selected: bool = False,
    evidence_confidence: str = "UNKNOWN",
    source_coverage: float | None = None,
    isolated_signals: Sequence[Mapping[str, Any]] = (),
    minimum_weight_coverage: float = 0.60,
) -> dict[str, Any]:
    """Return an explainable opportunity index or INSUFFICIENT_DATA.

    Dimensions contain already-normalized scores. Adapters preserve source,
    market and period comparability. Isolated platform metrics are returned
    separately and never enter the composite. No recommendation or success
    probability is calculated here.
    """
    topic = _non_empty_text(topic, "topic")
    if not isinstance(dimensions, Mapping):
        raise EditorialOpportunityError("dimensions deve ser um objeto")
    if not isinstance(owner_selected, bool):
        raise EditorialOpportunityError("owner_selected deve ser boolean")
    if not isinstance(evidence_confidence, str) or evidence_confidence not in CONFIDENCE_LEVELS:
        raise EditorialOpportunityError("evidence_confidence inválida")
    if source_coverage is not None:
        source_coverage = _score(source_coverage, "source_coverage")
    if isinstance(minimum_weight_coverage, bool):
        raise EditorialOpportunityError("minimum_weight_coverage inválido")
    minimum_weight_coverage = _score(
        minimum_weight_coverage * 100, "minimum_weight_coverage"
    ) / 100
    if not isinstance(isolated_signals, Sequence) or isinstance(isolated_signals, (str, bytes)):
        raise EditorialOpportunityError("isolated_signals deve ser uma lista")
    if any(not isinstance(item, Mapping) for item in isolated_signals):
        raise EditorialOpportunityError("cada isolated_signal deve ser um objeto")

    unknown = set(dimensions) - set(DIMENSION_WEIGHTS)
    if unknown:
        raise EditorialOpportunityError(
            f"dimensões desconhecidas: {', '.join(sorted(unknown))}"
        )

    normalized: dict[str, dict[str, Any]] = {}
    for name, record in dimensions.items():
        if not isinstance(record, Mapping):
            raise EditorialOpportunityError(f"{name} deve ser um objeto")
        value = _score(record.get("score"), f"{name}.score")
        count = record.get("evidence_count")
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise EditorialOpportunityError(f"{name}.evidence_count deve ser inteiro positivo")
        source_ids = record.get("source_ids")
        if (
            not isinstance(source_ids, Sequence)
            or isinstance(source_ids, (str, bytes))
            or not source_ids
            or any(not isinstance(item, str) or not item.strip() for item in source_ids)
        ):
            raise EditorialOpportunityError(f"{name}.source_ids deve conter referências")
        provider_ids = record.get("provider_ids")
        if (
            not isinstance(provider_ids, Sequence)
            or isinstance(provider_ids, (str, bytes))
            or not provider_ids
            or any(not isinstance(item, str) or not item.strip() for item in provider_ids)
        ):
            raise EditorialOpportunityError(f"{name}.provider_ids deve conter provedores")
        if any(item.lower() in ISOLATED_PROVIDER_IDS for item in provider_ids):
            raise EditorialOpportunityError(
                f"{name} contém métricas YouTube isoladas e não pode compor o score"
            )
        policy = record.get("source_policy")
        if not isinstance(policy, str) or policy not in SOURCE_POLICIES:
            raise EditorialOpportunityError(f"{name}.source_policy inválida")
        if policy == "isolated":
            raise EditorialOpportunityError(
                f"{name} usa fonte isolada e não pode compor o score"
            )
        if policy == "not_approved":
            raise EditorialOpportunityError(
                f"{name} usa fonte não aprovada e não pode compor o score"
            )
        if policy == "manual_qualitative" and record.get("qualitative_reviewed") is not True:
            raise EditorialOpportunityError(
                f"{name} exige qualitative_reviewed=true para sinal qualitativo"
            )
        normalized[name] = {
            "score": value,
            "weight": DIMENSION_WEIGHTS[name],
            "evidence_count": count,
            "source_ids": sorted(set(source_ids)),
            "provider_ids": sorted(set(provider_ids)),
            "source_policy": policy,
            "notes": str(record.get("notes", "")).strip(),
        }

    present_weight = sum(item["weight"] for item in normalized.values())
    total_weight = sum(DIMENSION_WEIGHTS.values())
    weight_coverage = round(present_weight / total_weight, 4)
    missing = sorted(set(DIMENSION_WEIGHTS) - set(normalized))
    required_missing = sorted(REQUIRED_DIMENSIONS - set(normalized))

    result: dict[str, Any] = {
        "assessment_version": 1,
        "weights_version": WEIGHTS_VERSION,
        "topic": topic,
        "owner_selected": owner_selected,
        "status": "INSUFFICIENT_DATA",
        "opportunity_score": None,
        "score_type": "opportunity_index_not_success_probability",
        "weight_coverage": weight_coverage,
        "source_coverage": source_coverage,
        "evidence_confidence": evidence_confidence,
        "dimensions": normalized,
        "missing_dimensions": missing,
        "required_dimensions_missing": required_missing,
        "isolated_signals": [dict(item) for item in isolated_signals],
        "human_review_required": True,
        "automated_approval": False,
        "recommendation": None,
    }

    if not required_missing and weight_coverage >= minimum_weight_coverage and normalized:
        weighted = sum(
            item["score"] * item["weight"] for item in normalized.values()
        ) / present_weight
        result["status"] = "ASSESSABLE"
        result["opportunity_score"] = round(weighted, 2)

    return result


def validate_experiment(record: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a pre-registered, falsifiable editorial experiment."""
    if not isinstance(record, Mapping):
        raise EditorialOpportunityError("experiment deve ser um objeto")
    missing = EXPERIMENT_REQUIRED - record.keys()
    if missing:
        raise EditorialOpportunityError(
            f"campos ausentes: {', '.join(sorted(missing))}"
        )

    normalized = dict(record)
    for field in (
        "experiment_id", "topic_id", "hypothesis", "target_audience", "market",
        "locale", "format", "independent_variable", "primary_metric",
        "minimum_effect", "stop_rule", "decision_rule",
    ):
        normalized[field] = _non_empty_text(record[field], field)

    for field in ("control", "variant"):
        normalized[field] = _non_empty_text(record[field], field)
    if normalized["control"] == normalized["variant"]:
        raise EditorialOpportunityError("control e variant devem ser diferentes")

    for field in ("duration_days", "minimum_sample"):
        value = record[field]
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise EditorialOpportunityError(f"{field} deve ser inteiro positivo")

    normalized["schema_version"] = "biblr.editorial_experiment.v1"
    normalized["status"] = "PRE_REGISTERED"
    normalized["result"] = None
    return normalized


def assess_topic_with_coverage(
    topic: str,
    dimensions: Mapping[str, Mapping[str, Any]],
    *,
    coverage_sample: Mapping[str, Any],
    editorial_hypothesis: Mapping[str, Any] | None = None,
    production_checks: Mapping[str, Any] | None = None,
    competitive_annotations: Sequence[Mapping[str, Any]] | None = None,
    **assessment_options: Any,
) -> dict[str, Any]:
    """Attach descriptive evidence without converting sample absence to scores."""
    from .editorial_coverage import review_coverage, review_editorial_hypothesis

    topic = _non_empty_text(topic, "topic")
    if not isinstance(coverage_sample, Mapping) or "topic" in coverage_sample:
        raise EditorialOpportunityError("coverage_sample must use assessment topic")
    coverage = review_coverage(topic=topic, **coverage_sample)
    result = assess_topic(topic, dimensions, **assessment_options)
    result["editorial_coverage"] = coverage
    if editorial_hypothesis is not None:
        if not isinstance(editorial_hypothesis, Mapping) or set(editorial_hypothesis) != {"angle", "narrative_structure"}:
            raise EditorialOpportunityError("Invalid editorial hypothesis")
        result["editorial_hypothesis"] = review_editorial_hypothesis(
            sample=dict(coverage_sample, topic=topic), **editorial_hypothesis
        )
    if competitive_annotations is not None:
        from .editorial_coverage import review_competitive_sample
        result["competitive_review"] = review_competitive_sample(
            sample=dict(coverage_sample, topic=topic),
            annotations=competitive_annotations,
        )
    if production_checks is not None:
        result["production_review"] = review_production_feasibility(topic, production_checks)
    return result


def review_production_feasibility(topic, checks):
    """Review explicit evidence gates without inventing a feasibility score."""
    topic = _non_empty_text(topic, "topic")
    required = ("tool_access", "budget", "commercial_rights", "privacy",
                "compute_capacity", "quality", "delivery_window")
    if not isinstance(checks, Mapping) or set(checks) - set(required):
        raise EditorialOpportunityError("Invalid production checks")
    results = {}
    for name in required:
        record = checks.get(name)
        if record is None:
            results[name] = {"status": "UNKNOWN", "evidence_ids": []}
            continue
        if not isinstance(record, Mapping):
            raise EditorialOpportunityError("Invalid production evidence")
        status = record.get("status")
        if status not in ("PASS", "FAIL", "UNKNOWN"):
            raise EditorialOpportunityError("Invalid production status")
        ids = record.get("evidence_ids", [])
        if (not isinstance(ids, (list, tuple))
                or any(not isinstance(i, str) or not i.strip() for i in ids)
                or (status != "UNKNOWN" and not ids)):
            raise EditorialOpportunityError("Production evidence references required")
        results[name] = {"status": status, "evidence_ids": sorted(set(ids))}
    states = [record["status"] for record in results.values()]
    return {"topic": topic, "checks": results,
            "status": ("BLOCKED" if "FAIL" in states else
                       "INSUFFICIENT_DATA" if "UNKNOWN" in states else
                       "READY_FOR_HUMAN_REVIEW"),
            "production_feasibility_score": None,
            "automated_approval": False}

def assess_topic_with_temporal_history(
    topic,
    dimensions,
    *,
    state,
    market,
    as_of_month,
    **assessment_options,
):
    """Attach verified temporal evidence to the editorial assessment."""
    from .trend_intelligence import (
        classify_verified_history,
        validate_geo,
    )

    topic = _non_empty_text(topic, "topic")
    market = validate_geo(market)

    if "coverage_sample" in assessment_options:
        coverage = assessment_options["coverage_sample"]

        if (
            not isinstance(coverage, Mapping)
            or coverage.get("market") != market
        ):
            raise EditorialOpportunityError(
                "Temporal and editorial markets must match"
            )

        result = assess_topic_with_coverage(
            topic,
            dimensions,
            **assessment_options,
        )
    else:
        result = assess_topic(
            topic,
            dimensions,
            **assessment_options,
        )

    result["temporal_review"] = classify_verified_history(
        state,
        term=topic,
        geo=market,
        as_of_month=as_of_month,
    )

    return result


PERFORMANCE_METRICS = {
    "short": {"opening_hook": ("retention_3s", "retention_30s"), "narrative_structure": ("completion_rate", "average_percentage_viewed")},
    "long": {"title": ("impression_ctr",), "thumbnail": ("impression_ctr",), "opening_hook": ("retention_30s",), "narrative_structure": ("average_percentage_viewed", "average_view_duration")},
}


def plan_performance_experiment(record):
    plan = validate_experiment(record)
    allowed = PERFORMANCE_METRICS.get(plan["format"], {}).get(plan["independent_variable"], ())
    if plan["primary_metric"] not in allowed:
        raise EditorialOpportunityError("Incompatible format, variable or metric")
    for field in ("metric_definition", "denominator", "measurement_source", "assessment_version", "owner_decision"):
        plan[field] = _non_empty_text(record.get(field), field)
    plan["human_review_required"] = True
    plan["publication_authorized"] = False
    plan["automated_approval"] = False
    plan["performance_prediction"] = None
    return plan


def review_performance_result(record, observations):
    from math import isfinite
    plan = plan_performance_experiment(record)
    if not isinstance(observations, Mapping) or set(observations) != {"control", "variant"}:
        raise EditorialOpportunityError("Expected control and variant observations")
    results = {}
    for arm, row in observations.items():
        if not isinstance(row, Mapping):
            raise EditorialOpportunityError("Invalid observation")
        for field in ("primary_metric", "measurement_source", "denominator", "market", "locale", "format"):
            if row.get(field) != plan[field]:
                raise EditorialOpportunityError("Incompatible observation scope")
        if row.get("source_policy") != "cross_source_composable" or row.get("provider_id") != "synthetic-test":
            raise EditorialOpportunityError("Unqualified performance source")
        count = row.get("sample_size")
        days = row.get("duration_days")
        value = row.get("value")
        if type(count) is not int or count < 1 or type(days) is not int or days < 1:
            raise EditorialOpportunityError("Invalid sample or duration")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or value < 0:
            raise EditorialOpportunityError("Invalid metric value")
        if plan["primary_metric"] not in ("average_view_duration", "average_percentage_viewed") and value > 100:
            raise EditorialOpportunityError("Invalid percentage")
        evidence = _non_empty_text(row.get("evidence_id"), "evidence_id")
        results[arm] = {"value": value, "sample_size": count, "duration_days": days, "evidence_id": evidence}
    if results["control"]["evidence_id"] == results["variant"]["evidence_id"]:
        raise EditorialOpportunityError("Distinct evidence required")
    sufficient = all(row["sample_size"] >= plan["minimum_sample"] and row["duration_days"] >= plan["duration_days"] for row in results.values())
    return {"experiment_id": plan["experiment_id"], "primary_metric": plan["primary_metric"], "status": "READY_FOR_HUMAN_REVIEW" if sufficient else "INSUFFICIENT_DATA", "observations": results, "synthetic_only": True, "statistical_significance": None, "winner": None, "automated_approval": False, "ranking_authorized": False, "publication_authorized": False}
