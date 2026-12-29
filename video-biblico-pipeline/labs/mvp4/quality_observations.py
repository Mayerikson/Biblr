"""Read-only gate over annotated samples, not automatic visual detection.

Pairs fixed-view observations with the #407 plan when comparable. A historical
contact sheet can veto a defect without being treated as a matched experiment.
"""
from __future__ import annotations

from hashlib import sha256
import json
from math import hypot, isfinite
import re

from labs.mvp4.cinematic_control import SCHEMA
from vbp.character_motion import interpolate_transform, validate_trajectory


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def _numeric(value, low, high):
    return type(value) in (int, float) and low <= value <= high and isfinite(value)


def _point(value, width, height):
    _require(isinstance(value, list) and len(value) == 2
             and _numeric(value[0], 0, width - 1) and _numeric(value[1], 0, height - 1),
             "invalid observed center")
    return value


def _digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def audit_observations(evidence_bytes, evidence_digest, frame_count, frame_size, rows,
                       *, evidence_kind, plan=None, scene=None, tolerance_px=None):
    """Return sanitized blockers and coverage; never authorize production.

    Positions and focus are supplied by an observer, not inferred from pixels.
    The digest binds the observed evidence bytes (not an unavailable source clip).
    The existing plan is only comparable in its fixed 1280x720 coordinate space.
    A complete paired annotation deck is still not an artistic acceptance.
    """
    _require(isinstance(evidence_bytes, bytes) and 0 < len(evidence_bytes) <= 32 * 1024 * 1024
             and _digest(evidence_digest)
             and sha256(evidence_bytes).hexdigest() == evidence_digest, "evidence digest mismatch")
    _require(evidence_kind in ("CONTACT_SHEET", "DECODED_FRAMES", "SYNTHETIC_FIXTURE"),
             "unknown evidence kind")
    _require(_integer(frame_count, 2, 1440) and isinstance(frame_size, (tuple, list))
             and len(frame_size) == 2 and all(_integer(v, 1, 4096) for v in frame_size),
             "invalid frame contract")
    width, height = frame_size
    _require(isinstance(rows, list) and 0 < len(rows) <= frame_count, "invalid sample count")

    shot = None
    if plan is not None:
        _require(isinstance(plan, dict) and plan.get("schema") == SCHEMA
                 and plan.get("execution_eligible") is False and plan.get("status") == "FIXTURE_PASS"
                 and _digest(plan.get("controls_sha256")) and _integer(scene, 1, 3)
                 and isinstance(plan.get("shots"), list)
                 and len(plan["shots"]) == 3 and all(isinstance(s, dict) for s in plan["shots"])
                 and [s.get("scene") for s in plan["shots"]] == [1, 2, 3],
                 "invalid cinematic plan")
        shot = plan["shots"][scene - 1]
        _require(shot.get("frames_checked") == frame_count and (width, height) == (1280, 720)
                 and _numeric(tolerance_px, 0, 50), "incomparable plan dimensions or tolerance")
        validate_trajectory(shot.get("keyframes"), frame_count)
        refs = shot.get("reference_frames")
        _require(isinstance(refs, list) and len(refs) == 3 and all(isinstance(r, dict) for r in refs)
                 and [r.get("frame") for r in refs] == shot.get("anchor_frames")
                 and _integer(refs[1].get("frame"), 1, frame_count - 2)
                 and refs[0]["frame"] == 0 and refs[-1]["frame"] == frame_count - 1,
                 "invalid anchor references")
        boxes = {}
        for ref in refs:
            box = ref.get("box")
            _require(isinstance(box, list) and len(box) == 4
                     and all(_numeric(x, 0, high) for x, high in zip(box, (width,height,width,height)))
                     and box[0] < box[2] and box[1] < box[3], "invalid anchor box")
            boxes[ref["frame"]] = box
    else:
        _require(scene is None and tolerance_px is None, "unpaired observations cannot declare tolerance")

    failures, unknown, errors = [], [], []
    previous = -1
    duplicate = missing = 0
    for row in rows:
        _require(isinstance(row, dict) and set(row) == {"frame", "count", "center", "focus"},
                 "invalid observation fields")
        frame, count, center, focus = (row[k] for k in ("frame", "count", "center", "focus"))
        _require(_integer(frame, previous + 1, frame_count - 1), "unordered or invalid frame")
        previous = frame
        _require(count is None or _integer(count, 0, 16), "invalid object count")
        _require(focus in ("PASS", "FAIL", "UNKNOWN"), "invalid observed focus")
        _require(center is None or count == 1, "ambiguous center")
        if center is not None:
            _point(center, width, height)
        if count is None:
            unknown.append((frame, "OBJECT_COUNT"))
        elif count > 1:
            duplicate += 1
            failures.append((frame, "DUPLICATE_OBJECT"))
        elif count == 0:
            missing += 1
            failures.append((frame, "MISSING_OBJECT"))
        elif shot is not None:
            if center is None:
                unknown.append((frame, "CENTER"))
            else:
                expected = interpolate_transform(shot["keyframes"], frame_count, frame)
                error = hypot(center[0] - expected["x"], center[1] - expected["y"])
                errors.append(error)
                if error > tolerance_px:
                    failures.append((frame, "TRAJECTORY_ERROR"))
                if frame in boxes:
                    x0,y0,x1,y1 = boxes[frame]
                    if not (x0 <= center[0] <= x1 and y0 <= center[1] <= y1):
                        failures.append((frame, "ANCHOR_MISSED"))
        if focus == "FAIL":
            failures.append((frame, "OBSERVED_FOCUS_FAIL"))
        elif focus == "UNKNOWN":
            unknown.append((frame, "FOCUS"))

    complete = len(rows) == frame_count
    status = ("BLOCKED" if failures else "INSUFFICIENT_EVIDENCE"
              if unknown or not complete or shot is None else "OBSERVED_CONSTRAINTS_CLEAR")
    return {
        "schema": "m4-05-observation-gate-v1", "status": status,
        "evidence_kind": evidence_kind, "evidence_sha256": evidence_digest,
        "annotations_sha256": sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "comparison": "FIXED_VIEW_PLAN" if shot is not None else "UNPAIRED",
        "controls_sha256": plan["controls_sha256"] if shot is not None else None,
        "scene": scene, "tolerance_px": tolerance_px, "frame_size": [width,height],
        "frames_total": frame_count, "frames_observed": len(rows),
        "duplicate_samples": duplicate, "missing_samples": missing,
        "failures": [dict(frame=f, reason=r) for f,r in failures],
        "unknown": [dict(frame=f, reason=r) for f,r in unknown],
        "max_center_error_px": round(max(errors), 6) if errors else None,
        "automatic_object_detection": False, "automatic_focus_detection": False,
        "artistic_acceptance": "PENDING", "execution_eligible": False,
        "publication_eligible": False, "incremental_cash_brl": 0,
    }
