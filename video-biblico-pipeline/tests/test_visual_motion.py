import pytest

from vbp.media import _motion_filter
from vbp.storyboard import SUPPORTED_MOTIONS


def test_renderer_supports_every_declared_camera_motion():
    for motion in SUPPORTED_MOTIONS:
        result = _motion_filter(motion, frames=50, w=1920, h=1080, fps=25)
        assert "zoompan=" in result
        assert "s=1920x1080" in result


def test_pan_left_moves_in_reverse_horizontal_direction():
    result = _motion_filter("pan_left", frames=50, w=1920, h=1080, fps=25)
    assert "x='(iw-iw/zoom)*(1-on/50)'" in result


def test_pan_right_moves_forward_horizontal_direction():
    result = _motion_filter("pan_right", frames=50, w=1920, h=1080, fps=25)
    assert "x='(iw-iw/zoom)*on/50'" in result


def test_static_camera_does_not_apply_zoom_or_pan():
    result = _motion_filter("static", frames=50, w=1920, h=1080, fps=25)
    assert "z='1'" in result
    assert "x='iw/2-(iw/zoom/2)'" in result


def test_unknown_camera_motion_fails_closed():
    with pytest.raises(ValueError, match="não suportado"):
        _motion_filter("pan_diagonal", frames=50, w=1920, h=1080, fps=25)


def test_legacy_fixo_alias_renders_as_static_camera():
    assert _motion_filter("fixo", frames=50, w=1920, h=1080, fps=25) == _motion_filter(
        "static", frames=50, w=1920, h=1080, fps=25
    )


@pytest.mark.parametrize("motion", ["zoom_in", "zoom_out", "zoom_in_slow", "zoom_out_slow", "pan_left", "pan_right", "tilt_up"])
def test_smooth_camera_motion(motion):
    result = _motion_filter(motion + "_smooth", 50, 1920, 1080, 25)
    assert "(on/49)*(on/49)*(3-2*(on/49))" in result
    assert "s=1920x1080" in result
    assert result != _motion_filter(motion, 50, 1920, 1080, 25)


def test_smooth_single_frame():
    result = _motion_filter("zoom_in_smooth", 1, 640, 360, 25)
    assert "on/0" not in result


def test_unsupported_smooth_motion():
    with pytest.raises(ValueError):
        _motion_filter("unknown_smooth", 50, 640, 360, 25)


@pytest.mark.parametrize("motion", ["zoom_in", "zoom_out", "zoom_in_slow", "zoom_out_slow", "pan_left", "pan_right", "tilt_up"])
def test_select_smooth_camera(motion):
    from vbp.storyboard import apply_smooth_camera
    scene = {"id": 1, "movimento": motion}
    result = apply_smooth_camera(scene)
    assert result["movimento"] == motion + "_smooth"
    assert result["movimento"] in SUPPORTED_MOTIONS
    assert scene["movimento"] == motion
    assert apply_smooth_camera(result) == result


@pytest.mark.parametrize("motion", ["static", "dutch"])
def test_preserve_special_camera(motion):
    from vbp.storyboard import apply_smooth_camera
    scene = {"movimento": motion}
    assert apply_smooth_camera(scene) == scene


def test_preserve_dutch_shot():
    from vbp.storyboard import apply_smooth_camera
    scene = {"plano": "dutch_angle", "movimento": "zoom_in"}
    assert apply_smooth_camera(scene) == scene


def test_reject_unknown_camera():
    from vbp.storyboard import apply_smooth_camera
    with pytest.raises(ValueError):
        apply_smooth_camera({"movimento": "unknown"})
