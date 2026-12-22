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
    "desempenho": ComputeProfile("desempenho", 4, 90, 85, True),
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


def recommend_qualified_execution(*, profile_name: str, preference: str = "auto",
                                  local_qualified: bool, cloud_qualified: bool,
                                  cloud_opt_in: bool = False,
                                  local_seconds: float | None = None,
                                  cloud_seconds: float | None = None) -> dict:
    """Advisory decision after independent quality, rights and budget gates.

    Qualification flags must come from the caller's evidence checks.
    This function does not verify those checks or authorize dispatch.
    """
    import math
    if preference not in ("auto", "local", "cloud"):
        raise ValueError("unknown execution preference")
    for flag in (local_qualified, cloud_qualified, cloud_opt_in):
        if type(flag) is not bool:
            raise ValueError("qualification and opt-in must be boolean")
    for value in (local_seconds, cloud_seconds):
        if value is not None and (isinstance(value, bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value <= 0):
            raise ValueError("invalid time estimate")
    profile = get_compute_profile(profile_name, cloud_opt_in=cloud_opt_in)
    cloud_allowed = profile["cloud_available"] and cloud_qualified
    def decision(target, reason):
        return {"recommendation":target,"reason":reason,"execution_authorized":False,
                "qualification_source":"CALLER_DECLARED","resource_limits_enforced":False}
    if preference == "local":
        return decision("LOCAL" if local_qualified else "BLOCKED","manual_local_preference")
    if preference == "cloud":
        return decision("CLOUD" if cloud_allowed else "BLOCKED","manual_cloud_preference")
    if local_qualified:
        if cloud_allowed and local_seconds is not None and cloud_seconds is not None and cloud_seconds < local_seconds:
            return decision("CLOUD","qualified_cloud_faster")
        return decision("LOCAL","qualified_local_preferred")
    if cloud_allowed:
        return decision("CLOUD","qualified_local_unavailable")
    return decision("BLOCKED","no_qualified_target")
