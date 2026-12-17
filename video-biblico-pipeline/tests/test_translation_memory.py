from concurrent.futures import ThreadPoolExecutor

import pytest

from vbp.translation_memory import (
    TranslationMemoryError,
    add_entry,
    list_entries,
    lookup,
)


def _scope():
    return {
        "editorial_profile_id": "biblr-biblical",
        "source_language": "pt-BR",
        "target_language": "en",
    }


def _add(db, source="Texto original", translated="Source text", **extra):
    return add_entry(
        db,
        **_scope(),
        source_text=source,
        translated_text=translated,
        reviewer=extra.get("reviewer", "editor-1"),
        evidence_reference=extra.get("evidence_reference", "review:ticket-42"),
    )


def test_approved_exact_match_is_reused_with_provenance(tmp_path):
    db = tmp_path / "memory.sqlite3"
    created = add_entry(
        db,
        **_scope(),
        source_text="  Os manuscritos   foram encontrados. ",
        translated_text="The manuscripts were discovered.",
        reviewer="editor-1",
        evidence_reference="review:ticket-42",
    )
    hit = lookup(
        db, **_scope(), source_text="Os manuscritos foram encontrados."
    )
    assert created["status"] == "stored"
    assert hit["status"] == "hit"
    assert hit["exact_match"] is True
    assert hit["translation"] == "The manuscripts were discovered."
    assert hit["reviewer"] == "editor-1"
    assert hit["evidence_reference"] == "review:ticket-42"
    assert hit["release_authorized"] is False


def test_normalization_handles_unicode_nfc_whitespace_and_casefold(tmp_path):
    db = tmp_path / "memory.sqlite3"
    _add(db, source="  CAFE\u0301   HISTÓRICO ")
    hit = lookup(db, **_scope(), source_text="café histórico")
    assert hit["status"] == "hit"
    assert hit["translation"] == "Source text"


def test_lookup_is_scoped_to_profile_and_target_locale(tmp_path):
    db = tmp_path / "memory.sqlite3"
    _add(db)
    assert lookup(
        db, **{**_scope(), "target_language": "es"}, source_text="Texto original"
    )["status"] == "miss"
    with pytest.raises(TranslationMemoryError, match="não está ativo"):
        lookup(
            db,
            **{**_scope(), "editorial_profile_id": "biblr-history"},
            source_text="Texto original",
        )


def test_conflicting_translation_for_same_source_is_rejected(tmp_path):
    db = tmp_path / "memory.sqlite3"
    _add(db, translated="Source text A")
    with pytest.raises(TranslationMemoryError, match="tradução aprovada diferente"):
        _add(db, translated="Source text B", reviewer="editor-2")


def test_duplicate_identical_entry_is_idempotent(tmp_path):
    db = tmp_path / "memory.sqlite3"
    first = _add(db)
    second = _add(db)
    assert first["status"] == "stored"
    assert second["status"] == "already_exists"
    assert list_entries(db)["count"] == 1


def test_concurrent_identical_insert_is_idempotent(tmp_path):
    db = tmp_path / "memory.sqlite3"
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: _add(db), range(2)))
    assert sorted(item["status"] for item in results) == [
        "already_exists",
        "stored",
    ]
    assert list_entries(db)["count"] == 1


def test_unapproved_or_unsupported_scopes_are_rejected(tmp_path):
    db = tmp_path / "memory.sqlite3"
    with pytest.raises(TranslationMemoryError):
        add_entry(
            db,
            **{**_scope(), "editorial_profile_id": "biblr-history"},
            source_text="Texto",
            translated_text="Text",
            reviewer="reviewer",
            evidence_reference="review:1",
        )
    with pytest.raises(TranslationMemoryError):
        lookup(db, **{**_scope(), "target_language": "fr"}, source_text="Texto")
    with pytest.raises(TranslationMemoryError):
        lookup(db, **{**_scope(), "source_language": []}, source_text="Texto")


def test_text_and_list_limits_are_enforced(tmp_path):
    db = tmp_path / "memory.sqlite3"
    with pytest.raises(TranslationMemoryError):
        _add(db, source="x" * 50_001)
    with pytest.raises(TranslationMemoryError):
        list_entries(db, limit=0)
