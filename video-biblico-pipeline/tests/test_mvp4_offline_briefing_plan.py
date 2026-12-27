"""Pure local M4-05 tests. They do not generate or render audio/video/images."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from labs.mvp4.offline_briefing_plan import plan_briefing
from vbp.multimodal.contracts import CapabilityRequest, PriceQuote, ProviderCapability, RouteMode
from vbp.multimodal.registry import ProviderRegistry
from vbp.multimodal.router import decide_route

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures" / "mvp4"
EVIDENCE = ROOT / "docs" / "mvp4" / "evidence"


def fixture(name):
    return json.loads((FIXTURES / f"offline_briefing_{name}.json").read_text(encoding="utf-8"))


class OfflineBriefingTests(unittest.TestCase):
    def setUp(self):
        self.seed, self.gears = fixture("seed"), fixture("gears")

    def test_two_distinct_themes_real_storyboard(self):
        a, b = plan_briefing(self.seed), plan_briefing(self.gears)
        self.assertNotEqual(a["theme"], b["theme"])
        self.assertNotEqual(a["input_sha256"], b["input_sha256"])
        for result, character, keyword in ((a, "iris", "semente"), (b, "teo", "engrenagens")):
            self.assertEqual(result["storyboard"]["titulo"], result["theme"])
            self.assertEqual(result["script_generation"], "NOT_RUN")
            self.assertEqual(result["profile"], "ficcao")
            scenes = result["storyboard"]["cenas"]
            self.assertEqual([s["id"] for s in scenes], [1, 2, 3])
            self.assertEqual(result["storyboard_explanation"]["total_cenas"], 3)
            for s in scenes:
                self.assertIn(keyword, s["descricao"].lower())
                self.assertIn(character, {c["id"] for c in s["personagens"]})
                self.assertEqual(s["tipo_visual"], "ilustracao_narrativa")
                self.assertTrue(s["prompt_imagem"])
                self.assertNotIn("estufa", s["descricao"].lower())
                self.assertNotIn("maya", s["descricao"].lower())
                self.assertNotIn("leo", {c["id"] for c in s["personagens"]})
        self.assertIn("nilo", {c["id"] for c in a["storyboard"]["cenas"][2]["personagens"]})
        self.assertEqual(len({s["descricao"] for result in (a, b) for s in result["storyboard"]["cenas"]}), 6)

    def test_actual_clock_and_renderer_estimate(self):
        for brief in (self.seed, self.gears):
            result = plan_briefing(brief)
            self.assertEqual(result["planned_frames"], 720)
            self.assertEqual([(s["start_frame"], s["end_frame"]) for s in result["timeline"]],
                             [(0, 240), (240, 480), (480, 720)])
            self.assertEqual([s["frames"] for s in result["timeline"]], [240]*3)
            self.assertEqual(result["clock_source"], "SYNTHETIC_SAMPLE_CLOCK_NO_AUDIO")
            e = result["render_contract_estimate"]
            self.assertEqual((e["scene_count"], e["width"], e["height"], e["fps"]), (3,1280,720,24))
            self.assertIsNone(e["duration_seconds"])  # estimate isn't measured media

    def test_candidate_methods_not_authorized(self):
        for name, methods in (("seed", ["G","H","H"]), ("gears", ["P","H","P"])):
            plan = plan_briefing(fixture(name))
            self.assertEqual([d["candidate"] for d in plan["scene_decisions"]], methods)
            self.assertFalse(plan["execution_eligible"])
            self.assertFalse(plan["publication_eligible"])
            self.assertEqual(plan["media"], "NOT_RUN")
            self.assertEqual(plan["incremental_cash_brl"], 0)
            for d in plan["scene_decisions"]:
                self.assertTrue(d["candidate_reason"])
                self.assertEqual(d["router_status"], "BLOCKED")
                self.assertEqual(d["candidate_status"], "PLANNED_ONLY")
                self.assertIsNone(d["provider"])
                self.assertFalse(d["render_eligible"])
                self.assertFalse(d["dispatch_eligible"])

    def test_state_continuity(self):
        for data, expected in ((self.seed, ["on_ground","on_ground","held","on_pedestal"]),
                               (self.gears, ["stopped","stopped","turning","stopped"])):
            rows = plan_briefing(data)["scene_decisions"]
            self.assertEqual([next(iter(rows[0]["before"].values()))] +
                             [next(iter(r["after"].values())) for r in rows], expected)
            for i in (1,2):
                self.assertEqual(rows[i-1]["after"], rows[i]["before"])

    def test_repeatable_no_input_mutation(self):
        original = deepcopy(self.seed)
        self.assertEqual(plan_briefing(self.seed), plan_briefing(self.seed))
        self.assertEqual(self.seed, original)

    def test_empty_theme_rejected(self):
        self.seed["theme"] = " "
        with self.assertRaisesRegex(ValueError, "theme"):
            plan_briefing(self.seed)

    def test_incoherent_clock_rejected(self):
        self.seed["clock"]["cuts"] = [0,240000,240000,720000]
        with self.assertRaisesRegex(ValueError, "strictly increase"):
            plan_briefing(self.seed)

    def test_wrong_frame_allocation_rejected(self):
        self.seed["clock"]["cuts"] = [0,120000,480000,720000]
        with self.assertRaisesRegex(ValueError, "boundaries"):
            plan_briefing(self.seed)

    def test_discontinuous_state_rejected(self):
        self.seed["beats"][1]["before"]["seed"] = "held"
        with self.assertRaisesRegex(ValueError, "continuity"):
            plan_briefing(self.seed)

    def test_unregistered_reference_rejected(self):
        self.seed["beats"][0]["refs"].append("unknown")
        with self.assertRaisesRegex(ValueError, "reference"):
            plan_briefing(self.seed)

    def test_storyboard_identity_mismatch_rejected(self):
        self.seed["beats"][2]["refs"].remove("nilo")
        with self.assertRaisesRegex(ValueError, "character reference mismatch"):
            plan_briefing(self.seed)

    def test_unknown_rights_rejected(self):
        self.seed["references"][0]["rights"] = "UNVERIFIED"
        with self.assertRaisesRegex(ValueError, "rights"):
            plan_briefing(self.seed)

    def test_external_route_or_render_injection_rejected(self):
        for key, value in (("provider", "external"), ("render", True), ("gpu", True)):
            b = deepcopy(self.seed)
            b[key] = value
            with self.assertRaisesRegex(ValueError, "unknown or missing fields"):
                plan_briefing(b)

    def test_default_biblical_profile_not_allowed(self):
        self.seed["profile"] = "biblico"
        with self.assertRaisesRegex(ValueError, "explicit original fixture profile"):
            plan_briefing(self.seed)

    def test_nonzero_budget_rejected(self):
        self.seed["budget_brl"] = 1
        with self.assertRaisesRegex(ValueError, "budget"):
            plan_briefing(self.seed)

    def test_actual_router_blocks_remote_and_unapproved_zero_cost(self):
        # Synthetic metadata only. No real provider identity, rights, price,
        # authorization, reservation, or dispatch is established by this test.
        now = datetime(2026, 12, 27, tzinfo=timezone.utc)
        quote = PriceQuote(Decimal("0"), "BRL", "synthetic", "test fixture",
                           now-timedelta(days=1), now+timedelta(days=1))
        fields = dict(provider_id="fixture", model_id="not-real", capabilities={"video_production"},
                      operations={"render"}, price=quote, quality_score=.8,
                      commercial_use=True, commercial_terms_source="synthetic fixture",
                      commercial_terms_verified_at=now-timedelta(days=1),
                      commercial_terms_valid_until=now+timedelta(days=1))
        request = CapabilityRequest(task_id="test", capability="video_production", operation="render",
                                    editorial_profile_id="proof", mode=RouteMode.AUTOMATIC,
                                    idempotency_key="test", currency="BRL", privacy_class="local_only",
                                    allow_verified_zero_cost=False, require_commercial_use=True)
        remote = ProviderCapability(**fields, privacy_classes={"remote_allowed"})
        denied = decide_route(request, ProviderRegistry([remote]), now=now)
        self.assertEqual(denied.status.value, "BLOCKED")
        self.assertEqual(denied.considered[0].reason, "privacy_class_not_supported")
        local = ProviderCapability(**fields, privacy_classes={"local_only"})
        no_grant = decide_route(request, ProviderRegistry([local]), now=now)
        self.assertEqual(no_grant.status.value, "NEEDS_APPROVAL")
        self.assertEqual(no_grant.reason, "explicit_scoped_authorization_required")

    def test_no_network_process_database_file_or_render_calls(self):
        forbidden = (
            "socket.socket.connect", "socket.socket.connect_ex", "socket.create_connection",
            "urllib.request.urlopen", "subprocess.Popen", "subprocess.run", "os.system",
            "sqlite3.connect", "pathlib.Path.mkdir", "pathlib.Path.write_bytes",
            "pathlib.Path.write_text", "pathlib.Path.open", "builtins.open",
            "vbp.config.load_config", "vbp.llm.build_provider",
            "vbp.multimodal.dispatcher.dispatch_authorized",
            "vbp.renderers.registry.load_renderer", "vbp.renderers.ffmpeg.FFmpegRenderer.validate",
            "vbp.renderers.ffmpeg.FFmpegRenderer.render", "vbp.renderers.ffmpeg.FFmpegRenderer.probe",
        )
        with ExitStack() as stack:
            for name in forbidden:
                stack.enter_context(patch(name, side_effect=AssertionError(f"forbidden: {name}")))
            a, b = plan_briefing(self.seed), plan_briefing(self.gears)
        self.assertEqual(a["planned_frames"] + b["planned_frames"], 1440)

    def test_checked_in_plans_match_actual_functions(self):
        for name in ("seed", "gears"):
            actual = plan_briefing(fixture(name))
            saved = json.loads((EVIDENCE / f"m4-05-offline-plan-{name}.json").read_text(encoding="utf-8"))
            self.assertEqual(actual, saved)


if __name__ == "__main__":
    unittest.main()
