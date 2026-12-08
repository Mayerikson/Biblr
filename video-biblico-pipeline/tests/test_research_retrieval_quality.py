
import pytest

from vbp.research_store import ResearchStoreError
from tests.test_research_store import make_store, make_bundle


@pytest.fixture
def research_store(tmp_path):
    store = make_store(tmp_path)
    store.save_bundle(*make_bundle())
    return store


def test_search_match_all_requires_all_terms(research_store):
    results = research_store.search(
        "preservação histórica",
        match="all",
    )

    assert len(results) == 1
    assert results[0]["evidence_id"] == "ev-test-001"


def test_search_match_any_accepts_either_term(research_store):
    results = research_store.search(
        "preservação inexistente",
        match="any",
    )

    assert len(results) == 1
    assert results[0]["evidence_id"] == "ev-test-001"


def test_search_rejects_invalid_match(research_store):
    with pytest.raises(ResearchStoreError):
        research_store.search("preservação", match="invalid")


def test_search_rejects_non_string_match(research_store):
    with pytest.raises(ResearchStoreError):
        research_store.search("preservação", match=None)


def test_search_deduplicates_repeated_terms(research_store):
    normal = research_store.search(
        "preservação",
        match="all",
    )

    repeated = research_store.search(
        "preservação preservação",
        match="all",
    )

    assert [r["evidence_id"] for r in normal] == [
        r["evidence_id"] for r in repeated
    ]
