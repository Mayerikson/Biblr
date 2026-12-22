import pytest
from vbp.compute_profiles import get_compute_profile, recommend_execution

def test_economic_profile_is_local_only():
    result = get_compute_profile("economico", cloud_opt_in=True)
    assert result["max_parallel_jobs"] == 1
    assert not result["cloud_available"]
    assert not result["execution_authorized"]
    assert not result["resource_limits_enforced"]

def test_balanced_cloud_requires_opt_in():
    assert not get_compute_profile("equilibrado")["cloud_available"]
    assert get_compute_profile("equilibrado", cloud_opt_in=True)["cloud_available"]

def test_performance_profile_is_bounded():
    result = get_compute_profile("desempenho", cloud_opt_in=True)
    assert result["max_parallel_jobs"] == 4
    assert result["max_cpu_percent"] <= 100
    assert result["max_memory_percent"] <= 100

def test_unknown_profile_rejected():
    with pytest.raises(ValueError):
        get_compute_profile("turbo")

def test_cloud_wins_only_when_opted_in_and_faster():
    result = recommend_execution(estimate_seconds=100,local_available=True,
                                 cloud_opt_in=True,cloud_estimate_seconds=40)
    assert result["recommendation"] == "CLOUD"
    assert not result["execution_authorized"]

def test_no_cloud_without_opt_in():
    result = recommend_execution(estimate_seconds=100,local_available=True,
                                 cloud_opt_in=False,cloud_estimate_seconds=1)
    assert result["recommendation"] == "LOCAL"

def test_block_when_no_qualified_target():
    assert recommend_execution(estimate_seconds=None,local_available=False,
                               cloud_opt_in=False)["recommendation"] == "BLOCKED"

def test_invalid_flags():
    with pytest.raises(ValueError):
        recommend_execution(estimate_seconds=10,local_available=1,cloud_opt_in=False)
