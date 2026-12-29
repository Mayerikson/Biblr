from copy import deepcopy
from contextlib import ExitStack
from hashlib import sha256
import unittest
from unittest.mock import patch

from labs.mvp4.cinematic_control import plan_cinematic_controls
from labs.mvp4.quality_observations import audit_observations
from vbp.character_motion import interpolate_transform
from test_mvp4_cinematic_control import fixture


class ObservationGateTests(unittest.TestCase):
    def setUp(self):
        self.plan = plan_cinematic_controls(*fixture("seed"))
        shot = self.plan["shots"][1]
        self.rows = []
        for frame in range(240):
            t = interpolate_transform(shot["keyframes"], 240, frame)
            self.rows.append(dict(frame=frame, count=1, center=[t["x"],t["y"]], focus="PASS"))
        self.data = b"synthetic-observation-fixture"
        self.digest = sha256(self.data).hexdigest()

    def audit(self, rows=None, **kwargs):
        options = dict(evidence_kind="SYNTHETIC_FIXTURE", plan=self.plan, scene=2, tolerance_px=5)
        options.update(kwargs)
        return audit_observations(self.data, self.digest, 240, (1280,720),
                                  self.rows if rows is None else rows, **options)

    def test_all_observations_clear_still_no_automatic_approval(self):
        before = deepcopy(self.rows)
        r = self.audit()
        self.assertEqual(r["status"], "OBSERVED_CONSTRAINTS_CLEAR")
        self.assertEqual(r["max_center_error_px"], 0)
        self.assertEqual(r["artistic_acceptance"], "PENDING")
        self.assertFalse(r["execution_eligible"])
        self.assertFalse(r["publication_eligible"])
        self.assertFalse(r["automatic_focus_detection"])
        self.assertEqual(before, self.rows)

    def test_duplicate_is_blocking_even_for_partial_unpaired_evidence(self):
        rows = [dict(frame=21,count=2,center=None,focus="UNKNOWN")]
        r = self.audit(rows, plan=None, scene=None, tolerance_px=None)
        self.assertEqual((r["status"], r["duplicate_samples"], r["comparison"]),
                         ("BLOCKED",1,"UNPAIRED"))

    def test_missing_object_blocks(self):
        self.rows[10].update(count=0, center=None)
        self.assertEqual(self.audit()["missing_samples"], 1)
        self.assertEqual(self.audit()["status"], "BLOCKED")

    def test_trajectory_overshoot(self):
        self.rows[85]["center"][0] += 30
        r = self.audit()
        self.assertEqual(r["status"], "BLOCKED")
        self.assertIn(dict(frame=85,reason="TRAJECTORY_ERROR"), r["failures"])

    def test_missed_final_anchor_even_when_tolerance_is_loose(self):
        self.rows[-1]["center"][0] += 6
        r = self.audit(tolerance_px=10)
        self.assertEqual(r["failures"], [dict(frame=239,reason="ANCHOR_MISSED")])

    def test_focused_plan_does_not_override_observed_blur(self):
        self.rows[120]["focus"] = "FAIL"
        self.assertIn(dict(frame=120,reason="OBSERVED_FOCUS_FAIL"), self.audit()["failures"])

    def test_partial_and_unknown_coverage_never_clear(self):
        self.assertEqual(self.audit(self.rows[::3])["status"], "INSUFFICIENT_EVIDENCE")
        self.rows[20]["focus"] = "UNKNOWN"
        self.assertEqual(self.audit()["status"], "INSUFFICIENT_EVIDENCE")

    def test_uncertain_count_or_center_never_clear(self):
        self.rows[0].update(count=None,center=None)
        self.rows[1]["center"] = None
        self.assertEqual(self.audit()["status"], "INSUFFICIENT_EVIDENCE")

    def test_unpaired_complete_never_clear(self):
        self.assertEqual(self.audit(plan=None,scene=None,tolerance_px=None)["status"],
                         "INSUFFICIENT_EVIDENCE")

    def test_digest_binding(self):
        self.digest = "0"*64
        with self.assertRaisesRegex(ValueError,"digest"):
            self.audit()

    def test_duplicate_sample_and_nonfinite_rejected(self):
        with self.assertRaisesRegex(ValueError,"unordered"):
            self.audit([self.rows[0],self.rows[0]])
        self.rows[10]["center"] = [float("nan"),100]
        with self.assertRaisesRegex(ValueError,"center"):
            self.audit()

    def test_route_injection_rejected(self):
        self.rows[0]["provider"] = "external"
        with self.assertRaisesRegex(ValueError,"fields"):
            self.audit()

    def test_annotations_digest_changes_and_outside_frame_rejected(self):
        original = self.audit()["annotations_sha256"]
        self.rows[10]["focus"] = "UNKNOWN"
        self.assertNotEqual(self.audit()["annotations_sha256"], original)
        self.rows[10]["center"] = [1280,100]
        with self.assertRaisesRegex(ValueError,"center"):
            self.audit()

    def test_no_network_no_disk_no_dispatch(self):
        with ExitStack() as stack:
            for target in ("builtins.open", "pathlib.Path.open", "subprocess.Popen",
                           "socket.socket.connect", "sqlite3.connect",
                           "vbp.multimodal.dispatcher.dispatch_authorized"):
                stack.enter_context(patch(target, side_effect=AssertionError(target)))
            self.assertEqual(self.audit()["status"], "OBSERVED_CONSTRAINTS_CLEAR")

    def test_plan_dimensions_and_timebase_must_match(self):
        with self.assertRaisesRegex(ValueError,"incomparable"):
            audit_observations(self.data,self.digest,240,(896,512),self.rows,
                               evidence_kind="SYNTHETIC_FIXTURE",plan=self.plan,scene=2,tolerance_px=5)


if __name__ == "__main__":
    unittest.main()
