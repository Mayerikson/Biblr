"""Pure trajectory tests, no encoding, media creation or subprocess calls."""
import math
import sys
import unittest

if sys.platform == "linux":
    from labs.mvp4 import programmatic_case_a as case


@unittest.skipUnless(sys.platform == "linux", "CPU pilot laboratory is Linux-only")
class CaseAPlanTests(unittest.TestCase):
    def test_plan_validates_all_frames(self):
        case.validate_plan()

    def test_exact_silent_shot_clock(self):
        self.assertEqual((case.WIDTH,case.HEIGHT,case.FPS,case.FRAMES),(1280,720,24,240))

    def test_initial_pick_and_place_states(self):
        self.assertEqual(case.scene_state(0)["pot"],case.LEFT_POT)
        self.assertEqual(case.scene_state(case.PICK)["pot"],case.LEFT_POT)
        self.assertEqual(case.scene_state(case.PLACE)["pot"],case.RIGHT_POT)
        self.assertEqual(case.scene_state(239)["pot"],case.RIGHT_POT)
        self.assertEqual(case.scene_state(case.RELEASE)["attachment"],"right_table")

    def test_one_prop_and_contact(self):
        for i in range(case.FRAMES):
            s=case.scene_state(i)
            self.assertEqual(s["pot_count"],1)
            if s["attachment"]=="maya_hand":
                self.assertLess(math.dist(s["pot"],(s["grip"][0]+18,s["grip"][1])),1e-6)
            self.assertEqual(s["leo_x"],644)
            self.assertFalse(s["lamp_on"])

    def test_reject_frame_outside_shot(self):
        for i in (-1,240,True,1.2):
            with self.assertRaises(ValueError):
                case.scene_state(i)

    def test_movement_and_release(self):
        states=[case.scene_state(i) for i in range(case.FRAMES)]
        self.assertGreater(states[case.WALK_END]["maya_x"],states[case.WALK_START]["maya_x"])
        self.assertEqual(len({s["pot"] for s in states[case.RELEASE:]}),1)
        for a,b in zip(states,states[1:]):
            self.assertLessEqual(math.dist(a["pot"],b["pot"]),24)
            self.assertGreaterEqual(b["maya_x"]+1e-8,a["maya_x"])


if __name__=="__main__":
    unittest.main()
