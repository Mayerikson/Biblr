import pytest

from vbp.editorial_opportunity import (
    EditorialOpportunityError,
    assess_topic,
    validate_experiment,
)


def _dimension(score, source="src-1", policy="cross_source_composable", provider="google_trends"):
    return {
        "score": score,
        "evidence_count": 2,
        "source_ids": [source],
        "provider_ids": [provider],
        "source_policy": policy,
    }


def test_owner_selected_topic_gets_assessment_without_automatic_approval():
    result = assess_topic(
        "Carnaval brasileiro",
        {
            "demand": _dimension(80),
            "audience_fit": _dimension(70),
            "editorial_gap": _dimension(90),
            "competition": _dimension(70),
            "production_feasibility": _dimension(60),
            "factual_feasibility": _dimension(90),
        },
        owner_selected=True,
        evidence_confidence="B",
        source_coverage=65,
    )
    assert result["status"] == "ASSESSABLE"
    assert result["owner_selected"] is True
    assert result["opportunity_score"] == 76.92
    assert result["score_type"] == "opportunity_index_not_success_probability"
    assert result["human_review_required"] is True
    assert result["automated_approval"] is False
    assert result["recommendation"] is None


def test_missing_required_dimensions_returns_insufficient_data():
    result = assess_topic("Tema sem público definido", {"momentum": _dimension(95)})
    assert result["status"] == "INSUFFICIENT_DATA"
    assert result["opportunity_score"] is None
    assert "demand" in result["required_dimensions_missing"]
    assert "audience_fit" in result["required_dimensions_missing"]


def test_low_weight_coverage_returns_insufficient_data():
    result = assess_topic(
        "Tema com poucos sinais",
        {"demand": _dimension(90), "audience_fit": _dimension(80)},
        minimum_weight_coverage=0.60,
    )
    assert result["weight_coverage"] == 0.35
    assert result["status"] == "INSUFFICIENT_DATA"
    assert result["opportunity_score"] is None


def test_isolated_youtube_signal_is_preserved_but_not_scored():
    isolated = [{
        "provider": "youtube_api",
        "metric": "views",
        "value": 1200,
        "source_policy": "isolated",
    }]
    result = assess_topic(
        "Tema",
        {
            "demand": _dimension(75),
            "audience_fit": _dimension(70),
            "editorial_gap": _dimension(65),
            "competition": _dimension(70),
            "production_feasibility": _dimension(80),
            "factual_feasibility": _dimension(90),
        },
        isolated_signals=isolated,
    )
    assert result["status"] == "ASSESSABLE"
    assert result["isolated_signals"] == isolated
    assert "attention" in result["missing_dimensions"]


def test_isolated_source_cannot_be_used_in_composite_score():
    with pytest.raises(EditorialOpportunityError, match="fonte isolada"):
        assess_topic(
            "Tema",
            {
                "demand": _dimension(80),
                "audience_fit": _dimension(70),
                "attention": _dimension(95, policy="isolated"),
                "editorial_gap": _dimension(70),
            },
        )


def test_unapproved_source_cannot_be_used_in_composite_score():
    with pytest.raises(EditorialOpportunityError, match="não aprovada"):
        assess_topic(
            "Tema",
            {
                "demand": _dimension(80, policy="not_approved"),
                "audience_fit": _dimension(70),
                "editorial_gap": _dimension(70),
            },
        )


def test_manual_qualitative_signal_requires_review():
    with pytest.raises(EditorialOpportunityError, match="qualitative_reviewed"):
        assess_topic(
            "Tema",
            {
                "demand": _dimension(80),
                "audience_fit": _dimension(70),
                "editorial_gap": _dimension(70, policy="manual_qualitative"),
            },
        )


def test_score_validation_rejects_out_of_range_and_boolean():
    base = {"demand": _dimension(80), "audience_fit": _dimension(70)}
    with pytest.raises(EditorialOpportunityError):
        assess_topic("Tema", {**base, "momentum": _dimension(101)})
    with pytest.raises(EditorialOpportunityError):
        assess_topic("Tema", {**base, "momentum": _dimension(True)})


def _experiment():
    return {
        "experiment_id": "exp-carnaval-hook-001",
        "topic_id": "topic.carnaval-history",
        "hypothesis": "Uma abertura em forma de pergunta aumenta a retenção inicial.",
        "target_audience": "Adultos interessados em história brasileira",
        "market": "BR",
        "locale": "pt-BR",
        "format": "short",
        "independent_variable": "opening_hook",
        "control": "abertura factual",
        "variant": "abertura em pergunta",
        "primary_metric": "retention_30s",
        "minimum_effect": "aumento relativo predefinido de 10%",
        "duration_days": 7,
        "minimum_sample": 500,
        "stop_rule": "encerrar após 7 dias ou amostra suficiente",
        "decision_rule": "adotar variante apenas se atingir o efeito mínimo sem piorar métricas de proteção",
    }


def test_experiment_is_pre_registered_and_falsifiable():
    result = validate_experiment(_experiment())
    assert result["schema_version"] == "biblr.editorial_experiment.v1"
    assert result["status"] == "PRE_REGISTERED"
    assert result["result"] is None


def test_experiment_requires_different_control_and_variant():
    record = _experiment()
    record["variant"] = record["control"]
    with pytest.raises(EditorialOpportunityError, match="devem ser diferentes"):
        validate_experiment(record)


def test_experiment_requires_sample_and_duration():
    record = _experiment()
    record["minimum_sample"] = 0
    with pytest.raises(EditorialOpportunityError, match="minimum_sample"):
        validate_experiment(record)
    record = _experiment()
    record["duration_days"] = True
    with pytest.raises(EditorialOpportunityError, match="duration_days"):
        validate_experiment(record)


def test_unknown_dimension_is_rejected():
    with pytest.raises(EditorialOpportunityError, match="dimensões desconhecidas"):
        assess_topic("Tema", {"viral_probability": _dimension(99)})



def test_youtube_api_provider_is_rejected_even_if_mislabelled_composable():
    with pytest.raises(EditorialOpportunityError, match="métricas YouTube isoladas"):
        assess_topic(
            "Tema",
            {
                "demand": _dimension(80),
                "audience_fit": _dimension(70),
                "attention": _dimension(95, provider="youtube_api"),
                "editorial_gap": _dimension(70),
            },
        )


def test_production_feasibility_evidence_gates():
    from vbp.editorial_opportunity import review_production_feasibility
    import pytest
    empty = review_production_feasibility("Tema livre", {})
    assert empty["status"] == "INSUFFICIENT_DATA"
    checks = {name: {"status": "PASS", "evidence_ids": ["synthetic-test"]}
              for name in empty["checks"]}
    ready = review_production_feasibility("Tema livre", checks)
    assert ready["status"] == "READY_FOR_HUMAN_REVIEW"
    assert ready["production_feasibility_score"] is None
    assert ready["automated_approval"] is False
    checks["budget"] = {"status": "FAIL", "evidence_ids": ["synthetic-budget"]}
    assert review_production_feasibility("Tema livre", checks)["status"] == "BLOCKED"
    with pytest.raises(ValueError):
        review_production_feasibility("Tema livre", {"budget": {"status": "PASS"}})


def _performance_record():
    return dict(_experiment(), metric_definition="30 second retention rate", denominator="eligible viewers", measurement_source="synthetic-test", assessment_version="v1", owner_decision="test small")


def test_performance_plan():
    from vbp.editorial_opportunity import plan_performance_experiment
    result = plan_performance_experiment(_performance_record())
    assert result["status"] == "PRE_REGISTERED"
    assert result["result"] is None
    assert result["publication_authorized"] is False
    assert result["performance_prediction"] is None


@pytest.mark.parametrize("changes", [{"primary_metric": "views"}, {"format": "unknown"}, {"denominator": ""}, {"measurement_source": None}])
def test_performance_plan_rejects_invalid_contract(changes):
    from vbp.editorial_opportunity import plan_performance_experiment
    with pytest.raises(EditorialOpportunityError):
        plan_performance_experiment(dict(_performance_record(), **changes))


def _performance_observations(plan):
    base = {key: plan[key] for key in ("primary_metric", "measurement_source", "denominator", "market", "locale", "format")}
    base.update(source_policy="cross_source_composable", provider_id="synthetic-test", sample_size=plan["minimum_sample"], duration_days=plan["duration_days"])
    return {"control": dict(base, value=40, evidence_id="test-control"), "variant": dict(base, value=50, evidence_id="test-variant")}


def test_performance_result_review():
    from vbp.editorial_opportunity import review_performance_result
    plan = _performance_record()
    result = review_performance_result(plan, _performance_observations(plan))
    assert result["status"] == "READY_FOR_HUMAN_REVIEW"
    assert result["winner"] is None
    assert result["statistical_significance"] is None
    assert result["ranking_authorized"] is False


def test_performance_result_insufficient():
    from vbp.editorial_opportunity import review_performance_result
    plan = dict(_performance_record(), minimum_sample=100)
    observations = _performance_observations(plan)
    observations["variant"]["sample_size"] = 10
    assert review_performance_result(plan, observations)["status"] == "INSUFFICIENT_DATA"


@pytest.mark.parametrize("changes", [{"provider_id": "youtube_api"}, {"source_policy": "isolated"}, {"market": "other"}, {"value": float("nan")}, {"sample_size": True}, {"evidence_id": "test-control"}])
def test_performance_result_rejects_invalid_evidence(changes):
    from vbp.editorial_opportunity import review_performance_result
    plan = _performance_record()
    observations = _performance_observations(plan)
    observations["variant"].update(changes)
    with pytest.raises(EditorialOpportunityError):
        review_performance_result(plan, observations)
