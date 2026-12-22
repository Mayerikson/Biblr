import pytest
from vbp.asset_preparation import plan_asset_preparation

@pytest.mark.parametrize("technique", ["text_to_video", "motion_graphics"])
def test_no_forced_images(technique):
    assert plan_asset_preparation(technique)["required"] == []

def test_reference_only():
    assert plan_asset_preparation("image_to_video")["missing"] == ["reference_image"]

def test_reuse_is_not_validation():
    result = plan_asset_preparation("multi_rig_2d", ["multi_rig_assets"])
    assert result["reuse_candidates"] == ["multi_rig_assets"]
    assert result["missing"] == []
    assert result["validation_status"] == "NOT_RUN"
    assert result["publication_eligible"] is False

@pytest.mark.parametrize("technique", ["unknown", None, []])
def test_unknown_technique(technique):
    with pytest.raises(ValueError):
        plan_asset_preparation(technique)

def test_invalid_declarations():
    with pytest.raises(ValueError):
        plan_asset_preparation("3d", "scene_3d")
