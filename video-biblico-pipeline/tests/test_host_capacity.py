from vbp.host_capacity import inspect_host, _memory_bytes

def test_host_inventory_shape():
    result = inspect_host()
    assert result["platform"]
    assert result["architecture"]
    assert result["logical_cpu_count"] is None or result["logical_cpu_count"] > 0
    assert result["total_memory_bytes"] is None or result["total_memory_bytes"] > 0
    assert result["gpu"]["status"] == "NOT_PROBED"
    assert result["cloud"]["status"] == "NOT_PROBED"
    assert result["execution_authorized"] is False
    assert result["resource_limits_enforced"] is False

def test_memory_probe_is_optional():
    value = _memory_bytes()
    assert value is None or (type(value) is int and value > 0)
