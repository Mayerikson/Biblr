import json
from pathlib import Path

from vbp.editorial_evaluation import evaluate_segment

CORPUS_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "editorial"
    / "editorial_corpus.v1.json"
)


def test_editorial_corpus_is_explicitly_unreviewed_synthetic_scaffold():
    corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    assert corpus["schema_version"] == "biblr.editorial_corpus.v1"
    assert corpus["contract_version"] == "biblr.editorial_evaluation.v2"
    assert corpus["corpus_status"] == "SCAFFOLD_PENDING_OWNER_REVIEW"
    assert corpus["policy"]["owner_review_required"] is True
    assert corpus["policy"]["fixtures_are_synthetic"] is True
    assert corpus["policy"]["gold_labels_authorized"] is False
    assert corpus["policy"]["use_for_model_training"] is False
    assert corpus["policy"]["publication_authority"] is False
    assert {item["proposed_case_type"] for item in corpus["samples"]} == {
        "positive", "negative", "ambiguous"
    }
    assert all(item["review_status"] == "PENDING_OWNER_REVIEW" for item in corpus["samples"])
    assert all(item["gold_label"] is None for item in corpus["samples"])
    assert all(item["source_episode"] is None for item in corpus["samples"])


def test_corpus_scenarios_exercise_positive_negative_and_ambiguous_gates():
    corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    outcomes = {}
    for sample in corpus["samples"]:
        outcomes[sample["proposed_case_type"]] = evaluate_segment(sample["segment"])["status"]

    assert outcomes == {
        "positive": "HUMAN_REVIEW_REQUIRED",
        "negative": "BLOCKED",
        "ambiguous": "INCOMPLETE",
    }
