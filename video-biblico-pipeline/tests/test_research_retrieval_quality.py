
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


def test_search_exposes_source_provenance_and_latest_human_review(tmp_path):
    from vbp.source_review import record_source_review

    store = make_store(tmp_path)
    sources, evidences, claims, citations = make_bundle()
    sources[0] = {
        **sources[0],
        "verification_status": "UNVERIFIED",
        "canonical_url": "https://archive.example.org/catalogue",
        "content_sha256": "a" * 64,
    }
    store.save_bundle(sources, evidences, claims, citations)

    result = store.search(
        "preservação histórica",
        editorial_profile_id="biblr-biblical",
    )[0]
    assert result["source_url"] == "https://archive.example.org/catalogue"
    assert result["source_type"] == "OFFICIAL_DOCUMENT"
    assert result["source_verification_status"] == "UNVERIFIED"
    assert result["editorial_profile_id"] == "biblr-biblical"
    assert result["source_review_decision"] == "UNREVIEWED"
    assert result["locator_type"] == "PAGE"
    assert result["locator_value"] == "12"
    assert len(result["excerpt_sha256"]) == 64

    record_source_review(
        store,
        "src-test-001",
        reviewer="editor-01",
        decision="VERIFIED",
        rationale="Institutional catalogue checked against its original record.",
    )
    reviewed = store.search(
        "preservação histórica",
        editorial_profile_id="biblr-biblical",
    )[0]
    assert reviewed["source_verification_status"] == "UNVERIFIED"
    assert reviewed["source_review_decision"] == "VERIFIED"
    assert reviewed["source_review_reviewer"] == "editor-01"
    assert reviewed["source_review_rationale"]
    assert reviewed["source_reviewed_at"]
