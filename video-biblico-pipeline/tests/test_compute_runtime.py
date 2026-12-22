import threading
import pytest
from vbp.compute_runtime import ComputeRuntime

def test_slot_excludes_when_economic_slot_occupied():
    runtime = ComputeRuntime("economico")
    entered = threading.Event()
    release = threading.Event()
    def worker():
        with runtime.job_slot():
            entered.set()
            release.wait(2)
    thread = threading.Thread(target=worker)
    thread.start()
    assert entered.wait(1)
    try:
        with pytest.raises(TimeoutError):
            with runtime.job_slot(timeout_seconds=0.01):
                pass
    finally:
        release.set()
        thread.join(2)
    assert not thread.is_alive()

def test_slot_released_after_exception():
    runtime = ComputeRuntime("economico")
    with pytest.raises(RuntimeError):
        with runtime.job_slot():
            raise RuntimeError("fixture")
    with runtime.job_slot(timeout_seconds=0.01):
        pass

def test_unknown_profile_rejected():
    with pytest.raises(ValueError):
        ComputeRuntime("unknown")

def test_invalid_timeout_rejected():
    runtime = ComputeRuntime("economico")
    with pytest.raises(ValueError):
        with runtime.job_slot(timeout_seconds=-1):
            pass
