
import pytest

from vbp.research_benchmark import (
    ResearchBenchmarkError,
    evaluate_benchmark,
)


class FakeStore:
    def search(self, query, *, limit=10, source_id=None, match="all"):
        data = {
            "Bedouin": ["ev-1", "ev-2"],
            "Qumran": ["ev-3", "ev-4", "ev-5"],
        }

        return [
            {"evidence_id": evidence_id}
            for evidence_id in data.get(query, [])[:limit]
        ]


def make_benchmark():
    return {
        "benchmark_id": "test-v1",
        "version": 1,
        "corpus": "TEST",
        "queries": [
            {
                "id": "q1",
                "query": "Bedouin",
                "match": "any",
                "relevant": {"ev-1": 2},
            },
            {
                "id": "q2",
                "query": "Qumran",
                "match": "any",
                "relevant": {"ev-3": 2, "ev-5": 2},
            },
        ],
        "evaluation": {
            "k_values": [1, 3, 5],
        },
    }


def test_benchmark_returns_expected_query_count():
    result = evaluate_benchmark(FakeStore(), make_benchmark())

    assert result["query_count"] == 2
    assert result["benchmark_id"] == "test-v1"


def test_benchmark_calculates_precision_and_recall():
    result = evaluate_benchmark(FakeStore(), make_benchmark())

    first = result["queries"][0]["metrics"]

    assert first["precision_at_1"] == 1.0
    assert first["recall_at_1"] == 1.0
    assert first["mrr"] == 1.0


def test_benchmark_calculates_mean_metrics():
    result = evaluate_benchmark(FakeStore(), make_benchmark())

    assert result["metrics"]["mrr"] == 1.0
    assert 0 <= result["metrics"]["ndcg_at_3"] <= 1


def test_benchmark_rejects_invalid_k():
    benchmark = make_benchmark()
    benchmark["evaluation"]["k_values"] = [0]

    with pytest.raises(ResearchBenchmarkError):
        evaluate_benchmark(FakeStore(), benchmark)


def test_benchmark_rejects_invalid_match():
    benchmark = make_benchmark()
    benchmark["queries"][0]["match"] = "invalid"

    with pytest.raises(ResearchBenchmarkError):
        evaluate_benchmark(FakeStore(), benchmark)


def test_benchmark_rejects_invalid_limit():
    with pytest.raises(ResearchBenchmarkError):
        evaluate_benchmark(
            FakeStore(),
            make_benchmark(),
            limit=0,
        )
