"""Conservative advisory estimates from matching synthetic compute evidence."""
import math
from .renderers.base import estimate_frame_workload

MATCH_FIELDS = ("host_id", "ffmpeg_version", "case", "resolution", "encoder", "preset", "fps")

def estimate_from_measurement(measurement, target, *, duration_seconds, safety_factor=1.25):
    if isinstance(safety_factor, bool) or not isinstance(safety_factor,(int,float)) or not math.isfinite(safety_factor) or safety_factor < 1:
        raise ValueError("invalid safety factor")
    for key in MATCH_FIELDS:
        if key not in measurement or key not in target or measurement[key] != target[key]:
            return {"status":"INSUFFICIENT_DATA","reason":"measurement_context_mismatch","dispatch_authorized":False}
        if key != "fps" and (not isinstance(target[key],str) or not target[key].strip()):
            raise ValueError("invalid measurement context")
    frames = measurement.get("frames")
    elapsed = measurement.get("rtime_s")
    if measurement.get("status") != "PASS" or type(frames) is not int or frames <= 0 or isinstance(elapsed,bool) or not isinstance(elapsed,(int,float)) or not math.isfinite(elapsed) or elapsed <= 0:
        return {"status":"INSUFFICIENT_DATA","reason":"invalid_measurement","dispatch_authorized":False}
    estimate = estimate_frame_workload(duration_seconds,target["fps"],elapsed/frames*safety_factor)
    return {**estimate,"status":"SYNTHETIC_ESTIMATE","safety_factor":safety_factor,
            "quality_status":"NOT_ASSESSED","resource_limits_enforced":False}
