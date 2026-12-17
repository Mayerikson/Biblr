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
