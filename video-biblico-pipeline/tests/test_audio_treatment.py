import pytest
from vbp.audio_treatment import plan_treatment


def test_bypass():
    assert plan_treatment()["status"] == "BYPASS"
    assert plan_treatment()["filter_chain"] == ""


def test_candidate():
    result = plan_treatment(eq=[{"frequency_hz": 250, "gain_db": -2, "q": 1}],
                            compression={"threshold_dbfs": -20, "ratio": 2,
                                         "attack_ms": 20, "release_ms": 150})
    assert result["filter_chain"] == "equalizer=f=250:t=q:w=1:g=-2,acompressor=threshold=0.1:ratio=2:attack=20:release=150:makeup=1"
    assert not result["execution_authorized"]


@pytest.mark.parametrize("gain", [7, float("nan"), True, "2,volume=10"])
def test_invalid_gain(gain):
    with pytest.raises(ValueError):
        plan_treatment(eq=[{"frequency_hz": 250, "gain_db": gain, "q": 1}])
