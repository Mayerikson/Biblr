"""M4-05 fixed-view rolling previs and numerical contact counterexamples.

Extends the existing cinematic plan, not the renderer. Assumes a projected
circular or elliptical prop, a calibrated smooth height profile and one supported pass to a
terminal contact box. No force/fluid model, real pixel measurement, fall,
asset loading, provider or production authorization is implemented here.
"""
from __future__ import annotations

from bisect import bisect_right
from hashlib import sha256
import json
from math import atan2, cos, degrees, hypot, isfinite, pi, radians, sin, sqrt

from labs.mvp4.cinematic_control import (
    MAX_ROTATION_STEP, MAX_STEP_PX, plan_cinematic_controls,
)
from vbp.character_motion import interpolate_transform

SCHEMA = "m4-05-ground-contact-v1"
W, H = 1280, 720  # coordinate system of the existing fixed-view proof
CONTACT_TOL_PX = 0.75  # numerical fixture tolerances, not artistic criteria
TOTAL_SLIP_TOL_PX = 1.0
MAX_SLOPE = 0.5


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _number(value, lo, hi):
    return type(value) in (int, float) and isfinite(value) and lo <= value <= hi


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def _wrap(angle):
    # Existing sprite transform takes bounded angles. Do not interpolate
    # wrapped angles across frames: consume these dense poses directly.
    return (angle + 180.0) % 360.0 - 180.0


class _Surface:
    """C1 shape-preserving Hermite ground profile; screen Y increases downward."""

    def __init__(self, points):
        _require(isinstance(points, list) and 2 <= len(points) <= 32,
                 "bounded surface profile required")
        _require(all(isinstance(p, list) and len(p) == 2
                     and _number(p[0], 0, W) and _number(p[1], 0, H)
                     for p in points), "invalid surface coordinates")
        self.x, self.y = zip(*points)
        _require(all(b - a >= 4 for a, b in zip(self.x, self.x[1:])),
                 "surface x must increase by at least four pixels")
        secants = [(self.y[i+1]-self.y[i])/(self.x[i+1]-self.x[i])
                   for i in range(len(self.x)-1)]
        _require(all(abs(s) <= MAX_SLOPE for s in secants), "surface slope too steep")
        # Zero at extrema, harmonic mean otherwise: avoid overshooting nodes.
        self.m = [secants[0]] + [2*a*b/(a+b) if a*b > 0 else 0.0
                                for a, b in zip(secants, secants[1:])] + [secants[-1]]

    def at(self, x):
        _require(self.x[0] <= x <= self.x[-1], "surface coverage missing")
        i = min(len(self.x)-2, bisect_right(self.x, x)-1)
        width = self.x[i+1]-self.x[i]
        t = (x-self.x[i])/width
        y0, y1, m0, m1 = self.y[i], self.y[i+1], self.m[i], self.m[i+1]
        # Evaluate value and derivatives of the same curve.
        a = 2*y0-2*y1+width*(m0+m1)
        b = -3*y0+3*y1-width*(2*m0+m1)
        c = width*m0
        y = ((a*t+b)*t+c)*t+y0
        slope = ((3*a*t+2*b)*t+c)/width
        curvature = ((6*a*t+2*b)/(width*width))/(1+slope*slope)**1.5
        return y, slope, curvature

    def support(self, x, radius):
        y, slope, curvature = self.at(x)
        _require(abs(slope) <= MAX_SLOPE and abs(radius*curvature) <= 0.5,
                 "surface curvature or tangent unsafe for circular support")
        normalizer = hypot(1, slope)
        nx, ny = slope/normalizer, -1/normalizer
        cx, cy = x + radius*nx, y + radius*ny
        _require(radius <= cx <= W-radius and radius <= cy <= H-radius,
                 "supported prop exceeds fixed frame")
        _require(self.x[0] <= cx-radius and cx+radius <= self.x[-1],
                 "surface coverage missing under whole projected prop")
        # Sample the whole lower arc, not just its tangent point. This rejects
        # disk/ground penetration in sampled geometry; not an analytic collision engine.
        count = int(2*radius)+1
        penetration = 0.0
        for step in range(count+1):
            px = cx-radius+2*radius*step/count
            bottom = cy+sqrt(max(0.0, radius*radius-(px-cx)**2))
            py, _, _ = self.at(px)
            penetration = max(penetration, bottom-py)
        _require(penetration <= CONTACT_TOL_PX,
                 "projected disk penetrates sampled surface")
        return (cx, cy), (x, y), (nx, ny), penetration


    def ellipse_support(self, x, axes, beta, angle):
        """Contact point on an oriented ellipse and sampled boundary clearance."""
        a, b = axes
        y, slope, curvature = self.at(x)
        _require(abs(slope) <= MAX_SLOPE and abs(a*curvature) <= 0.5,
                 "surface curvature or tangent unsafe for elliptical support")
        n = hypot(1, slope)
        nx, ny = slope/n, -1/n
        theta = -radians(angle)  # PIL convention to screen orientation
        ct, st = cos(theta), sin(theta)
        qx, qy = a*cos(beta), b*sin(beta)
        cx, cy = x-(qx*ct-qy*st), y-(qx*st+qy*ct)
        # The actual outline must stay within the declared surface and frame.
        ex, ey = hypot(a*ct,b*st), hypot(a*st,b*ct)
        _require(ex <= cx <= W-ex and ey <= cy <= H-ey,
                 "supported prop exceeds fixed frame")
        _require(self.x[0] <= cx-ex and cx+ex <= self.x[-1],
                 "surface coverage missing under whole projected prop")
        penetration = 0.0
        for i in range(180):
            t = 2*pi*i/180
            u,v = a*cos(t), b*sin(t)
            bx,by = cx+u*ct-v*st, cy+u*st+v*ct
            py,_,_ = self.at(bx)
            penetration=max(penetration,by-py)
        _require(penetration <= CONTACT_TOL_PX,
                 "projected ellipse penetrates sampled surface")
        return (cx,cy),(x,y),(nx,ny),penetration


def _ellipse_arc(a, b, start, end):
    """Signed, composite Simpson arc length along the local ellipse outline."""
    panels = max(12, 2*int(abs(end-start)*16+1))
    h = (end-start)/panels
    def speed(t): return hypot(a*sin(t), b*cos(t))
    return h/3*(speed(start)+speed(end)+sum((4 if i%2 else 2)*speed(start+i*h)
                                            for i in range(1,panels)))


def _advance_beta(axes, start, signed_arc):
    if signed_arc == 0:
        return start
    a,b = axes
    direction = 1 if signed_arc > 0 else -1
    lo,hi = 0.0,abs(signed_arc)/b
    for _ in range(36):
        delta=(lo+hi)/2
        trial=abs(_ellipse_arc(a,b,start,start+direction*delta))
        if trial < abs(signed_arc): lo=delta
        else: hi=delta
    return start+direction*(lo+hi)/2


def _body_parameter(axes, normal, angle):
    # Downward outward normal transformed into the local body frame.
    a,b = axes
    nx,ny = -normal[0],-normal[1]
    theta=-radians(angle)
    return atan2(b*(-nx*sin(theta)+ny*cos(theta)),a*(nx*cos(theta)+ny*sin(theta)))


def _inside(point, box):
    return box[0] <= point[0] <= box[2] and box[1] <= point[1] <= box[3]


def plan_grounded_roll(brief, controls, scene, ground):
    """Derive dense roll poses from an authorized *fixture* cinematic plan.

    The authored x key is the surface-progress parameter; the calibrated
    profile supplies y and the support normal. Require derived centers to
    satisfy the existing anchors and cut endpoints. Rotation uses *center arc
    length / projected radius for a circle, and matched boundary/surface arc for an ellipse*, with negative angles for rightward travel in
    the existing PIL convention. Fixed scale; no perspective or gap crossing.
    """
    _require(type(scene) is int and 1 <= scene <= 3, "invalid scene")
    _require(isinstance(ground, dict) and set(ground) in (
        {"profile", "radius_px", "terminal_box"}, {"profile", "semi_axes_px", "terminal_box"}),
        "invalid ground declaration")
    elliptical = "semi_axes_px" in ground
    if elliptical:
        axes = ground["semi_axes_px"]
        _require(isinstance(axes,list) and len(axes)==2 and all(_number(v,2,80) for v in axes)
                 and axes[1] < axes[0] <= 3*axes[1], "invalid projected ellipse axes")
        radius = axes[1]
    else:
        radius = ground["radius_px"]
        _require(_number(radius, 2, 80), "projected radius outside proof bounds")
        axes = [radius,radius]
    box = ground["terminal_box"]
    _require(isinstance(box, list) and len(box) == 4
             and all(_number(v, 0, m) for v, m in zip(box, (W,H,W,H)))
             and box[0] < box[2] and box[1] < box[3], "invalid terminal contact box")
    surface = _Surface(ground["profile"])
    plan = plan_cinematic_controls(brief, controls)
    shot = plan["shots"][scene-1]
    _require(plan["execution_eligible"] is False and shot["router_status"] == "BLOCKED",
             "unexpected executable route")
    count = shot["frames_checked"]
    keys = shot["keyframes"]
    _require(all(k["scale"] == 1 for k in keys), "rolling requires fixed projected radius")
    direction = 1 if keys[-1]["x"] > keys[0]["x"] else -1
    _require((keys[-1]["x"]-keys[0]["x"])*direction > 0, "rolling progression required")
    _require(all((b["x"]-a["x"])*direction >= 0 for a,b in zip(keys, keys[1:])),
             "rolling progression reverses before terminal contact")
    pose_frames, contacts = [], []
    max_penetration = arc = max_step = max_spin = surface_arc = 0.0
    initial_angle = keys[0]["rotation"]
    previous = previous_contact = beta = None
    angle = initial_angle
    anchors = {r["frame"]: r["box"] for r in shot["reference_frames"]}
    for frame in range(count):
        authored = interpolate_transform(keys, count, frame)
        previous_angle = angle
        if elliptical:
            x = authored["x"]
            y,slope,_ = surface.at(x)
            normal=(slope/hypot(1,slope),-1/hypot(1,slope))
            if previous_contact is None:
                beta=_body_parameter(axes,normal,angle)
            else:
                ds=hypot(x-previous_contact[0],y-previous_contact[1])
                surface_arc+=ds
                beta=_advance_beta(axes,beta,-direction*ds)
                outward_angle=atan2(-normal[1],-normal[0])
                beta_normal=atan2(sin(beta)/axes[1],cos(beta)/axes[0])
                angle=previous_angle+_wrap(-degrees(outward_angle-beta_normal)-previous_angle)
            center,contact,normal,penetration=surface.ellipse_support(x,axes,beta,angle)
        else:
            center, contact, normal, penetration = surface.support(authored["x"], radius)
        max_penetration = max(max_penetration, penetration)
        if frame in anchors:
            _require(_inside(center, anchors[frame]), "derived center misses existing anchor")
        if frame in (0, count-1):
            _require(hypot(center[0]-authored["x"], center[1]-authored["y"]) <= CONTACT_TOL_PX,
                     "derived center would break existing cut endpoint")
        if previous is not None:
            step = hypot(center[0]-previous[0], center[1]-previous[1])
            _require((center[0]-previous[0])*direction >= -1e-8,
                     "supported center reverses on surface")
            spin = abs(angle-previous_angle) if elliptical else degrees(step/radius)
            _require(step <= MAX_STEP_PX and spin <= MAX_ROTATION_STEP,
                     "derived rolling step exceeds cinematic limits")
            arc += step
            max_step, max_spin = max(max_step, step), max(max_spin, spin)
        if not elliptical:
            angle = initial_angle - direction*degrees(arc/radius)
        pose_frames.append(dict(frame=frame, x=center[0], y=center[1], scale=1,
                                rotation=_wrap(angle)))
        contacts.append(dict(frame=frame, point=list(contact), normal=list(normal),
                             phase_deg=angle))
        previous,previous_contact = center,contact
    _require(_inside(contacts[-1]["point"], box), "terminal surface contact missed")
    # The derived exit orientation must be carried into any subsequent shot.
    # The old center anchor can be satisfied even when its authored angle is not.
    exit_delta=abs(_wrap(pose_frames[-1]["rotation"]-keys[-1]["rotation"]))
    result = dict(schema=SCHEMA, status="FIXTURE_PASS", controls_sha256=plan["controls_sha256"],
                  briefing_sha256=plan["briefing_sha256"], ground_sha256=_digest(ground),
                  scene=scene, prop=shot["prop"], frames_checked=count, frame_size=[W,H],
                  radius_px=radius, semi_axes_px=list(axes), poses=pose_frames, contacts=contacts,
                  center_arc_px=arc, rotation_travel_deg=sum(abs(b["phase_deg"]-a["phase_deg"])
                                                               for a,b in zip(contacts,contacts[1:])),
                  surface_arc_px=surface_arc if elliptical else None,
                  max_center_step_px=max_step, max_rotation_step_deg=max_spin,
                  max_sampled_penetration_px=max_penetration,
                  terminal_contact="REACHED", fissure_entry="NOT_SIMULATED",
                  exit_rotation_delta_deg=exit_delta,
                  cut_orientation_status="ALIGNED" if exit_delta <= .5 else "REPLAN_REQUIRED",
                  physical_scope="ELLIPTICAL_2D_NUMERICAL_APPROXIMATION" if elliptical else "CIRCULAR_2D_NUMERICAL_APPROXIMATION",
                  media="NOT_RUN", observed_visual_quality="NOT_RUN", artistic_acceptance="PENDING",
                  execution_eligible=False, incremental_cash_brl=0)
    result["plan_sha256"] = _digest(result)
    return result


def audit_grounded_roll(plan, candidate_poses):
    """Compare a complete numerical pose sequence; never infer contact from pixels.

    Check support normal gap/sink, alignment to the planned center, and
    cumulative rolling residual (including many small slips). The plan's
    digest binds the data, not authority or calibration. Candidate angles must
    be per-frame wrapped poses, not independently interpolated across a wrap.
    """
    _require(isinstance(plan, dict) and plan.get("schema") == SCHEMA
             and plan.get("status") == "FIXTURE_PASS" and plan.get("execution_eligible") is False,
             "expected non-executable contact plan")
    _require(plan.get("plan_sha256") == _digest({k:v for k,v in plan.items() if k != "plan_sha256"}),
             "contact plan digest mismatch")
    n, radius = plan["frames_checked"], plan["radius_px"]
    _require(type(n) is int and 2 <= n <= 1440 and _number(radius, 2, 80)
             and isinstance(candidate_poses, list) and len(candidate_poses) == n,
             "complete bounded pose sequence required")
    _require(isinstance(plan.get("poses"),list) and len(plan["poses"])==n
             and isinstance(plan.get("contacts"),list) and len(plan["contacts"])==n,
             "contact plan incomplete")
    axes=plan.get("semi_axes_px")
    _require(isinstance(axes,list) and len(axes)==2 and all(_number(v,2,80) for v in axes)
             and axes[1]==radius and axes[1]<=axes[0]<=3*axes[1], "invalid plan axes")
    elliptical=axes[0]>axes[1]
    fields = {"frame", "x", "y", "scale", "rotation"}
    failures = []
    max_gap = max_sink = max_center_error = max_slip = cumulative_slip = 0.0
    previous = previous_support = previous_beta = None
    for i,(actual, expected, support) in enumerate(zip(candidate_poses,plan["poses"],plan["contacts"])):
        _require(isinstance(actual, dict) and set(actual) == fields and type(actual["frame"]) is int
                 and actual["frame"] == i and _number(actual["x"], 0, W)
                 and _number(actual["y"], 0, H) and _number(actual["scale"], .1, 4)
                 and _number(actual["rotation"], -180, 180), "invalid candidate pose")
        dx, dy = actual["x"]-expected["x"], actual["y"]-expected["y"]
        error = hypot(dx,dy)
        nx,ny = support["normal"]
        if elliptical:
            # The supporting height varies with the actual orientation, even
            # when the center follows the expected path exactly.
            theta=-radians(actual["rotation"])
            local_nx=nx*cos(theta)+ny*sin(theta)
            local_ny=-nx*sin(theta)+ny*cos(theta)
            support_height=hypot(axes[0]*local_nx,axes[1]*local_ny)*actual["scale"]
            gx,gy=support["point"]
            gap=(actual["x"]-gx)*nx+(actual["y"]-gy)*ny-support_height
        else:
            gap = dx*nx+dy*ny + radius*(1-actual["scale"])
        max_gap, max_sink = max(max_gap,gap), max(max_sink,-gap)
        max_center_error = max(max_center_error,error)
        if gap > CONTACT_TOL_PX: failures.append(dict(frame=i, reason="FLOATING"))
        if gap < -CONTACT_TOL_PX: failures.append(dict(frame=i, reason="PENETRATION"))
        if error > CONTACT_TOL_PX: failures.append(dict(frame=i, reason="SUPPORT_OFF_TRACK"))
        if actual["scale"] != 1: failures.append(dict(frame=i, reason="RADIUS_CHANGED"))
        body_beta=_body_parameter(axes,support["normal"],actual["rotation"]) if elliptical else None
        if previous is not None:
            dx, dy = actual["x"]-previous["x"], actual["y"]-previous["y"]
            travel = hypot(dx,dy)
            signed_travel = travel if dx >= 0 else -travel
            rotation = _wrap(actual["rotation"]-previous["rotation"])
            if elliptical:
                gx,gy=support["point"]; px,py=previous_support["point"]
                ground_travel=hypot(gx-px,gy-py)*(1 if gx>=px else -1)
                beta_delta=radians(_wrap(degrees(body_beta-previous_beta)))
                material_travel=_ellipse_arc(*axes,previous_beta,previous_beta+beta_delta)
                slip=abs(ground_travel+material_travel)
            else:
                slip = abs(signed_travel+radius*radians(rotation))
            cumulative_slip += slip
            max_slip = max(max_slip,slip)
            if travel > MAX_STEP_PX or abs(rotation) > MAX_ROTATION_STEP:
                failures.append(dict(frame=i, reason="ABRUPT_MOTION"))
            if slip > CONTACT_TOL_PX:
                failures.append(dict(frame=i, reason="SLIP"))
        previous,previous_support,previous_beta = actual,support,body_beta
    if cumulative_slip > TOTAL_SLIP_TOL_PX:
        failures.append(dict(frame=n-1, reason="CUMULATIVE_SLIP"))
    return dict(schema="m4-05-ground-contact-audit-v1",
                status="BLOCKED" if failures else "NUMERICAL_CONSTRAINTS_CLEAR",
                plan_sha256=plan["plan_sha256"], poses_sha256=_digest(candidate_poses),
                frames_checked=n, max_float_gap_px=max_gap, max_penetration_px=max_sink,
                max_center_error_px=max_center_error, max_step_slip_px=max_slip,
                cumulative_slip_px=cumulative_slip, failures=failures,
                evidence_scope="NUMERICAL_POSES_ONLY", automatic_pixel_detection=False,
                artistic_acceptance="PENDING", execution_eligible=False)
