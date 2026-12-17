import pytest

from vbp.editorial_evaluation import (
    CONTRACT_VERSION,
    CRITERIA,
    EditorialEvaluationError,
    evaluate_document,
    evaluate_segment,
)


def segment():
    return {
        "segment_id": "S001",
        "excerpt": "Abertura do documentário. O tema será apresentado.",
        "assessments": [
            {
                "criterion": criterion,
                "score": 4,
                "method": "RULE" if criterion == "clarity" else "LLM",
                "rationale": f"Justificativa para {criterion}.",
                "evidence": "Trecho observado no segmento S001.",
            }
            for criterion in CRITERIA
        ],
        "gates": {
            gate: {"status": "CLEAR", "rationale": f"Revisão de {gate} ainda requer evidência humana."}
            for gate in ("factual", "ethics", "rights")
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


@pytest.mark.parametrize("gate", ["factual", "ethics", "rights"])
def test_each_non_compensatory_gate_blocks_even_with_maximum_scores(gate):
    item = segment()
    for assessment in item["assessments"]:
        assessment["score"] = 5
    item["gates"][gate] = {
        "status": "FLAGGED",
        "rationale": "Há uma pendência que impede avanço.",
    }
    report = evaluate_document(document(item))
    assert report["status"] == "BLOCKED"
    assert report["release_eligible"] is False
    assert gate in report["segments"][0]["blocking_gates"]


def test_unassessed_gate_keeps_segment_incomplete():
    item = segment()
    item["gates"]["rights"]["status"] = "NOT_ASSESSED"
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
        evaluate_document({
            **document(item),
            "segments": [item, {**item}],
        })


def test_unknown_contract_version_is_rejected():
    with pytest.raises(EditorialEvaluationError, match="schema_version"):
        evaluate_document({**document(), "schema_version": "v999"})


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
