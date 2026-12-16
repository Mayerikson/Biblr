import json

import pytest

from vbp.editorial_profiles import (
    EditorialProfileError,
    list_profiles,
    load_profile,
    validate_profile,
)


def test_biblical_profile_is_active_and_declares_domain_boundaries():
    profile = load_profile("biblr-biblical")
    assert profile.status == "active"
    assert profile.domain == "biblical"
    assert "interpretação teológica" in profile.research["distinctions"]
    assert "evidência arqueológica" in profile.research["distinctions"]


def test_future_history_and_science_profiles_are_templates_not_active():
    profiles = {item["editorial_profile_id"]: item for item in list_profiles()}
    assert profiles["biblr-history"]["status"] == "draft"
    assert profiles["biblr-science"]["status"] == "draft"
    with pytest.raises(EditorialProfileError, match="não está ativo"):
        load_profile("biblr-history")


def test_profile_rejects_mismatched_id_and_missing_research_policy(tmp_path):
    record = {
        "schema_version": "biblr.editorial_profile.v1",
        "editorial_profile_id": "biblr-test",
        "status": "active",
        "display_name": "Test",
        "domain": "test",
        "language": "pt-BR",
        "audience": "test audience",
        "research": {"source_priorities": ["primary"], "distinctions": ["fact"], "query_guidance": "be conservative"},
        "editorial": {"principles": ["accuracy"], "visual_rules": ["label reconstructions"], "review_roles": ["human review"]},
    }
    with pytest.raises(EditorialProfileError):
        validate_profile(record)

    tmp_path.joinpath("biblr-test.json").write_text(
        json.dumps({**record, "editorial_profile_id": "biblr-other"}),
        encoding="utf-8",
    )
    with pytest.raises(EditorialProfileError, match="ID declarado"):
        load_profile("biblr-test", root=tmp_path, require_active=False)
