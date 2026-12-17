import hashlib

import pytest

from vbp import localization


def _package():
    segments = [
        {
            "segment_id": "seg-001",
            "source_text": "Os manuscritos foram encontrados em Qumran.",
            "translated_text": "The manuscripts were found at Qumran.",
            "claim_ids": ["claim-001"],
            "citation_ids": ["citation-001"],
        },
        {
            "segment_id": "seg-002",
            "source_text": "A datação permanece discutida.",
            "translated_text": "The dating remains debated.",
            "claim_ids": ["claim-002"],
            "citation_ids": ["citation-002", "citation-003"],
        },
    ]
    return {
        "schema_version": localization.PACKAGE_VERSION,
        "episode_id": "DSS001",
        "editorial_profile_id": "biblr-biblical",
        "source_language": "pt-BR",
        "target_language": "en",
        "source_content_sha256": localization.source_segments_sha256(segments),
        "segments": segments,
        "translation_provider": "test-provider",
        "translation_model": "test-model",
        "status": "PENDING_LINGUISTIC_REVIEW",
    }


def test_language_catalog_has_pt_br_and_four_target_languages():
    languages = localization.list_languages()
    assert [item["code"] for item in languages] == ["pt-BR", "en", "es", "zh-CN", "ru"]
    assert [item["code"] for item in languages if item["role"] == "target"] == [
        "en", "es", "zh-CN", "ru"
    ]


def test_plan_is_planning_only_and_blocks_release_for_all_target_languages():
    plan = localization.build_localization_plan(episode_id="DSS001")
    assert plan["status"] == "PLANNING_ONLY"
    assert plan["translation_execution_enabled"] is False
    assert plan["automatic_approval_enabled"] is False
    assert plan["target_languages"] == ["en", "es", "zh-CN", "ru"]
    assert all(item["release_gate"] == "BLOCKED" for item in plan["variants"])


def test_plan_rejects_draft_editorial_profiles():
    with pytest.raises(localization.LocalizationError, match="não está ativo"):
        localization.build_localization_plan("biblr-history")


@pytest.mark.parametrize("targets", [[], ["en", "en"], ["pt-BR"], ["fr"], ["zh-TW"]])
def test_plan_rejects_invalid_or_unsupported_targets(targets):
    with pytest.raises(localization.LocalizationError):
        localization.build_localization_plan(target_languages=targets)


def test_valid_translation_package_preserves_provenance_and_requires_review():
    result = localization.validate_translation_package(_package())
    assert result["status"] == "VALID_PENDING_HUMAN_REVIEW"
    assert result["segment_count"] == 2
    assert result["claim_references"] == 2
    assert result["citation_references"] == 3
    assert result["release_authorized"] is False


def test_package_rejects_source_content_hash_mismatch():
    record = _package()
    record["segments"][0]["source_text"] = "Changed source"
    with pytest.raises(localization.LocalizationError, match="não corresponde"):
        localization.validate_translation_package(record)


def test_package_rejects_missing_citations_and_duplicate_segments():
    record = _package()
    record["segments"][1]["segment_id"] = "seg-001"
    with pytest.raises(localization.LocalizationError, match="duplicado"):
        localization.validate_translation_package(record)


@pytest.mark.parametrize("status", ["APPROVED", "PUBLISHED", "RELEASED"])
def test_package_cannot_self_approve_or_publish(status):
    record = _package()
    record["status"] = status
    with pytest.raises(localization.LocalizationError, match="aprovação/publicação"):
        localization.validate_translation_package(record)


def test_package_rejects_non_active_profile_and_source_language_mismatch():
    record = _package()
    record["editorial_profile_id"] = "biblr-history"
    with pytest.raises(localization.LocalizationError):
        localization.validate_translation_package(record)
    record = _package()
    record["source_language"] = "en"
    with pytest.raises(localization.LocalizationError, match="diverge"):
        localization.validate_translation_package(record)
