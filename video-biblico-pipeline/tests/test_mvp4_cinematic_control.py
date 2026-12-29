"""Synthetic counterexamples for cinematic control without rendering."""
from copy import deepcopy
from contextlib import ExitStack
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from labs.mvp4.cinematic_control import plan_cinematic_controls

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "mvp4"


def fixture(name):
    brief = json.loads((FIXTURES / f"offline_briefing_{name}.json").read_text(encoding="utf-8"))
    positions = ([(100, 400, 0), (100, 400, 0), (200, 300, 0), (300, 400, 0)]
                 if name == "seed" else [(300, 300, 0), (300, 300, 0), (300, 300, 90), (300, 300, 180)])
    controls = []
    for i, beat in enumerate(brief["beats"]):
        prop = next(iter(beat["before"]))
        start, end = positions[i:i+2]
        middle = tuple((a + b) / 2 for a, b in zip(start, end))
        keys, anchors = [], []
        for frame, position, state in zip((0, 120, 239), (start, middle, end),
                                          (beat["before"][prop], beat["before"][prop], beat["after"][prop])):
            x, y, rotation = position
            keys.append(dict(frame=frame, x=x, y=y, scale=1, rotation=rotation))
            anchors.append(dict(frame=frame, state=state, box=[x-5, y-5, x+5, y+5],
                                subject_depth=3, focus_near=2, focus_far=4))
        controls.append(dict(scene=i+1, prop=prop, keyframes=keys, anchors=anchors))
    return brief, controls


class CinematicControlsTests(unittest.TestCase):
    def setUp(self):
        self.brief, self.controls = fixture("seed")

    def test_two_themes_preserve_no_dispatch_and_exact_clock(self):
        for name in ("seed", "gears"):
            brief, controls = fixture(name)
            original = deepcopy((brief, controls))
            report = plan_cinematic_controls(brief, controls)
            self.assertEqual(report, plan_cinematic_controls(brief, controls))
            self.assertEqual((brief, controls), original)
            self.assertEqual(report["frames_checked"], 720)
            self.assertEqual(report["status"], "FIXTURE_PASS")
            self.assertEqual(report["observed_visual_quality"], "NOT_RUN")
            self.assertEqual(report["physical_interaction"], "NOT_ASSESSED")
            self.assertFalse(report["execution_eligible"])
            self.assertEqual(report["incremental_cash_brl"], 0)
            self.assertEqual([r["router_status"] for r in report["shots"]], ["BLOCKED"]*3)
            self.assertEqual([r["anchor_frames"] for r in report["shots"]], [[0,120,239]]*3)
            for row, control in zip(report["shots"], controls):
                self.assertEqual(row["keyframes"], control["keyframes"])
                self.assertEqual([a["transform"] for a in row["reference_frames"]],
                                 [{k:v for k,v in key.items() if k != "frame"} for key in control["keyframes"]])

    def reject(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            plan_cinematic_controls(self.brief, self.controls)

    def test_rejects_overshoot_between_correct_anchors(self):
        self.controls[1]["keyframes"].insert(1, dict(frame=60,x=350,y=375,scale=1,rotation=0))
        self.reject("overshoots")

    def test_rejects_abrupt_motion_inside_corridor(self):
        keys = self.controls[1]["keyframes"]
        keys.insert(1, dict(keys[1],frame=1))
        self.reject("per-frame")

    def test_rejects_scale_jump(self):
        keys = self.controls[1]["keyframes"]
        keys.insert(1, dict(keys[0],frame=1,scale=3))
        self.reject("per-frame")

    def test_rejects_missed_terminal_target(self):
        self.controls[1]["keyframes"][-1]["x"] = 215
        self.reject("anchor target")

    def test_rejects_seed_outside_declared_focus(self):
        self.controls[1]["anchors"][1]["subject_depth"] = 5
        self.reject("focus")

    def test_rejects_missing_intermediate_anchor(self):
        del self.controls[1]["anchors"][1]
        self.reject("anchors required")

    def test_rejects_inconsistent_final_state(self):
        self.controls[1]["anchors"][-1]["state"] = "on_ground"
        self.reject("state conflicts")

    def test_rejects_cut_teleport_even_with_valid_anchor(self):
        self.controls[1]["keyframes"][0]["x"] += 2
        self.reject("discontinuity")

    def test_rejects_camera_only_state_change(self):
        c = self.controls[1]
        for key, anchor in zip(c["keyframes"], c["anchors"]):
            key.update(x=100,y=400)
            anchor["box"] = [95,395,105,405]
        self.reject("lacks object motion")

    def test_rejects_unregistered_prop(self):
        self.controls[1]["prop"] = "unregistered"
        self.reject("referenced tracked prop")

    def test_rejects_invalid_frame_or_nonfinite_focus(self):
        self.controls[1]["anchors"][1]["frame"] = True
        self.reject("anchor frame")
        self.controls[1]["anchors"][1]["frame"] = 120
        self.controls[1]["anchors"][1]["focus_far"] = float("nan")
        self.reject("control number")

    def test_rejects_external_request_injection(self):
        self.controls[1]["provider"] = "external"
        self.reject("control fields")

    def test_no_network_render_or_file_access(self):
        with ExitStack() as stack:
            for name in ("socket.socket.connect", "urllib.request.urlopen", "subprocess.Popen",
                         "sqlite3.connect", "builtins.open", "pathlib.Path.open",
                         "vbp.multimodal.dispatcher.dispatch_authorized",
                         "vbp.renderers.ffmpeg.FFmpegRenderer.render"):
                stack.enter_context(patch(name, side_effect=AssertionError(name)))
            self.assertEqual(plan_cinematic_controls(self.brief, self.controls)["status"], "FIXTURE_PASS")


if __name__ == "__main__":
    unittest.main()
