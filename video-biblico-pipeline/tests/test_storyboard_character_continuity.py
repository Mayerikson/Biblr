import pytest
from vbp.continuity_audit import audit_storyboard_characters, ContinuityAuditError


def board(description="Blue jacket", seed=42):
    return {"cenas": [{"id": 1, "personagens": [{"id": "actor_a", "descricao": "Blue jacket", "seed": 42}]}, {"id": 2, "personagens": [{"id": "actor_a", "descricao": description, "seed": seed}]}]}


def test_consistent_character():
    result = audit_storyboard_characters(board())
    assert result["status"] == "DECLARATIONS_CONSISTENT"
    assert result["recurring_character_count"] == 1
    assert result["production_approval"] is False
    assert result["visual_inspection_performed"] is False


@pytest.mark.parametrize("description,seed", [("Red jacket",42),("Blue jacket",43),("",42),("Blue jacket",None),("Blue jacket",True)])
def test_identity_drift(description,seed):
    assert audit_storyboard_characters(board(description,seed))["status"] == "REVIEW_REQUIRED"


def test_duplicate_scene():
    value = board()
    value["cenas"][1]["id"] = 1
    with pytest.raises(ContinuityAuditError):
        audit_storyboard_characters(value)


def test_no_characters():
    assert audit_storyboard_characters({"cenas": [{"id": 1}]})["status"] == "NOT_ASSESSED"
