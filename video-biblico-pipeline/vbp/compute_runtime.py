"""In-process concurrency guard for local compute jobs.

This enforces only the profile's concurrent-job ceiling in this Python process.
It does not enforce CPU/RAM percentages or coordinate across multiple processes.
"""
from __future__ import annotations
from contextlib import contextmanager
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
            if isinstance(timeout_seconds,bool) or not isinstance(timeout_seconds,(int,float)) or timeout_seconds < 0:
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
