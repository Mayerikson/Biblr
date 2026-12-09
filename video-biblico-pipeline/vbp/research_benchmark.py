
"""Deterministic offline benchmark for ResearchStore retrieval."""
from __future__ import annotations

import math
from typing import Any


class ResearchBenchmarkError(ValueError):
    """Invalid retrieval benchmark definition."""


def _validate(benchmark: dict) -> None:
    if not isinstance(benchmark, dict):
        raise ResearchBenchmarkError("benchmark deve ser um objeto")

    if not benchmark.get("benchmark_id"):
        raise ResearchBenchmarkError("benchmark_id obrigatório")

    queries = benchmark.get("queries")
    if not isinstance(queries, list) or not queries:
        raise ResearchBenchmarkError("queries deve ser uma lista não vazia")

    for item in queries:
        if not isinstance(item, dict):
            raise ResearchBenchmarkError("consulta inválida")

        if not isinstance(item.get("query"), str) or not item["query"].strip():
            raise ResearchBenchmarkError("query inválida")

        if item.get("match", "all") not in ("all", "any"):
            raise ResearchBenchmarkError("match inválido")

        relevant = item.get("relevant")
        if not isinstance(relevant, dict) or not relevant:
            raise ResearchBenchmarkError("relevant deve ser um objeto não vazio")

        for evidence_id, grade in relevant.items():
            if not isinstance(evidence_id, str) or not evidence_id:
                raise ResearchBenchmarkError("evidence_id inválido")
            if isinstance(grade, bool) or not isinstance(grade, int) or grade < 1:
                raise ResearchBenchmarkError("relevância deve ser inteiro positivo")

    evaluation = benchmark.get("evaluation", {})
    k_values = evaluation.get("k_values", [1, 3, 5])

    if not isinstance(k_values, list) or not k_values:
        raise ResearchBenchmarkError("k_values inválido")

    for k in k_values:
        if isinstance(k, bool) or not isinstance(k, int) or k < 1:
            raise ResearchBenchmarkError("cada K deve ser inteiro positivo")

    if len(set(k_values)) != len(k_values):
        raise ResearchBenchmarkError("k_values não pode conter duplicatas")


def _dcg(grades: list[int], k: int) -> float:
    return sum(
        (2 ** grade - 1) / math.log2(position + 1)
        for position, grade in enumerate(grades[:k], start=1)
    )


def _metrics(results: list[dict], relevant: dict, k_values: list[int]) -> dict:
    ranked_ids = [item["evidence_id"] for item in results]

    first_relevant = next(
        (i + 1 for i, evidence_id in enumerate(ranked_ids)
         if evidence_id in relevant),
        None,
    )

    result = {
        "mrr": 1.0 / first_relevant if first_relevant else 0.0,
    }

    ideal_grades = sorted(relevant.values(), reverse=True)

    for k in k_values:
        retrieved = ranked_ids[:k]
        grades = [relevant.get(evidence_id, 0) for evidence_id in retrieved]

        hits = sum(grade > 0 for grade in grades)
        precision = hits / k
        recall = hits / len(relevant)

        dcg = _dcg(grades, k)
        ideal_dcg = _dcg(ideal_grades, k)

        result[f"precision_at_{k}"] = precision
        result[f"recall_at_{k}"] = recall
        result[f"ndcg_at_{k}"] = (
            dcg / ideal_dcg if ideal_dcg else 0.0
        )

    return result


def evaluate_benchmark(
    store: Any, benchmark: dict, *, limit: int | None = None,
    expand: bool = False,
) -> dict:
    """Execute benchmark queries and calculate retrieval metrics."""

    _validate(benchmark)

    k_values = benchmark.get("evaluation", {}).get(
        "k_values", [1, 3, 5]
    )

    effective_limit = max(k_values)

    if limit is not None:
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ResearchBenchmarkError("limit inválido")
        effective_limit = min(effective_limit, limit)
        k_values = [k for k in k_values if k <= effective_limit]
        if not k_values:
            raise ResearchBenchmarkError("limit inferior ao menor K")

    query_results = []

    for item in benchmark["queries"]:
        if expand:
            from .research_query_expansion import search_expanded
            retrieved = search_expanded(store, item["query"], limit=effective_limit,
                source_id=item.get("source_id"), match=item.get("match", "all"))
        else:
            retrieved = store.search(item["query"], limit=effective_limit,
                source_id=item.get("source_id"), match=item.get("match", "all"))

        metrics = _metrics(
            retrieved,
            item["relevant"],
            k_values,
        )

        query_results.append({
            "query_id": item.get("id", item["query"]),
            "query": item["query"],
            "match": item.get("match", "all"),
            "relevant_count": len(item["relevant"]),
            "retrieved_count": len(retrieved),
            "retrieved_ids": [
                row["evidence_id"] for row in retrieved
            ],
            "metrics": metrics,
        })

    metric_names = list(query_results[0]["metrics"])

    aggregate = {
        metric: sum(
            row["metrics"][metric] for row in query_results
        ) / len(query_results)
        for metric in metric_names
    }

    return {
        "benchmark_id": benchmark["benchmark_id"],
        "version": benchmark.get("version", 1),
        "corpus": benchmark.get("corpus"),
        "query_count": len(query_results),
        "effective_limit": effective_limit,
        "metrics": aggregate,
        "queries": query_results,
    }
