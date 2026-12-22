import pytest
from vbp.compute_runtime import ComputeRuntime

@pytest.mark.parametrize("cpu,ram,status",[(39,59,"ADMISSION_CANDIDATE"),(40,59,"BLOCKED"),(39,60,"BLOCKED"),(None,20,"BLOCKED"),(20,None,"BLOCKED")])
def test_admission(cpu,ram,status):
    result=ComputeRuntime("economico").assess_resource_admission(cpu_percent=cpu,memory_percent=ram)
    assert result["status"] == status
    assert result["execution_authorized"] is False
    assert result["resource_limits_enforced"] is False

@pytest.mark.parametrize("value",[True,-1,101,float("nan"),float("inf")])
def test_invalid_utilization(value):
    with pytest.raises(ValueError):
        ComputeRuntime("economico").assess_resource_admission(cpu_percent=value,memory_percent=20)

@pytest.mark.parametrize("value",[float("nan"),float("inf")])
def test_invalid_timeout(value):
    with pytest.raises(ValueError):
        with ComputeRuntime("economico").job_slot(timeout_seconds=value):
            pass
