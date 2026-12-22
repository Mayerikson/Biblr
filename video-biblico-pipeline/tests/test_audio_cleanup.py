import shutil
import subprocess
import pytest
from vbp.audio_treatment import plan_treatment


def test_cleanup_opt_in():
    assert plan_treatment(cleanup={})["status"] == "BYPASS"
    plan = plan_treatment(cleanup={"noise_reduction_db": 6, "deess_intensity": 0.2})
    assert plan["filter_chain"] == "afftdn=nr=6:nf=-50,deesser=i=0.2:m=0.3:f=0.5"
    assert not plan["execution_authorized"]


@pytest.mark.parametrize("cleanup", [{"noise_reduction_db": 13}, {"deess_intensity": 0.4}, {"unknown": 1}])
def test_bounds(cleanup):
    with pytest.raises(ValueError):
        plan_treatment(cleanup=cleanup)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="FFmpeg unavailable")
def test_filter_execution():
    chain = plan_treatment(cleanup={"noise_reduction_db": 6, "deess_intensity": 0.2})["filter_chain"]
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi",
                    "-i", "sine=frequency=7000:sample_rate=48000:duration=1",
                    "-af", chain, "-f", "null", "-"], check=True, timeout=30, capture_output=True)
