import pytest

from vbp.continuity_audit import ContinuityAuditError, audit_continuity


def bible():
    return {
        "schema_version": "biblr.visual_bible.v1",
        "episode_id": "DSS001",
        "version": "1.0.0",
        "scenes": [
            {"scene_id": 1, "continuity": {
                "characters": [{"entity_id": "SCRIBE", "provenance": "INFERRED",
                                "description": "Escriba adulto, túnica simples.",
                                "inference_basis": "Reconstrução ilustrativa."}],
                "locations": [], "artifacts": []}},
            {"scene_id": 2, "continuity": {
                "characters": [{"entity_id": "SCRIBE", "provenance": "INFERRED",
                                "description": "Escriba adulto, túnica simples.",
                                "inference_basis": "Reconstrução ilustrativa."}],
                "locations": [], "artifacts": []}},
        ],
    }


def test_recurring_entity_with_same_declaration_is_metadata_consistent_only():
    report = audit_continuity(bible())
    assert report["status"] == "DECLARATIONS_CONSISTENT"
    assert report["recurring_entity_count"] == 1
    assert report["finding_count"] == 0
    assert report["visual_inspection_performed"] is False
    assert report["production_approval"] is False


def test_description_drift_requires_review_and_is_not_auto_fixed():
    item = bible()
    item["scenes"][1]["continuity"]["characters"][0]["description"] = "Escriba idoso, túnica azul."
    report = audit_continuity(item)
    assert report["status"] == "REVIEW_REQUIRED"
    assert report["findings"][0]["metadata_drift"]["description"]
    assert report["findings"][0]["automatic_correction_allowed"] is False


def test_provenance_drift_requires_review():
    item = bible()
    entity = item["scenes"][1]["continuity"]["characters"][0]
    entity["provenance"] = "OBSERVED"
    entity["evidence_ref"] = "source://verified-observation-002"
    report = audit_continuity(item)
    assert report["status"] == "REVIEW_REQUIRED"
    assert "provenance" in report["findings"][0]["metadata_drift"]


def test_no_recurring_entities_is_not_assessed_not_pass():
    item = bible()
    item["scenes"][1]["continuity"]["characters"] = []
    report = audit_continuity(item)
    assert report["status"] == "NOT_ASSESSED"


def test_duplicate_entity_in_same_scene_is_rejected():
    item = bible()
    item["scenes"][0]["continuity"]["characters"].append(
        item["scenes"][0]["continuity"]["characters"][0]
    )
    with pytest.raises(ContinuityAuditError, match="duplicado"):
        audit_continuity(item)


def test_duplicate_scene_id_is_rejected():
    item = bible()
    item["scenes"][1]["scene_id"] = 1
    with pytest.raises(ContinuityAuditError, match="scene_id"):
        audit_continuity(item)


def test_approved_provenance_requires_reviewer_and_approval_reference():
    item = bible()
    entity = item["scenes"][0]["continuity"]["characters"][0]
    entity["provenance"] = "APPROVED"
    with pytest.raises(ContinuityAuditError, match="reviewer"):
        audit_continuity(item)
    entity["reviewer"] = "editor-1"
    with pytest.raises(ContinuityAuditError, match="approval_ref"):
        audit_continuity(item)


def test_observed_provenance_requires_evidence_reference():
    item = bible()
    entity = item["scenes"][0]["continuity"]["characters"][0]
    entity["provenance"] = "OBSERVED"
    with pytest.raises(ContinuityAuditError, match="evidence_ref"):
        audit_continuity(item)



def test_visual_review_plan():
    from vbp.continuity_audit import plan_visual_continuity_review
    result = plan_visual_continuity_review(bible())
    assert result["comparison_count"] == 1
    assert result["comparisons"][0]["reference_scene_id"] == 1
    assert result["comparisons"][0]["target_scene_id"] == 2
    assert result["comparisons"][0]["status"] == "NOT_ASSESSED"
    assert result["production_approval"] is False


def test_visual_review_plan_preserves_drift():
    from vbp.continuity_audit import plan_visual_continuity_review
    item = bible()
    item["scenes"][1]["continuity"]["characters"][0]["description"] = "Different appearance"
    assert plan_visual_continuity_review(item)["metadata_status"] == "REVIEW_REQUIRED"


def test_visual_review_plan_without_recurring_entities():
    from vbp.continuity_audit import plan_visual_continuity_review
    item = bible()
    item["scenes"][1]["continuity"]["characters"] = []
    assert plan_visual_continuity_review(item)["comparison_count"] == 0
