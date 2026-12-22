"""Advisory local/cloud resource profiles; policy only, no process execution."""
from dataclasses import dataclass

@dataclass(frozen=True)
class ComputeProfile:
    name: str
    max_parallel_jobs: int
    max_cpu_percent: int
    max_memory_percent: int
    allow_cloud: bool

PROFILES = {
    "economico": ComputeProfile("economico", 1, 40, 60, False),
    "equilibrado": ComputeProfile("equilibrado", 2, 70, 75, True),
    "desempenho": ComputeProfile("desempenho", 0, 90, 85, True),
}

def get_compute_profile(name: str, *, cloud_opt_in: bool = False) -> dict:
    if name not in PROFILES:
        raise ValueError("unknown compute profile")
    if type(cloud_opt_in) is not bool:
        raise ValueError("cloud_opt_in must be boolean")
    profile = PROFILES[name]
    return {
        "profile": profile.name,
        "max_parallel_jobs": profile.max_parallel_jobs,
        "max_cpu_percent": profile.max_cpu_percent,
        "max_memory_percent": profile.max_memory_percent,
        "cloud_available": profile.allow_cloud and cloud_opt_in,
        "cloud_requires_explicit_opt_in": profile.allow_cloud,
        "execution_authorized": False,
        "resource_limits_enforced": False,
    }

def recommend_execution(*, estimate_seconds: float | None, local_available: bool,
                        cloud_opt_in: bool, cloud_estimate_seconds: float | None = None) -> dict:
    if type(local_available) is not bool or type(cloud_opt_in) is not bool:
        raise ValueError("availability and opt-in flags must be boolean")
    if not local_available and not (cloud_opt_in and cloud_estimate_seconds is not None):
        return {"recommendation":"BLOCKED","reason":"no_qualified_execution_target","execution_authorized":False}
    if cloud_opt_in and cloud_estimate_seconds is not None and (estimate_seconds is None or cloud_estimate_seconds < estimate_seconds):
        return {"recommendation":"CLOUD","reason":"lower_estimated_time","execution_authorized":False}
    if local_available:
        return {"recommendation":"LOCAL","reason":"local_available_and_cloud_not_better","execution_authorized":False}
    return {"recommendation":"CLOUD","reason":"local_unavailable_with_explicit_opt_in","execution_authorized":False}
