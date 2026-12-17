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


def test_approved_exact_match_is_reused_with_provenance(tmp_path):
    db = tmp_path / "memory.sqlite3"
    created = add_entry(
        db, **_scope(),
        source_text="  Os manuscritos   foram encontrados. ",
        translated_text="The manuscripts were discovered.",
        reviewer="editor-1",
        evidence_reference="review:ticket-42",
    )
    assert created["status"] == "stored"
    hit = lookup(db, **_scope(), source_text="Os manuscritos foram encontrados.")
    assert hit["status"] == "hit"
    assert hit["exact_match"] is True
    assert hit["translation"] == "The manuscripts were discovered."
    assert hit["reviewer"] == "editor-1"
    assert hit["release_authorized"] is False


def test_lookup_is_scoped_to_editorial_profile_and_target_locale(tmp_path):
    db = tmp_path / "memory.sqlite3"
    add_entry(db, **_scope(), source_text="Texto original", translated_text="Source text",
              reviewer="reviewer", evidence_reference="review:1")
    assert lookup(db, **{**_scope(), "target_language": "es"},
                  source_text="Texto original")["status"] == "miss"
    with pytest.raises(TranslationMemoryError, match="não está ativo"):
        lookup(db, **{**_scope(), "editorial_profile_id": "biblr-history"},
               source_text="Texto original")


def test_conflicting_translation_for_same_source_is_rejected(tmp_path):
    db = tmp_path / "memory.sqlite3"
    add_entry(db, **_scope(), source_text="Texto", translated_text="Text A",
              reviewer="reviewer", evidence_reference="review:1")
    try:
        add_entry(db, **_scope(), source_text="Texto", translated_text="Text B",
                  reviewer="reviewer-2", evidence_reference="review:2")
    except TranslationMemoryError as exc:
        assert "tradução aprovada diferente" in str(exc)
    else:
        raise AssertionError("conflicting approved translation must be rejected")


def test_duplicate_identical_entry_is_idempotent(tmp_path):
    db = tmp_path / "memory.sqlite3"
    kwargs = {**_scope(), "source_text": "Texto", "translated_text": "Text",
              "reviewer": "reviewer", "evidence_reference": "review:1"}
    first = add_entry(db, **kwargs)
    second = add_entry(db, **kwargs)
    assert first["status"] == "stored"
    assert second["status"] == "already_exists"
    assert list_entries(db)["count"] == 1


def test_unapproved_or_unsupported_scopes_are_rejected(tmp_path):
    db = tmp_path / "memory.sqlite3"
    import pytest
    with pytest.raises(TranslationMemoryError):
        add_entry(db, **{**_scope(), "editorial_profile_id": "biblr-history"},
                  source_text="Texto", translated_text="Text",
                  reviewer="reviewer", evidence_reference="review:1")
    with pytest.raises(TranslationMemoryError):
        lookup(db, **{**_scope(), "target_language": "fr"}, source_text="Texto")
