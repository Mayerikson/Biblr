"""Numerical rolling/contact proof, including the H5-like sliding failure."""
from contextlib import ExitStack
from copy import deepcopy
from math import degrees, pi, sqrt
import unittest
from unittest.mock import patch

from labs.mvp4.ground_contact import audit_grounded_roll, plan_grounded_roll
from test_mvp4_cinematic_control import fixture


def rolling_fixture(reverse=False, radius=16):
    brief, controls = fixture("seed")
    # Original synthetic adaptation of the existing planning fixture, not R5
    # or a new generated script. Only scene 2 has supported horizontal travel.
    brief["id"] = "seed-support-fixture"
    brief["script"]["secoes"][0]["texto"] = "Íris observa a semente luminosa rolar pelo piso até a marca."
    brief["script"]["conclusao"] = "Íris e Nilo observam a semente parada junto à marca do jardim."
    brief["beats"][1].update(action="Íris observa uma semente rolar no piso.",
                             after={"seed": "at_mark"})
    brief["beats"][2].update(action="Íris e Nilo observam a semente parada.",
                             before={"seed": "at_mark"}, after={"seed": "at_mark"})
    start,end = (235,100) if reverse else (100,235)
    for i,c in enumerate(controls):
        lo,hi = (start,start) if i == 0 else (start,end) if i == 1 else (end,end)
        beat=brief["beats"][i]
        for j,(key,anchor,x) in enumerate(zip(c["keyframes"],c["anchors"],(lo,(lo+hi)/2,hi))):
            key.update(x=x,y=400,rotation=0,scale=1)
            anchor["box"]=[x-5,395,x+5,405]
            anchor["state"]=(beat["after"] if j == 2 else beat["before"])["seed"]
    g = {"profile": [[20,400+radius],[380,400+radius]],"radius_px":radius,
         "terminal_box":[end-2,398+radius,end+2,402+radius]}
    return brief,controls,g


def ellipse_fixture(reverse=False):
    # Independent Ramanujan circumference approximation, adequate for the
    # existing subpixel cut tolerance. One full turn finishes at the same pose.
    a,b=22,12
    circumference=pi*(3*(a+b)-sqrt((3*a+b)*(a+3*b)))
    brief,controls,g=rolling_fixture(reverse=reverse,radius=b)
    start,end=(100+circumference,100) if reverse else (100,100+circumference)
    for i,c in enumerate(controls):
        lo,hi=(start,start) if i==0 else (start,end) if i==1 else (end,end)
        for key,anchor,x in zip(c["keyframes"],c["anchors"],(lo,(lo+hi)/2,hi)):
            key["x"]=x;anchor["box"]=[x-5,395,x+5,405]
    del g["radius_px"]
    g["semi_axes_px"]=[a,b]
    g["terminal_box"]=[end-2,410,end+2,414]
    return brief,controls,g


class GroundContactTests(unittest.TestCase):
    def setUp(self):
        self.brief,self.controls,self.g = rolling_fixture()

    def plan(self):
        return plan_grounded_roll(self.brief,self.controls,2,self.g)

    def test_flat_rolling_rotates_proportionally_and_wraps(self):
        source=deepcopy((self.brief,self.controls,self.g))
        p=self.plan()
        self.assertEqual(p,self.plan())
        self.assertEqual((self.brief,self.controls,self.g),source)
        self.assertEqual(p["frames_checked"],240)
        self.assertAlmostEqual(p["center_arc_px"],135)
        self.assertAlmostEqual(p["rotation_travel_deg"],degrees(135/16))
        self.assertTrue(any(a["rotation"]<0<b["rotation"] for a,b in zip(p["poses"],p["poses"][1:])))
        self.assertTrue(all(abs(q["y"]-400)<1e-9 for q in p["poses"]))
        self.assertEqual(p["terminal_contact"],"REACHED")
        self.assertEqual(p["fissure_entry"],"NOT_SIMULATED")
        self.assertEqual(p["cut_orientation_status"],"REPLAN_REQUIRED")
        self.assertEqual(p["observed_visual_quality"],"NOT_RUN")
        self.assertFalse(p["execution_eligible"])
        result=audit_grounded_roll(p,p["poses"])
        self.assertEqual(result["status"],"NUMERICAL_CONSTRAINTS_CLEAR")
        self.assertLess(result["cumulative_slip_px"],1e-8)
        self.assertFalse(result["automatic_pixel_detection"])

    def test_oval_shape_support_rises_and_falls_with_angle(self):
        b,c,g=ellipse_fixture()
        p=plan_grounded_roll(b,c,2,g)
        self.assertEqual(p["physical_scope"],"ELLIPTICAL_2D_NUMERICAL_APPROXIMATION")
        self.assertAlmostEqual(p["rotation_travel_deg"],360,places=1)
        self.assertEqual(p["cut_orientation_status"],"ALIGNED")
        self.assertGreater(max(q["y"] for q in p["poses"])-min(q["y"] for q in p["poses"]),9)
        self.assertLess(p["max_sampled_penetration_px"],1e-7)
        self.assertEqual(audit_grounded_roll(p,p["poses"])["status"],"NUMERICAL_CONSTRAINTS_CLEAR")

    def test_oval_gently_uneven_ground(self):
        b,c,g=ellipse_fixture()
        g["profile"]=[[20,412],[100,412],[130,413],[160,411],[190,412],[205,412],[380,412]]
        p=plan_grounded_roll(b,c,2,g)
        self.assertLess(p["max_sampled_penetration_px"],.75)
        self.assertLess(audit_grounded_roll(p,p["poses"])["cumulative_slip_px"],1e-6)

    def test_oval_reverse_rotation_and_wrapped_poses(self):
        b,c,g=ellipse_fixture(reverse=True)
        p=plan_grounded_roll(b,c,2,g)
        self.assertAlmostEqual(p["contacts"][-1]["phase_deg"],360,places=1)
        self.assertLess(audit_grounded_roll(p,p["poses"])["cumulative_slip_px"],1e-6)

    def test_oval_incorrect_spin_causes_contact_and_slip_failure(self):
        b,c,g=ellipse_fixture()
        p=plan_grounded_roll(b,c,2,g);q=deepcopy(p["poses"])
        for pose in q:pose["rotation"]=0
        r=audit_grounded_roll(p,q)
        reasons=self.reasons(r)
        self.assertIn("FLOATING",reasons)
        self.assertIn("CUMULATIVE_SLIP",reasons)
        self.assertGreater(r["max_float_gap_px"],9)
        for pose in q:pose["rotation"]=90
        self.assertIn("PENETRATION",self.reasons(audit_grounded_roll(p,q)))

    def test_oval_invalid_axes_rejected(self):
        b,c,g=ellipse_fixture();g["semi_axes_px"]=[60,5]
        with self.assertRaisesRegex(ValueError,"ellipse axes"):plan_grounded_roll(b,c,2,g)

    def test_reverse_roll_has_opposite_angle(self):
        b,c,g=rolling_fixture(reverse=True)
        p=plan_grounded_roll(b,c,2,g)
        self.assertGreater(p["contacts"][-1]["phase_deg"],0)
        self.assertEqual(audit_grounded_roll(p,p["poses"])["status"],"NUMERICAL_CONSTRAINTS_CLEAR")

    def test_gently_uneven_surface_preserves_support_and_anchor(self):
        self.g["profile"]=[[20,416],[105,416],[135,418],[170,414],[210,416],[225,416],[380,416]]
        p=self.plan()
        self.assertGreater(p["center_arc_px"],135)
        self.assertLess(p["max_sampled_penetration_px"],.75)
        self.assertGreater(max(x["y"] for x in p["poses"])-min(x["y"] for x in p["poses"]),3)
        self.assertEqual(audit_grounded_roll(p,p["poses"])["status"],"NUMERICAL_CONSTRAINTS_CLEAR")

    def test_dwell_does_not_spin(self):
        self.controls[1]["keyframes"][1]["x"]=100
        self.controls[1]["anchors"][1]["box"]=[95,395,105,405]
        p=self.plan()
        self.assertTrue(all(q["rotation"]==0 for q in p["poses"][:121]))
        self.assertEqual(audit_grounded_roll(p,p["poses"])["status"],"NUMERICAL_CONSTRAINTS_CLEAR")

    def reasons(self, result):
        self.assertEqual(result["status"],"BLOCKED")
        return {x["reason"] for x in result["failures"]}

    def test_h5_like_slide_rejected_even_with_correct_positions(self):
        # Analogue of H5's ~135px / 15-degree rotation, not its decoded pixels.
        p=self.plan()
        poses=deepcopy(p["poses"])
        for q in poses: q["rotation"]=-15*(q["x"]-100)/135
        r=audit_grounded_roll(p,poses)
        self.assertIn("CUMULATIVE_SLIP",self.reasons(r))
        self.assertGreater(r["cumulative_slip_px"],130)
        self.assertAlmostEqual(r["max_center_error_px"],0)

    def test_floating_with_correct_roll_rejected(self):
        p=self.plan(); poses=deepcopy(p["poses"])
        for q in poses:q["y"]-=8
        r=audit_grounded_roll(p,poses)
        self.assertIn("FLOATING",self.reasons(r));self.assertEqual(r["max_float_gap_px"],8)

    def test_sinking_rejected(self):
        p=self.plan();poses=deepcopy(p["poses"]);poses[80]["y"]+=3
        self.assertIn("PENETRATION",self.reasons(audit_grounded_roll(p,poses)))

    def test_in_place_spin_rejected(self):
        p=self.plan();poses=deepcopy(p["poses"])
        poses[1]["rotation"]=-10
        self.assertIn("SLIP",self.reasons(audit_grounded_roll(p,poses)))

    def test_scale_change_rejected(self):
        p=self.plan();poses=deepcopy(p["poses"]);poses[80]["scale"]=.9
        self.assertIn("RADIUS_CHANGED",self.reasons(audit_grounded_roll(p,poses)))

    def test_wrong_terminal_contact_rejected(self):
        self.g["terminal_box"]=[100,412,104,420]
        with self.assertRaisesRegex(ValueError,"terminal surface contact missed"):self.plan()

    def test_surface_coverage_checks_whole_disk(self):
        self.g["profile"]=[[95,416],[380,416]]
        with self.assertRaisesRegex(ValueError,"coverage missing"):self.plan()

    def test_surface_discontinuity_rejected(self):
        self.g["profile"]=[[20,416],[170,416],[170,430],[380,430]]
        with self.assertRaisesRegex(ValueError,"surface x"):self.plan()

    def test_sharp_surface_rejected(self):
        self.g["profile"]=[[20,416],[160,416],[164,418],[168,416],[380,416]]
        with self.assertRaisesRegex(ValueError,"curvature|penetrates|tangent"):self.plan()

    def test_derived_center_must_keep_existing_cut(self):
        self.g["profile"]=[[20,419],[380,419]]
        with self.assertRaisesRegex(ValueError,"cut endpoint"):self.plan()

    def test_radius_and_provider_injection_rejected(self):
        self.g["radius_px"]=True
        with self.assertRaisesRegex(ValueError,"radius"):self.plan()
        self.g["radius_px"]=16;self.g["provider"]="network"
        with self.assertRaisesRegex(ValueError,"ground declaration"):self.plan()

    def test_partial_or_tampered_plan_cannot_clear(self):
        p=self.plan()
        with self.assertRaisesRegex(ValueError,"complete bounded"):audit_grounded_roll(p,p["poses"][:-1])
        q=deepcopy(p);q["poses"][1]["y"]+=1
        with self.assertRaisesRegex(ValueError,"digest mismatch"):audit_grounded_roll(q,p["poses"])

    def test_nonfinite_and_unordered_candidate_rejected(self):
        p=self.plan();q=deepcopy(p["poses"]);q[1]["rotation"]=float("nan")
        with self.assertRaisesRegex(ValueError,"invalid candidate"):audit_grounded_roll(p,q)
        q=deepcopy(p["poses"]);q[1]["frame"]=2
        with self.assertRaisesRegex(ValueError,"invalid candidate"):audit_grounded_roll(p,q)

    def test_no_file_network_render_or_dispatch(self):
        with ExitStack() as stack:
            for name in ("builtins.open","pathlib.Path.open","socket.socket.connect",
                         "urllib.request.urlopen","subprocess.Popen","sqlite3.connect",
                         "vbp.multimodal.dispatcher.dispatch_authorized",
                         "vbp.renderers.ffmpeg.FFmpegRenderer.render"):
                stack.enter_context(patch(name,side_effect=AssertionError(name)))
            p=self.plan()
            self.assertEqual(audit_grounded_roll(p,p["poses"])["status"],"NUMERICAL_CONSTRAINTS_CLEAR")


if __name__ == "__main__": unittest.main()
