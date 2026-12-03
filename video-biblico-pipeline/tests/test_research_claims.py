
import pytest

from vbp.research_store import ResearchStore, ResearchStoreError

from test_research_store import make_store, make_bundle


def test_save_claim_and_retrieve(tmp_path):
    store = make_store(tmp_path)
    claim = make_bundle()[2][0]

    assert store.save_claim(claim) is True
    assert store.get_claim(claim["claim_id"]) == claim


def test_save_identical_claim_is_idempotent(tmp_path):
    store = make_store(tmp_path)
    claim = make_bundle()[2][0]

    assert store.save_claim(claim) is True
    assert store.save_claim(claim) is False
    assert store.counts()["claims"] == 1


def test_save_claim_rejects_conflicting_identifier(tmp_path):
    store = make_store(tmp_path)
    claim = make_bundle()[2][0]

    store.save_claim(claim)

    changed = {
        **claim,
        "text": "Texto diferente para o mesmo identificador.",
    }

    with pytest.raises(ResearchStoreError):
        store.save_claim(changed)


def test_list_claims_with_type_filter(tmp_path):
    store = make_store(tmp_path)
    claim = make_bundle()[2][0]

    store.save_claim(claim)

    assert store.list_claims(claim_type="FACT") == [claim]
    assert store.list_claims(claim_type="INTERPRETATION") == []


def test_list_claims_pagination(tmp_path):
    store = make_store(tmp_path)
    claim = make_bundle()[2][0]

    first = {**claim, "claim_id": "claim-001"}
    second = {**claim, "claim_id": "claim-002"}

    store.save_claim(first)
    store.save_claim(second)

    assert len(store.list_claims(limit=1)) == 1
    assert len(store.list_claims(limit=1, offset=1)) == 1


def test_update_uncited_claim(tmp_path):
    store = make_store(tmp_path)
    claim = make_bundle()[2][0]

    store.save_claim(claim)

    updated = {
        **claim,
        "text": "Afirmação atualizada.",
    }

    store.update_claim(updated)

    assert store.get_claim(claim["claim_id"]) == updated


def test_update_missing_claim_is_rejected(tmp_path):
    store = make_store(tmp_path)
    claim = make_bundle()[2][0]

    with pytest.raises(ResearchStoreError):
        store.update_claim(claim)


def test_update_cited_claim_is_rejected(tmp_path):
    store = make_store(tmp_path)
    bundle = make_bundle()

    store.save_bundle(*bundle)

    changed = {
        **bundle[2][0],
        "text": "Tentativa de alterar afirmação citada.",
    }

    with pytest.raises(ResearchStoreError):
        store.update_claim(changed)

    assert store.get_claim(
        bundle[2][0]["claim_id"]
    ) == bundle[2][0]


def test_list_claims_rejects_invalid_pagination(tmp_path):
    store = make_store(tmp_path)

    with pytest.raises(ResearchStoreError):
        store.list_claims(limit=0)

    with pytest.raises(ResearchStoreError):
        store.list_claims(offset=-1)
