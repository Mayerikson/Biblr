"""Offline M4-05 comparison preflight: declared object motion, not media QA."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from math import hypot, isfinite

from labs.mvp4.offline_briefing_plan import plan_briefing
from vbp.character_motion import interpolate_transform, validate_trajectory

SCHEMA = "m4-05-cinematic-control-v1"
# Synthetic screen-space safeguards, NOT the human artistic rubric.
MAX_STEP_PX = 12.0
MAX_ROTATION_STEP = 15.0
MAX_SCALE_STEP = 0.1


def _exact(value, fields):
    if not isinstance(value, dict) or set(value) != set(fields):
        raise ValueError("invalid control fields")


def _number(value, low, high):
    if type(value) not in (int, float) or not low <= value <= high or not isfinite(value):
        raise ValueError("invalid control number")
    return value


def _box(value, width, height):
    if not isinstance(value, list) or len(value) != 4:
        raise ValueError("invalid anchor box")
    x0, y0, x1, y1 = (_number(v, 0, m) for v, m in zip(value, (width, height, width, height)))
    if x0 >= x1 or y0 >= y1:
        raise ValueError("empty anchor box")
    return x0, y0, x1, y1


def _inside(point, box):
    return box[0] <= point["x"] <= box[2] and box[1] <= point["y"] <= box[3]


def _union(a, b):
    return min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])


def _track(control, decision, frames, width, height):
    _exact(control, {"scene", "prop", "keyframes", "anchors"})
    prop = control["prop"]
    if (not isinstance(prop, str) or prop not in decision["before"]
            or prop not in decision["refs"]
            or set(decision["before"]) != {prop}):
        raise ValueError("one referenced tracked prop required")
    keys, anchors = control["keyframes"], control["anchors"]
    validate_trajectory(keys, frames)
    if not isinstance(anchors, list) or len(anchors) != 3:
        raise ValueError("initial, intermediate and final anchors required")

    times, boxes, states = [], [], []
    for a in anchors:
        _exact(a, {"frame", "state", "box", "subject_depth", "focus_near", "focus_far"})
        frame = a["frame"]
        if type(frame) is not int or not 0 <= frame < frames:
            raise ValueError("invalid anchor frame")
        times.append(frame)
        box = _box(a["box"], width, height)
        boxes.append(box)
        if not _inside(interpolate_transform(keys, frames, frame), box):
            raise ValueError("anchor target missed")
        depth, near, far = (_number(a[k], 0.001, 1000)
                            for k in ("subject_depth", "focus_near", "focus_far"))
        if not near <= depth <= far or near >= far:
            raise ValueError("declared focus misses prop")
        states.append(a["state"])
    if not 0 == times[0] < times[1] < times[2] == frames - 1:
        raise ValueError("invalid anchor order")
    before, after = decision["before"][prop], decision["after"][prop]
    if states[0] != before or states[-1] != after or states[1] not in (before, after):
        raise ValueError("anchor state conflicts with storyboard")

    points = [interpolate_transform(keys, frames, frame) for frame in range(frames)]
    corridors = [_union(boxes[0], boxes[1]), _union(boxes[1], boxes[2])]
    max_step = max_rotation = max_scale = 0.0
    for frame, point in enumerate(points):
        if not _inside(point, corridors[0 if frame <= times[1] else 1]):
            raise ValueError("trajectory overshoots declared corridor")
        if frame:
            previous = points[frame - 1]
            max_step = max(max_step, hypot(point["x"] - previous["x"], point["y"] - previous["y"]))
            max_rotation = max(max_rotation, abs(point["rotation"] - previous["rotation"]))
            max_scale = max(max_scale, abs(point["scale"] - previous["scale"]))
    if (max_step > MAX_STEP_PX or max_rotation > MAX_ROTATION_STEP
            or max_scale > MAX_SCALE_STEP):
        raise ValueError("trajectory exceeds synthetic per-frame motion limit")
    if before != after and max_step == max_rotation == 0:
        raise ValueError("declared state change lacks object motion")
    return {
        "scene": control["scene"], "prop": prop, "candidate": decision["candidate"],
        "frames_checked": frames, "anchor_frames": times,
        "max_step_px": round(max_step, 6), "max_rotation_step_deg": round(max_rotation, 6),
        "max_scale_step": round(max_scale, 6),
        "keyframes": deepcopy(keys),
        "reference_frames": [dict(deepcopy(a), transform=points[a["frame"]]) for a in anchors],
        "start": points[0], "end": points[-1],
        "focus": "DECLARED_ANCHORS_ONLY", "router_status": decision["router_status"],
    }


def plan_cinematic_controls(brief, controls):
    """Extend the existing synthetic briefing with a fixed-view previs proof.

    All shots use one shared screen-coordinate layout; camera changes and
    actual subject size, optics, occlusion, physical interaction and pixels
    are outside this fixture. State and depth are authored, not inferred.
    """
    plan = plan_briefing(brief)
    if plan["execution_eligible"] or plan["media"] != "NOT_RUN":
        raise ValueError("fixture cannot authorize production")
    if not isinstance(controls, list) or len(controls) != len(plan["timeline"]):
        raise ValueError("one control per planned shot required")
    width = plan["render_contract_estimate"]["width"]
    height = plan["render_contract_estimate"]["height"]
    result = []
    for control, decision, shot in zip(controls, plan["scene_decisions"], plan["timeline"]):
        if not isinstance(control, dict) or type(control.get("scene")) is not int or control["scene"] != decision["scene"]:
            raise ValueError("control scene does not match storyboard")
        row = _track(control, decision, shot["frames"], width, height)
        if result and (result[-1]["prop"] != row["prop"] or result[-1]["end"] != row["start"]):
            raise ValueError("fixed-view transform discontinuity across cut")
        result.append(row)
    return {
        "schema": SCHEMA, "briefing_id": plan["briefing_id"],
        "briefing_sha256": plan["input_sha256"], "status": "FIXTURE_PASS",
        "controls_sha256": sha256(json.dumps(controls, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "shots": result, "frames_checked": sum(r["frames_checked"] for r in result),
        "fixed_view_continuity": "PASS", "observed_visual_quality": "NOT_RUN",
        "physical_interaction": "NOT_ASSESSED", "editorial_approval": "PENDING",
        "execution_eligible": False, "media": "NOT_RUN", "incremental_cash_brl": 0,
    }
