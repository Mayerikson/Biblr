
import pytest

from vbp.research_store import ResearchStoreError
from test_research_store import make_store, make_bundle


def setup_records(tmp_path):
    store = make_store(tmp_path)
    bundle = make_bundle()
    store.save_bundle(
        bundle[0], bundle[1], bundle[2], []
    )
    return store, bundle


def test_save_citation(tmp_path):
    store, bundle = setup_records(tmp_path)
    citation = bundle[3][0]

    assert store.save_citation(citation) is True
    assert store.get_citation(citation["citation_id"]) == citation


def test_save_citation_is_idempotent(tmp_path):
    store, bundle = setup_records(tmp_path)
    citation = bundle[3][0]

    assert store.save_citation(citation) is True
    assert store.save_citation(citation) is False
    assert store.counts()["citations"] == 1


def test_conflicting_citation_id_is_rejected(tmp_path):
    store, bundle = setup_records(tmp_path)
    citation = bundle[3][0]

    store.save_citation(citation)

    changed = {**citation, "source_id": "src-other"}

    with pytest.raises(ResearchStoreError):
        store.save_citation(changed)


def test_missing_claim_is_rejected(tmp_path):
    store, bundle = setup_records(tmp_path)
    citation = {
        **bundle[3][0],
        "claim_id": "claim-missing",
    }

    with pytest.raises(ResearchStoreError):
        store.save_citation(citation)


def test_missing_evidence_is_rejected(tmp_path):
    store, bundle = setup_records(tmp_path)
    citation = {
        **bundle[3][0],
        "evidence_id": "ev-missing",
    }

    with pytest.raises(ResearchStoreError):
        store.save_citation(citation)


def test_wrong_source_is_rejected(tmp_path):
    store, bundle = setup_records(tmp_path)
    citation = {
        **bundle[3][0],
        "source_id": "src-other",
    }

    with pytest.raises(ResearchStoreError):
        store.save_citation(citation)


def test_list_citations_by_claim(tmp_path):
    store, bundle = setup_records(tmp_path)
    citation = bundle[3][0]

    store.save_citation(citation)

    results = store.list_citations(
        claim_id=citation["claim_id"]
    )

    assert results == [citation]


def test_list_citations_by_evidence(tmp_path):
    store, bundle = setup_records(tmp_path)
    citation = bundle[3][0]

    store.save_citation(citation)

    assert store.list_citations(
        evidence_id=citation["evidence_id"]
    ) == [citation]


def test_list_citations_by_source(tmp_path):
    store, bundle = setup_records(tmp_path)
    citation = bundle[3][0]

    store.save_citation(citation)

    assert store.list_citations(
        source_id=citation["source_id"]
    ) == [citation]


def test_citation_survives_database_reopening(tmp_path):
    store, bundle = setup_records(tmp_path)
    citation = bundle[3][0]

    store.save_citation(citation)

    reopened = type(store)(store.state.__class__(
        store.state.db_path
    ))

    assert reopened.get_citation(
        citation["citation_id"]
    ) == citation


def test_invalid_pagination_is_rejected(tmp_path):
    store, bundle = setup_records(tmp_path)

    with pytest.raises(ResearchStoreError):
        store.list_citations(limit=0)

    with pytest.raises(ResearchStoreError):
        store.list_citations(offset=-1)
