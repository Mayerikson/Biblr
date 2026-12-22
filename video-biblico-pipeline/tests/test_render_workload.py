import pytest
from vbp.renderers.base import estimate_frame_workload


def test_workload():
    result = estimate_frame_workload(90, 25, 3.24)
    assert result["frames"] == 2250
    assert result["estimated_seconds"] == 7290
    assert result["estimate_only"] is True
    assert result["dispatch_authorized"] is False


def test_fractional_duration():
    assert estimate_frame_workload(1.01, 25, 1)["frames"] == 26


@pytest.mark.parametrize("duration,fps,seconds", [(0,25,1),(-1,25,1),(1,0,1),(1,121,1),(1,True,1),(1,25,0),(float("nan"),25,1),(1,25,float("inf")),(True,25,1),(1,25,True)])
def test_invalid_workload(duration,fps,seconds):
    with pytest.raises(ValueError):
        estimate_frame_workload(duration,fps,seconds)
