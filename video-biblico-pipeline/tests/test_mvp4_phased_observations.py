"""Opt-in phased QA: original symbolic fixture, no media or physical simulation."""
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import unittest
from unittest.mock import patch

from labs.mvp4.cinematic_control import plan_cinematic_controls
from labs.mvp4.quality_observations import (
    PHASE_SCHEMA, PHASE_AUDIT_SCHEMA, audit_observations, audit_phased_observations,
)
from vbp.character_motion import interpolate_transform
from test_mvp4_cinematic_control import fixture


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


class PhasedObservationTests(unittest.TestCase):
    def setUp(self):
        self.plan = plan_cinematic_controls(*fixture("seed"))
        self.data = b"original synthetic phased observation"
        self.contract = dict(schema=PHASE_SCHEMA, plan_sha256=digest(self.plan),
                             scene=3, entry_frame=60, descent_frame=90,
                             occluded_frame=180, entry_box=[220,320,230,330],
                             occlusion_box=[260,360,305,405],
                             occluder_id="edge", upward_tolerance_px=2)
        self.rows = []
        for frame in range(240):
            p = interpolate_transform(self.plan["shots"][2]["keyframes"], 240, frame)
            row = dict(frame=frame, count=1, center=[p["x"], p["y"]], focus="PASS",
                       visibility="VISIBLE", occluder_id=None)
            if frame == 179:
                row.update(visibility="PARTIAL", occluder_id="edge")
            if frame >= 180:
                row.update(count=0, center=None, focus="UNKNOWN",
                           visibility="OCCLUDED", occluder_id="edge")
            self.rows.append(row)

    def audit(self, rows=None, **kwargs):
        options = dict(evidence_kind="SYNTHETIC_FIXTURE", plan=self.plan, scene=3,
                       tolerance_px=5, phase_contract=self.contract,
                       phase_digest=digest(self.contract))
        options.update(kwargs)
        return audit_phased_observations(self.data, sha256(self.data).hexdigest(),
                                         240, (1280,720),
                                         self.rows if rows is None else rows, **options)

    def reason(self, frame, reason, **kwargs):
        result = self.audit(**kwargs)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn(dict(frame=frame, reason=reason), result["failures"])
        return result

    def test_positive_requires_witness_and_stays_nonexecuting(self):
        before = deepcopy((self.rows,self.plan,self.contract))
        r = self.audit()
        self.assertEqual(r["schema"], PHASE_AUDIT_SCHEMA)
        self.assertEqual(r["status"], "OBSERVED_CONSTRAINTS_CLEAR")
        self.assertEqual(r["legacy_status"], "BLOCKED")
        self.assertEqual(r["legacy_missing_samples"], 60)
        self.assertEqual(r["missing_samples"], 0)
        self.assertEqual(r["expected_occlusion_samples"], 60)
        self.assertEqual(r["occlusion_transition"], "OBSERVED_DECLARATION")
        self.assertEqual(r["phase_boundaries"], dict(entry=60,descent=90,occluded=180,terminal=239))
        self.assertEqual(r["max_observed_upward_reversal_px"], 0)
        self.assertEqual(r["artistic_acceptance"], "PENDING")
        self.assertEqual(r["physical_interaction"], "NOT_ASSESSED")
        self.assertFalse(r["automatic_occlusion_detection"])
        self.assertFalse(r["execution_eligible"])
        self.assertFalse(r["publication_eligible"])
        self.assertEqual(r["incremental_cash_brl"], 0)
        self.assertEqual(before, (self.rows,self.plan,self.contract))
        self.assertEqual(r, self.audit())

    def test_v1_still_flags_all_missing(self):
        rows = [{k:v for k,v in r.items() if k not in ("visibility","occluder_id")}
                for r in self.rows]
        r = audit_observations(self.data,sha256(self.data).hexdigest(),240,
                               (1280,720),rows,evidence_kind="SYNTHETIC_FIXTURE",
                               plan=self.plan,scene=3,tolerance_px=5)
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(r["missing_samples"],60)

    def test_missing_before_hidden_even_with_label_is_blocked(self):
        self.rows[170].update(count=0,center=None,focus="UNKNOWN",
                              visibility="OCCLUDED",occluder_id="edge")
        self.reason(170,"PREMATURE_FULL_OCCLUSION")
        self.reason(170,"MISSING_OBJECT")

    def test_partial_before_entry_blocks(self):
        self.rows[30].update(visibility="PARTIAL",occluder_id="edge")
        self.reason(30,"PREMATURE_PARTIAL_OCCLUSION")

    def test_zero_count_without_occlusion_stays_missing(self):
        self.rows[190].update(visibility="MISSING",occluder_id=None)
        self.reason(190,"MISSING_OBJECT")

    def test_unsupported_occluder_blocks(self):
        self.rows[190]["occluder_id"] = "other_edge"
        self.reason(190,"OCCLUDER_MISMATCH")
        self.reason(190,"MISSING_OBJECT")

    def test_visible_reappearance_after_occlusion_blocks(self):
        p = interpolate_transform(self.plan["shots"][2]["keyframes"],240,190)
        self.rows[190].update(count=1,center=[p["x"],p["y"]],focus="PASS",
                              visibility="VISIBLE",occluder_id=None)
        self.reason(190,"VISIBLE_AFTER_DECLARED_OCCLUSION")

    def test_descent_reversal_inside_trajectory_tolerance(self):
        y = self.rows[140]["center"][1]
        self.rows[141]["center"][1] = y - 3
        r = self.reason(141,"OBSERVED_DESCENT_REVERSAL",tolerance_px=10)
        self.assertGreaterEqual(r["max_observed_upward_reversal_px"],3)

    def test_many_small_upward_steps_accumulate(self):
        y = self.rows[140]["center"][1]
        for f in range(141,145):
            self.rows[f]["center"][1] = y - (f-140)*0.8
        self.reason(143,"OBSERVED_DESCENT_REVERSAL",tolerance_px=10)

    def test_below_tolerance_is_not_false_reversal(self):
        self.rows[141]["center"][1] = self.rows[140]["center"][1] - 1
        self.assertEqual(self.audit()["status"],"OBSERVED_CONSTRAINTS_CLEAR")

    def test_witness_not_observed_cannot_explain_zero_count(self):
        self.rows[179].update(visibility="VISIBLE",occluder_id=None)
        r = self.audit()
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(r["expected_occlusion_samples"],0)
        self.assertIn(dict(frame=180,reason="OCCLUSION_TRANSITION_UNVERIFIED"),r["unknown"])

    def test_missing_transition_sample_cannot_explain_occlusion(self):
        r = self.audit(self.rows[:179]+self.rows[180:])
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(r["expected_occlusion_samples"],0)

    def test_partial_coverage_never_clear(self):
        r = self.audit(self.rows[1:])
        self.assertEqual(r["status"],"INSUFFICIENT_EVIDENCE")

    def test_unknown_visibility_and_unobserved_center_never_clear(self):
        self.rows[100].update(visibility="UNKNOWN",center=None)
        r = self.audit()
        self.assertEqual(r["status"],"INSUFFICIENT_EVIDENCE")
        self.assertIn(dict(frame=100,reason="VISIBILITY"),r["unknown"])

    def test_unknown_focus_on_visible_frame_never_clear(self):
        self.rows[100]["focus"] = "UNKNOWN"
        self.assertEqual(self.audit()["status"],"INSUFFICIENT_EVIDENCE")

    def test_existing_focus_and_duplicate_blockers_not_waived(self):
        self.rows[100]["focus"] = "FAIL"
        self.rows[101].update(count=2,center=None)
        self.reason(100,"OBSERVED_FOCUS_FAIL")
        self.reason(101,"DUPLICATE_OBJECT")

    def test_observed_entry_box_is_checked(self):
        self.rows[60]["center"][0] += 8
        self.reason(60,"OBSERVED_ENTRY_MISSED",tolerance_px=10)

    def test_partial_requires_localization(self):
        self.rows[170].update(visibility="PARTIAL",occluder_id="edge",
                              center=[250,350])
        self.reason(170,"PARTIAL_OUTSIDE_OCCLUSION_BOX",tolerance_px=20)

    def test_phase_digest_and_plan_digest_binding(self):
        with self.assertRaisesRegex(ValueError,"phase contract digest"):
            self.audit(phase_digest="0"*64)
        changed = deepcopy(self.plan)
        changed["briefing_id"] += "-other"
        with self.assertRaisesRegex(ValueError,"exact paired plan"):
            self.audit(plan=changed)
        with self.assertRaisesRegex(ValueError,"exact paired plan"):
            self.audit(plan=None)

    def test_declared_phase_order_and_geometry_rejected(self):
        self.contract["occluded_frame"] = 70
        with self.assertRaisesRegex(ValueError,"phase order"):
            self.audit()
        self.contract["occluded_frame"] = 180
        self.contract["entry_box"] = [10,10,20,20]
        with self.assertRaisesRegex(ValueError,"planned entry"):
            self.audit()
        self.contract["entry_box"] = [220,320,230,330]
        self.contract["occlusion_box"] = [270,370,280,380]
        with self.assertRaisesRegex(ValueError,"leave occlusion box"):
            self.audit()

    def test_planned_upward_descent_rejected(self):
        brief, controls = fixture("seed")
        # Scene 2 legitimately rises in the fixture; no descending phase may
        # be asserted by re-labeling this trajectory.
        plan = plan_cinematic_controls(brief,controls)
        self.contract.update(scene=2,plan_sha256=digest(plan),entry_box=[120,370,130,380],
                             occlusion_box=[170,295,205,330])
        with self.assertRaisesRegex(ValueError,"planned descent reverses"):
            self.audit(plan=plan,scene=2)

    def test_inconsistent_labels_and_injected_fields_rejected(self):
        self.rows[180]["focus"] = "PASS"
        with self.assertRaisesRegex(ValueError,"occluded focus"):
            self.audit()
        self.rows[180]["focus"] = "UNKNOWN"
        self.rows[180]["count"] = 1
        with self.assertRaisesRegex(ValueError,"absent count"):
            self.audit()
        self.rows[180]["count"] = 0
        self.rows[180]["provider"] = "injected"
        with self.assertRaisesRegex(ValueError,"fields"):
            self.audit()

    def test_phase_inputs_are_bounded_and_digest_changes(self):
        first = self.audit()
        self.rows[190].update(visibility="MISSING",occluder_id=None)
        self.assertNotEqual(first["annotations_sha256"],self.audit()["annotations_sha256"])
        self.contract["upward_tolerance_px"] = 50
        with self.assertRaisesRegex(ValueError,"tolerance"):
            self.audit()

    def test_no_files_network_dispatch_or_runtime(self):
        with ExitStack() as stack:
            for target in ("builtins.open","pathlib.Path.open","subprocess.Popen",
                           "socket.socket.connect","sqlite3.connect",
                           "vbp.multimodal.dispatcher.dispatch_authorized"):
                stack.enter_context(patch(target,side_effect=AssertionError(target)))
            self.assertEqual(self.audit()["status"],"OBSERVED_CONSTRAINTS_CLEAR")


if __name__ == "__main__":
    unittest.main()
