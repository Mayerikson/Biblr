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


@pytest.mark.parametrize("technique,module,name", [
    ("character_2d", "character_motion", "prepare_character_assets"),
    ("rigged_2d", "character_rigging", "prepare_rig_assets"),
    ("multi_rig_2d", "character_rigging", "prepare_multi_rig_assets"),
])
def test_existing_loader_delegation(monkeypatch, tmp_path, technique, module, name):
    import importlib
    from vbp.asset_preparation import prepare_existing_character_assets
    scene = {"id": 1}
    sentinel = object()
    def loader(*args):
        assert args == (scene, tmp_path, 20)
        return sentinel
    monkeypatch.setattr(importlib.import_module("vbp." + module), name, loader)
    assert prepare_existing_character_assets(technique, scene, tmp_path, 20) is sentinel

def test_no_character_loader_for_direct_video(tmp_path):
    from vbp.asset_preparation import prepare_existing_character_assets
    with pytest.raises(ValueError):
        prepare_existing_character_assets("text_to_video", {"id": 1}, tmp_path, 20)


def test_existing_mask_preserves_transparency():
    from PIL import Image
    from vbp.asset_preparation import apply_existing_mask
    image = Image.new("RGBA", (2, 1), (20, 40, 60, 128))
    mask = Image.new("L", (2, 1), 255)
    mask.putpixel((1, 0), 0)
    result = apply_existing_mask(image, mask)
    assert list(result.getchannel("A").getdata()) == [128, 0]
    assert image.getpixel((1, 0))[3] == 128

@pytest.mark.parametrize("mode,size", [("RGB", (2, 2)), ("L", (1, 1))])
def test_invalid_mask(mode, size):
    from PIL import Image
    from vbp.asset_preparation import apply_existing_mask
    with pytest.raises(ValueError):
        apply_existing_mask(Image.new("RGB", (2, 2)), Image.new(mode, size))


def test_mask_identity_tracks_both_inputs():
    from vbp.asset_preparation import masked_asset_identity
    a, b, c = "a"*64, "b"*64, "c"*64
    assert masked_asset_identity(a,b) == masked_asset_identity(a,b)
    assert masked_asset_identity(a,b) != masked_asset_identity(c,b)
    assert masked_asset_identity(a,b) != masked_asset_identity(a,c)
    with pytest.raises(ValueError):
        masked_asset_identity(a,"invalid")
