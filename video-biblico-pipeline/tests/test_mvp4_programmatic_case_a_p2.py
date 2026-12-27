"""P2 pure plan tests, no media, rendering, encoder or external execution."""
import math
import sys
import unittest
from unittest.mock import patch

if sys.platform=="linux":
    from labs.mvp4 import programmatic_case_a as p1
    from labs.mvp4 import programmatic_case_a_p2 as p2


@unittest.skipUnless(sys.platform=="linux","CPU pilot laboratory is Linux-only")
class CaseAP2Tests(unittest.TestCase):
    def test_geometric_targets_without_side_effects(self):
        with patch("subprocess.Popen",side_effect=AssertionError("no encoder")), \
             patch("subprocess.check_output",side_effect=AssertionError("no probe")):
            m=p2.validate_plan()
        self.assertEqual(m["preserved_pot_and_grip_frames"],240)

    def test_rest_pose_improvement(self):
        m=p2.motion_metrics()
        self.assertGreater(m["p1_rest_knee_degrees"],60)
        self.assertLessEqual(m["p2_rest_knee_degrees"],25)
        self.assertLessEqual(m["p2_final_knee_degrees"],25)

    def test_carrying_elbow_not_raised(self):
        m=p2.motion_metrics()
        self.assertEqual(m["p1_elbow_above_shoulder_frames_walking"],121)
        self.assertEqual(m["p2_elbow_above_shoulder_frames_walking"],0)

    def test_hip_slew_and_reach(self):
        profile=p2.hip_profile()
        self.assertEqual(len(profile),240)
        for a,b in zip(profile,profile[1:]):
            self.assertLessEqual(abs(a-b),p2.HIP_SLEW+1e-6)
        for i in range(p1.FRAMES):
            s=p2.scene_state(i)
            for dx,k,f in zip((-17,17),s["knees"],s["feet"]):
                hip=(s["maya_x"]+dx,s["hip_y"])
                self.assertAlmostEqual(math.dist(hip,k),p2.LEG_LENGTH)
                self.assertAlmostEqual(math.dist(k,f),p2.LEG_LENGTH)

    def test_one_object_continuity_exactly_preserved(self):
        for i in range(p1.FRAMES):
            a,b=p1.scene_state(i),p2.scene_state(i)
            for key in ("maya_x","leo_x","pot","attachment","grip","pot_count","lamp_on"):
                self.assertEqual(a[key],b[key])
        self.assertEqual(p2.scene_state(239)["pot"],p1.RIGHT_POT)

    def test_trailing_foot_recovers_without_floor_slide(self):
        start,end=p1.WALK_END,p2.RECOVERY_END
        self.assertEqual(p2.scene_state(start)["feet"][0][1],p1.FLOOR)
        self.assertAlmostEqual(p2.scene_state(end)["feet"][0][1],p1.FLOOR)
        self.assertLess(p2.scene_state((start+end)//2)["feet"][0][1],p1.FLOOR-10)
        self.assertEqual(tuple(p2.scene_state(i)["feet"][1] for i in range(start,end+1)),
                         (p2.scene_state(start)["feet"][1],)*(end-start+1))

    def test_frame_bounds(self):
        for frame in (-1,240,True,1.1):
            with self.assertRaises(ValueError):
                p2.scene_state(frame)


if __name__=="__main__":
    unittest.main()
