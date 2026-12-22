import pytest
from vbp.character_sheet import plan_character_sheet, validate_sheet_coverage, REQUIRED_VIEWS
from vbp.visual_bible import VisualBibleError


def characters():
    return [dict(entity_id=name, identity_version="1", appearance=name,
                 wardrobe_version="1", wardrobe="original")
            for name in ("explorer", "robot")]


def references():
    return {c["entity_id"]: [s for s in plan_character_sheet(characters())["slots"]
                            if s["entity_id"] == c["entity_id"]] for c in characters()}


def test_plan_is_deterministic_and_neutral():
    plan = plan_character_sheet(characters())
    assert plan == plan_character_sheet(characters())
    assert len(plan["slots"]) == 2 * len(REQUIRED_VIEWS)
    assert plan["generation_status"] == "NOT_RUN"


def test_complete_coverage_not_artistic_approval():
    report = validate_sheet_coverage(characters(), references())
    assert report["coverage_status"] == "PASS"
    assert report["artistic_status"] == "NOT_ASSESSED"
    assert not report["publication_eligible"]


def test_missing_view():
    refs = references()
    refs["robot"].pop()
    assert validate_sheet_coverage(characters(), refs)["coverage_status"] == "NOT_ASSESSED"


@pytest.mark.parametrize("field,value", [("view", "unknown"), ("identity_version", "2"),
                                         ("wardrobe_version", "2")])
def test_invalid_reference(field, value):
    refs = references()
    refs["robot"][0][field] = value
    with pytest.raises(VisualBibleError):
        validate_sheet_coverage(characters(), refs)


def test_duplicate_view():
    refs = references()
    refs["robot"].append(refs["robot"][0])
    with pytest.raises(VisualBibleError):
        validate_sheet_coverage(characters(), refs)
