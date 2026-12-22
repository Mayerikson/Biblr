"""In-process concurrency guard for local compute jobs.

This enforces only the concurrent-job ceiling of this runtime instance.
It does not enforce CPU/RAM percentages or coordinate across multiple processes.
"""
from __future__ import annotations
from contextlib import contextmanager
import math
from threading import BoundedSemaphore
from .compute_profiles import PROFILES

class ComputeRuntime:
    def __init__(self, profile_name: str):
        if profile_name not in PROFILES:
            raise ValueError("unknown compute profile")
        self.profile = PROFILES[profile_name]
        self._slots = BoundedSemaphore(self.profile.max_parallel_jobs)

    @contextmanager
    def job_slot(self, *, timeout_seconds: float | None = None):
        if timeout_seconds is not None:
            if isinstance(timeout_seconds,bool) or not isinstance(timeout_seconds,(int,float)) or not math.isfinite(timeout_seconds) or timeout_seconds < 0:
                raise ValueError("invalid slot timeout")
            acquired = self._slots.acquire(timeout=timeout_seconds)
        else:
            acquired = self._slots.acquire()
        if not acquired:
            raise TimeoutError("compute profile concurrency limit reached")
        try:
            yield
        finally:
            self._slots.release()


    def assess_resource_admission(self, *, cpu_percent: float | None,
                                  memory_percent: float | None) -> dict:
        """Evaluate a host utilization snapshot, not an OS resource limit."""
        for value in (cpu_percent, memory_percent):
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))
                                      or not math.isfinite(value) or not 0 <= value <= 100):
                raise ValueError("invalid utilization percentage")
        reasons = []
        if cpu_percent is None or memory_percent is None:
            reasons.append("missing_utilization_measurement")
        if cpu_percent is not None and cpu_percent >= self.profile.max_cpu_percent:
            reasons.append("cpu_threshold_reached")
        if memory_percent is not None and memory_percent >= self.profile.max_memory_percent:
            reasons.append("memory_threshold_reached")
        return {"status": "BLOCKED" if reasons else "ADMISSION_CANDIDATE",
                "reasons": reasons, "profile": self.profile.name,
                "resource_limits_enforced": False, "execution_authorized": False}
