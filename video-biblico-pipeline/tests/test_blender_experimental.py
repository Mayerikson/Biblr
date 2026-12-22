import pytest
from vbp.renderers.base import RenderRequest, validate_renderer_contract
from vbp.renderers.blender_experimental import BlenderExperimentalRenderer
from vbp.obs import StageResult


def test_experimental_contract(tmp_path):
    renderer = BlenderExperimentalRenderer()
    validate_renderer_contract(renderer, "blender-experimental")
    request = RenderRequest({"cenas": [{"id": 1}]}, tmp_path, None, "test")
    assert "storyboard_render_not_qualified" in renderer.validate(request)
    estimate = renderer.estimate(request)
    assert estimate["frames"] == 48
    assert estimate["estimated_seconds"] == 43.24
    assert estimate["width"] == 320 and estimate["height"] == 180
    assert not estimate["applies_to_request"]
    assert not estimate["dispatch_authorized"]
    assert not estimate["production_approved"]
    with pytest.raises(StageResult):
        renderer.render(request)
    assert not list(tmp_path.iterdir())
