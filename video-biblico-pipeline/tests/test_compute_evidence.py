import pytest
from vbp.compute_evidence import estimate_from_measurement

def fixture():
    target = dict(host_id="fixture",ffmpeg_version="fixture",case="composition",
                  resolution="1920x1080",encoder="libx264",preset="medium",fps=24)
    return dict(target,status="PASS",frames=240,rtime_s=8),target

def test_estimate():
    measurement,target = fixture()
    result = estimate_from_measurement(measurement,target,duration_seconds=60)
    assert result["frames"] == 1440
    assert result["estimated_seconds"] == 60
    assert not result["dispatch_authorized"]
    assert not result["resource_limits_enforced"]

@pytest.mark.parametrize("field,value",[("host_id","other"),("encoder","h264_amf"),("fps",30),("resolution","3840x2160"),("preset","fast")])
def test_context_mismatch(field,value):
    measurement,target = fixture()
    target[field] = value
    assert estimate_from_measurement(measurement,target,duration_seconds=60)["status"] == "INSUFFICIENT_DATA"

@pytest.mark.parametrize("elapsed",[0,-1,float("nan"),True])
def test_invalid_measurement(elapsed):
    measurement,target = fixture()
    measurement["rtime_s"] = elapsed
    assert estimate_from_measurement(measurement,target,duration_seconds=60)["status"] == "INSUFFICIENT_DATA"

def test_invalid_margin():
    measurement,target = fixture()
    with pytest.raises(ValueError):
        estimate_from_measurement(measurement,target,duration_seconds=60,safety_factor=.9)
