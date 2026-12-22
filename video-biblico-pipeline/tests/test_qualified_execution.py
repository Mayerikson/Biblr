import pytest
from vbp.compute_profiles import recommend_qualified_execution as recommend

def decide(**kwargs):
    return recommend(**({"profile_name":"equilibrado","local_qualified":True,
                        "cloud_qualified":True,"cloud_opt_in":True,
                        "local_seconds":20,"cloud_seconds":10}|kwargs))

@pytest.mark.parametrize("overrides,expected",[
    ({}, "CLOUD"),
    ({"profile_name":"economico"}, "LOCAL"),
    ({"cloud_qualified":False}, "LOCAL"),
    ({"cloud_opt_in":False}, "LOCAL"),
    ({"local_seconds":None}, "LOCAL"),
    ({"preference":"cloud","profile_name":"economico"}, "BLOCKED"),
    ({"preference":"local","local_qualified":False}, "BLOCKED"),
    ({"local_qualified":False,"cloud_qualified":False}, "BLOCKED"),
])
def test_decisions(overrides,expected):
    result=decide(**overrides)
    assert result["recommendation"] == expected
    assert result["execution_authorized"] is False

@pytest.mark.parametrize("value",[float("nan"),float("inf"),-1,True,0])
def test_invalid_estimates(value):
    with pytest.raises(ValueError):
        decide(local_seconds=value)
