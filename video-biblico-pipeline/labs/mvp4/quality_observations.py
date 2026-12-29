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


PHASE_SCHEMA = "m4-05-occlusion-phase-plan-v1"
PHASE_AUDIT_SCHEMA = "m4-05-phased-observation-gate-v1"


def _json_sha256(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def _phase_box(box, width, height):
    _require(isinstance(box, list) and len(box) == 4
             and all(_numeric(v, 0, bound)
                     for v, bound in zip(box, (width, height, width, height)))
             and box[0] < box[2] and box[1] < box[3], "invalid phase box")
    return box


def _in_box(point, box):
    return (point is not None and box[0] <= point[0] <= box[2]
            and box[1] <= point[1] <= box[3])


def _occluder_id(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", value) is not None


def audit_phased_observations(evidence_bytes, evidence_digest, frame_count,
                              frame_size, rows, *, evidence_kind, plan, scene,
                              tolerance_px, phase_contract, phase_digest):
    """Opt-in fixed-view QA for one visible approach, descent and final occlusion.

    Keep the v1 always-visible gate unchanged. A separately digest-bound
    declaration specifies the expected phases and screen-space edge; only
    paired observations with a witnessed partial-to-full occlusion transition
    may explain a missing visible object. All labels and centers are supplied
    by the observer (a partial view's center must be the estimated *whole*
    object center, or None if uncertain). No pixel/physics/rights inference.

    This bounded profile assumes a downward projected descent (screen y grows)
    and no return after full occlusion. Bounces, camera changes, actual depth
    or other phase sequences need a different, explicitly reviewed contract.
    """
    _require(isinstance(phase_contract, dict) and set(phase_contract) == {
        "schema", "plan_sha256", "scene", "entry_frame", "descent_frame",
        "occluded_frame", "entry_box", "occlusion_box", "occluder_id",
        "upward_tolerance_px",
    } and phase_contract["schema"] == PHASE_SCHEMA, "invalid phase contract")
    _require(_digest(phase_digest) and _json_sha256(phase_contract) == phase_digest,
             "phase contract digest mismatch")
    _require(isinstance(plan, dict) and _digest(phase_contract["plan_sha256"])
             and _json_sha256(plan) == phase_contract["plan_sha256"],
             "phase requires exact paired plan")
    _require(_integer(scene, 1, 3) and type(phase_contract["scene"]) is int
             and phase_contract["scene"] == scene, "phase scene mismatch")
    _require(_integer(frame_count, 4, 1440), "invalid phase frame count")
    entry, descent, hidden = (phase_contract[k] for k in
                              ("entry_frame", "descent_frame", "occluded_frame"))
    _require(all(type(f) is int for f in (entry, descent, hidden))
             and 0 < entry < descent < hidden < frame_count,
             "invalid phase order")
    edge = phase_contract["occluder_id"]
    upward_tol = phase_contract["upward_tolerance_px"]
    _require(_occluder_id(edge) and _numeric(upward_tol, 0, 5),
             "invalid occluder or projected upward tolerance")
    _require(isinstance(rows, list) and 0 < len(rows) <= frame_count,
             "invalid phased sample count")

    # Strip only the two optional phase labels; rely on v1 for evidence
    # binding, bounds, ordering, count, focus, trajectory and anchor checks.
    legacy_rows = []
    for row in rows:
        _require(isinstance(row, dict) and set(row) == {
            "frame", "count", "center", "focus", "visibility", "occluder_id"
        }, "invalid phased observation fields")
        visibility, occluder = row["visibility"], row["occluder_id"]
        _require(visibility in ("VISIBLE", "PARTIAL", "OCCLUDED", "MISSING", "UNKNOWN"),
                 "invalid visibility label")
        if visibility in ("PARTIAL", "OCCLUDED"):
            _require(_occluder_id(occluder), "missing symbolic occluder")
        else:
            _require(occluder is None, "unexpected occluder label")
        if visibility in ("VISIBLE", "PARTIAL"):
            _require(_integer(row["count"], 1, 16), "inconsistent visible count")
        elif visibility in ("OCCLUDED", "MISSING"):
            _require(type(row["count"]) is int and row["count"] == 0,
                     "inconsistent absent count")
            if visibility == "OCCLUDED":
                _require(row["focus"] == "UNKNOWN", "occluded focus cannot be observed")
        legacy_rows.append({k: row[k] for k in ("frame", "count", "center", "focus")})
    result = audit_observations(evidence_bytes, evidence_digest, frame_count,
                                frame_size, legacy_rows, evidence_kind=evidence_kind,
                                plan=plan, scene=scene, tolerance_px=tolerance_px)
    _require(result["comparison"] == "FIXED_VIEW_PLAN", "phase requires pairing")
    width, height = frame_size
    entry_box = _phase_box(phase_contract["entry_box"], width, height)
    occlusion_box = _phase_box(phase_contract["occlusion_box"], width, height)
    shot = plan["shots"][scene - 1]
    _require(shot.get("router_status") == "BLOCKED", "executable plan not permitted")
    planned = [interpolate_transform(shot["keyframes"], frame_count, f)
               for f in range(frame_count)]
    def xy(f):
        return [planned[f]["x"], planned[f]["y"]]
    _require(_in_box(xy(entry), entry_box), "planned entry misses phase box")
    _require(all(_in_box(xy(f), occlusion_box) for f in range(hidden - 1, frame_count)),
             "planned positions leave occlusion box")
    _require(all(planned[f]["y"] >= planned[f - 1]["y"] - 1e-8
                 for f in range(descent + 1, hidden + 1)),
             "planned descent reverses upward")

    by_frame = {r["frame"]: r for r in rows}
    before, boundary = by_frame.get(hidden - 1), by_frame.get(hidden)
    # Zero count alone is not proof of occlusion. The witness must be
    # adjacent, explicitly labeled, localized and associated with this edge.
    witnessed = bool(before and boundary
                     and before["visibility"] == "PARTIAL" and before["count"] == 1
                     and before["occluder_id"] == edge
                     and _in_box(before["center"], occlusion_box)
                     and boundary["visibility"] == "OCCLUDED" and boundary["count"] == 0
                     and boundary["occluder_id"] == edge)
    explained, failures, unknown = set(), list(result["failures"]), list(result["unknown"])
    if not witnessed:
        unknown.append(dict(frame=hidden, reason="OCCLUSION_TRANSITION_UNVERIFIED"))
    deepest = None
    max_reversal = 0.0
    for row in rows:
        f, count, center, visibility, occluder = (row[k] for k in
            ("frame", "count", "center", "visibility", "occluder_id"))
        def fail(reason):
            failures.append(dict(frame=f, reason=reason))
        if visibility == "UNKNOWN":
            unknown.append(dict(frame=f, reason="VISIBILITY"))
        if visibility in ("PARTIAL", "OCCLUDED") and occluder != edge:
            fail("OCCLUDER_MISMATCH")
        if f < entry and visibility == "PARTIAL":
            fail("PREMATURE_PARTIAL_OCCLUSION")
        if f < hidden and visibility == "OCCLUDED":
            fail("PREMATURE_FULL_OCCLUSION")
        if f == entry and center is not None and not _in_box(center, entry_box):
            fail("OBSERVED_ENTRY_MISSED")
        if visibility == "PARTIAL" and center is not None and not _in_box(center, occlusion_box):
            fail("PARTIAL_OUTSIDE_OCCLUSION_BOX")
        if f >= hidden:
            if count is not None and count > 0:
                fail("VISIBLE_AFTER_DECLARED_OCCLUSION")
            if witnessed and count == 0 and visibility == "OCCLUDED" and occluder == edge:
                explained.add(f)
        elif descent <= f and count == 1 and center is not None and visibility in ("VISIBLE", "PARTIAL"):
            y = center[1]
            deepest = y if deepest is None else max(deepest, y)
            reversal = deepest - y
            max_reversal = max(max_reversal, reversal)
            if reversal > upward_tol:
                fail("OBSERVED_DESCENT_REVERSAL")

    # Reclassify only v1 missing-object and unavailable subject-focus labels
    # at explicitly witnessed, expected hidden frames. All other v1
    # blockers remain. A missing witness never produces an exemption.
    failures = [r for r in failures if not
                (r["frame"] in explained and r["reason"] == "MISSING_OBJECT")]
    unknown = [r for r in unknown if not
               (r["frame"] in explained and r["reason"] == "FOCUS")]
    status = ("BLOCKED" if failures else "INSUFFICIENT_EVIDENCE"
              if unknown or len(rows) != frame_count else "OBSERVED_CONSTRAINTS_CLEAR")
    return dict(result, schema=PHASE_AUDIT_SCHEMA, status=status,
                legacy_status=result["status"], legacy_missing_samples=result["missing_samples"],
                legacy_annotations_sha256=result["annotations_sha256"],
                annotations_sha256=_json_sha256(rows),
                phase_sha256=phase_digest, paired_plan_sha256=phase_contract["plan_sha256"],
                phase_boundaries=dict(entry=entry, descent=descent,
                                      occluded=hidden, terminal=frame_count - 1),
                occlusion_transition="OBSERVED_DECLARATION" if witnessed else "UNVERIFIED",
                expected_occlusion_samples=len(explained),
                missing_samples=result["missing_samples"] - len(explained),
                max_observed_upward_reversal_px=round(max_reversal, 6),
                failures=failures, unknown=unknown,
                physical_interaction="NOT_ASSESSED", ground_contact="NOT_ASSESSED",
                automatic_occlusion_detection=False)
