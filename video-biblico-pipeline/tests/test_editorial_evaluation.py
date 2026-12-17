import pytest

from vbp.editorial_evaluation import (
    CONTRACT_VERSION,
    CRITERIA,
    EditorialEvaluationError,
    evaluate_document,
    evaluate_segment,
)


STAMP = "2026-12-01T12:00:00Z"


def provenance(method):
    if method == "RULE":
        return {
            "method": "RULE",
            "rule_id": "fixture-editorial-rule",
            "rule_version": "1.0.0",
            "evaluated_at": STAMP,
        }
    if method == "LLM":
        return {
            "method": "LLM",
            "provider": "fixture-provider",
            "model": "fixture-model",
            "prompt_version": "editorial-v1",
            "evaluated_at": STAMP,
        }
    return {
        "method": "HUMAN",
        "reviewer": "fixture-human-reviewer",
        "evaluated_at": STAMP,
    }


def assessment(criterion, score=4, method="LLM"):
    return {
        "criterion": criterion,
        "score": score,
        **provenance(method),
        "rationale": f"Justificativa sintética para {criterion}.",
        "evidence": f"Trecho sintético observado para {criterion}.",
    }


def gate(status="CLEAR", method="HUMAN"):
    return {
        "status": status,
        **provenance(method),
        "rationale": f"Justificativa sintética para gate {status}.",
        "evidence": f"Evidência sintética para gate {status}.",
    }


def segment():
    return {
        "segment_id": "S001",
        "excerpt": "Abertura do documentário. O tema será apresentado.",
        "assessments": [
            assessment(
                criterion,
                4,
                "RULE" if criterion == "clarity" else "LLM",
            )
            for criterion in CRITERIA
        ],
        "gates": {
            name: gate("CLEAR", "HUMAN")
            for name in ("factual", "ethics", "rights")
        },
    }


def document(item=None):
    return {
        "schema_version": CONTRACT_VERSION,
        "episode_id": "DSS001",
        "editorial_profile_id": "biblr-biblical",
        "segments": [item or segment()],
    }


def test_complete_segment_never_becomes_automatic_approval():
    report = evaluate_document(document())
    assert report["status"] == "HUMAN_REVIEW_REQUIRED"
    assert report["release_eligible"] is False
    assert report["human_review_required"] is True
    assert report["segments"][0]["score"] == 4
    assert report["mean_diagnostic_score"] == 4
    assert report["diagnostic_recommendation"] == "EDITORIAL_REVIEW"


@pytest.mark.parametrize("gate_name", ["factual", "ethics", "rights"])
def test_each_non_compensatory_gate_blocks_even_with_maximum_scores(gate_name):
    item = segment()
    for current in item["assessments"]:
        current["score"] = 5
    item["gates"][gate_name] = gate("FLAGGED", "RULE")
    report = evaluate_document(document(item))
    assert report["status"] == "BLOCKED"
    assert report["release_eligible"] is False
    assert gate_name in report["segments"][0]["blocking_gates"]


def test_unassessed_gate_keeps_segment_incomplete():
    item = segment()
    item["gates"]["rights"] = gate("NOT_ASSESSED", "LLM")
    report = evaluate_segment(item)
    assert report["status"] == "INCOMPLETE"
    assert report["unassessed_gates"] == ["rights"]


def test_missing_criterion_is_incomplete_not_zero_or_pass():
    item = segment()
    item["assessments"] = item["assessments"][:-1]
    report = evaluate_segment(item)
    assert report["status"] == "INCOMPLETE"
    assert report["missing_criteria"] == [CRITERIA[-1]]


def test_duplicate_criterion_is_rejected():
    item = segment()
    item["assessments"].append(item["assessments"][0])
    with pytest.raises(EditorialEvaluationError, match="duplicado"):
        evaluate_segment(item)


@pytest.mark.parametrize("bad_score", [0, 6, True, 3.5, "4"])
def test_score_must_be_integer_between_one_and_five(bad_score):
    item = segment()
    item["assessments"][0]["score"] = bad_score
    with pytest.raises(EditorialEvaluationError, match="nota deve ser inteiro"):
        evaluate_segment(item)


def test_duplicate_segment_ids_are_rejected():
    item = segment()
    with pytest.raises(EditorialEvaluationError, match="segment_id duplicado"):
        evaluate_document({**document(item), "segments": [item, {**item}]})


def test_unknown_contract_version_is_rejected():
    with pytest.raises(EditorialEvaluationError, match="schema_version"):
        evaluate_document({**document(), "schema_version": "v999"})


def test_legacy_v1_is_rejected_without_explicit_provenance_migration():
    with pytest.raises(EditorialEvaluationError, match="v1 sem proveniência"):
        evaluate_document({**document(), "schema_version": "biblr.editorial_evaluation.v1"})


def test_storyboard_coverage_requires_every_scene_to_be_assessed():
    item = segment()
    item["scene_id"] = 1
    report = evaluate_document(document(item), storyboard_scene_ids=[1, 2])
    assert report["status"] == "INCOMPLETE"
    assert report["storyboard_coverage"] == {
        "storyboard_scene_count": 2,
        "assessed_scene_count": 1,
        "missing_scene_ids": [2],
        "unmapped_segment_ids": [],
        "complete": False,
    }


def test_complete_storyboard_coverage_still_requires_human_review():
    item = segment()
    item["scene_id"] = 7
    report = evaluate_document(document(item), storyboard_scene_ids=[7])
    assert report["status"] == "HUMAN_REVIEW_REQUIRED"
    assert report["storyboard_coverage"]["complete"] is True
    assert report["release_eligible"] is False


def test_storyboard_coverage_rejects_unknown_scene_mapping():
    item = segment()
    item["scene_id"] = 99
    with pytest.raises(EditorialEvaluationError, match="não existe no storyboard"):
        evaluate_document(document(item), storyboard_scene_ids=[1])


def test_storyboard_coverage_rejects_duplicate_scene_mapping():
    first = segment()
    first["scene_id"] = 1
    second = segment()
    second["segment_id"] = "S002"
    second["scene_id"] = 1
    with pytest.raises(EditorialEvaluationError, match="scene_id duplicado"):
        evaluate_document(
            {**document(first), "segments": [first, second]},
            storyboard_scene_ids=[1, 2],
        )


def test_storyboard_coverage_marks_missing_scene_mapping_incomplete():
    item = segment()
    report = evaluate_document(document(item), storyboard_scene_ids=[1])
    assert report["status"] == "INCOMPLETE"
    assert report["storyboard_coverage"]["unmapped_segment_ids"] == ["S001"]


def test_clear_gate_requires_human_decision():
    item = segment()
    item["gates"]["factual"] = gate("CLEAR", "LLM")
    with pytest.raises(EditorialEvaluationError, match="CLEAR exige decisão HUMAN"):
        evaluate_segment(item)


def test_rule_assessment_requires_rule_identity_and_version():
    item = segment()
    item["assessments"][0] = assessment("opening", 4, "RULE")
    item["assessments"][0].pop("rule_id", None)
    with pytest.raises(EditorialEvaluationError, match="rule_id"):
        evaluate_segment(item)


def test_llm_assessment_requires_provider_model_and_prompt_version():
    item = segment()
    item["assessments"][0].pop("model", None)
    with pytest.raises(EditorialEvaluationError, match="model"):
        evaluate_segment(item)


def test_human_assessment_requires_named_reviewer():
    item = segment()
    item["assessments"][0] = assessment("opening", 4, "HUMAN")
    item["assessments"][0].pop("reviewer")
    with pytest.raises(EditorialEvaluationError, match="reviewer"):
        evaluate_segment(item)


def test_gate_requires_evidence_rationale_and_timestamp():
    item = segment()
    item["gates"]["rights"].pop("evidence")
    with pytest.raises(EditorialEvaluationError, match="evidence"):
        evaluate_segment(item)


def test_timestamp_must_include_timezone():
    item = segment()
    item["assessments"][0]["evaluated_at"] = "2026-12-01T12:00:00"
    with pytest.raises(EditorialEvaluationError, match="fuso horário"):
        evaluate_segment(item)


def test_unhashable_method_and_gate_status_return_contract_errors():
    item = segment()
    item["assessments"][0]["method"] = []
    with pytest.raises(EditorialEvaluationError, match="method inválido"):
        evaluate_segment(item)
    item = segment()
    item["gates"]["rights"]["status"] = []
    with pytest.raises(EditorialEvaluationError, match="status inválido"):
        evaluate_segment(item)


def test_low_scores_recommend_revision_without_becoming_release_decision():
    item = segment()
    item["assessments"][0]["score"] = 2
    report = evaluate_segment(item)
    assert report["diagnostic_flags"] == ["opening"]
    assert report["diagnostic_recommendation"] == "REVISION_RECOMMENDED"
    assert report["status"] == "HUMAN_REVIEW_REQUIRED"
    assert report["release_eligible"] is False


def test_synthetic_editorial_corpus_covers_positive_negative_and_ambiguous_cases():
    import json
    from pathlib import Path

    from vbp.editorial_evaluation import evaluate_document

    manifest_path = (
        Path(__file__).parent
        / "fixtures"
        / "editorial_corpus"
        / "v1"
        / "manifest.json"
    )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "biblr.editorial_corpus.v1"
    assert manifest["review_status"] == "PENDING_OWNER_REVIEW"
    assert manifest["owner_review"] is None
    assert {item["category"] for item in manifest["cases"]} == {
        "positive",
        "negative",
        "ambiguous",
    }

    for case in manifest["cases"]:
        report = evaluate_document(case["document"])
        assert report["status"] == case["expected_status"]
        assert report["diagnostic_recommendation"] == case["expected_recommendation"]
        assert report["release_eligible"] is False
        assert report["human_review_required"] is True
