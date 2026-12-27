import hashlib
import json
import unittest
from unittest.mock import patch

from labs.mvp4.oi.service_review import ServiceReviewError, review_service_contract
from labs.mvp4.quality.motion_summary import summarize
from test_mvp4_oi_workflow_review import candidate

ATTEMPT = "11111111-1111-4111-8111-111111111111"
INSTANCE = "22222222-2222-4222-8222-222222222222"
OTHER = "33333333-3333-4333-8333-333333333333"


def encode(data):
    return json.dumps(data).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def plan(graph, **changes):
    return encode({"mode": "OFFLINE_REVIEW", "workflow_sha256": digest(graph),
                   "attempt_id": ATTEMPT, "timeout_seconds": 30, **changes})


def catalog():
    # Independent fixture lists the names of inputs and number of output slots.
    # It is a normalized claim, not a server response or runtime schema.
    return {
        "UNETLoader": {"inputs": ["unet_name", "weight_dtype"], "output_slots": 1},
        "CLIPLoader": {"inputs": ["clip_name", "type", "device"], "output_slots": 1},
        "VAELoader": {"inputs": ["vae_name"], "output_slots": 1},
        "CLIPTextEncode": {"inputs": ["clip", "text"], "output_slots": 1},
        "Wan22ImageToVideoLatent": {"inputs": ["width", "height", "length", "batch_size", "vae"], "output_slots": 1},
        "ModelSamplingSD3": {"inputs": ["model", "shift"], "output_slots": 1},
        "KSampler": {"inputs": ["model", "positive", "negative", "latent_image", "seed",
                                 "steps", "cfg", "sampler_name", "scheduler", "denoise"], "output_slots": 1},
        "VAEDecode": {"inputs": ["samples", "vae"], "output_slots": 1},
        "CreateVideo": {"inputs": ["images", "fps"], "output_slots": 1},
        "SaveVideo": {"inputs": ["video", "filename_prefix", "format", "codec"], "output_slots": 0},
    }


def capture(raw, state, **changes):
    return encode({"plan_sha256": digest(raw), "attempt_id": ATTEMPT, "instance_id": INSTANCE,
                   "state": state, **changes})


def lifecycle(raw):
    return {"start": capture(raw, "STARTED_REPORTED"),
            "readiness": capture(raw, "READY_REPORTED", elapsed_seconds=30, catalog=catalog()),
            "cleanup": capture(raw, "EXITED_REPORTED", exit_code=-15)}


class ServiceReviewTests(unittest.TestCase):
    def assert_blocked(self, result):
        for key in ("start_allowed", "execution_eligible", "retry_eligible", "terminate_allowed", "reuse_eligible"):
            self.assertIs(result[key], False)
        for key in ("runtime_status", "actual_cleanup", "actual_schema", "rights_status",
                    "model_availability", "quota_status"):
            self.assertEqual(result[key], "NOT_ASSESSED")

    def review(self, **changes):
        graph = encode(candidate())
        raw = changes.pop("plan", plan(graph))
        args = {"expected_plan_sha256": digest(raw), "workflow": graph, **lifecycle(raw)}
        args.update(changes)
        return review_service_contract(raw, **args)

    def test_declared_complete_lifecycle_has_no_authority(self):
        result = self.review()
        self.assertEqual(result["status"], "DECLARED_CONSISTENT")
        self.assertEqual(result["catalog_status"], "DECLARED_MATCH")
        self.assertEqual(result["instance_binding"], "DECLARED_CONSISTENT")
        self.assert_blocked(result)
        self.assertNotIn(INSTANCE, repr(result))

    def test_missing_lifecycle_is_incomplete(self):
        for field in ("start", "readiness", "cleanup"):
            result = self.review(**{field: None})
            self.assertEqual(result["status"], "DECLARED_INCOMPLETE")
            self.assert_blocked(result)

    def test_invalid_timeout_and_mode(self):
        graph = encode(candidate())
        for value in (0, True, 301, 1.0):
            with self.subTest(value=value), self.assertRaises(ServiceReviewError):
                self.review(plan=plan(graph, timeout_seconds=value))
        with self.assertRaises(ServiceReviewError):
            self.review(plan=plan(graph, mode="RUN"))

    def test_wrong_plan_or_graph_digest(self):
        graph = encode(candidate())
        with self.assertRaises(ServiceReviewError):
            self.review(expected_plan_sha256="a"*64)
        with self.assertRaises(ServiceReviewError):
            self.review(plan=plan(graph, workflow_sha256="a"*64))

    def test_graph_requires_existing_closed_profile(self):
        invalid = encode({"nodes": []})
        with self.assertRaises(ServiceReviewError):
            self.review(plan=plan(invalid), workflow=invalid)

    def test_single_class_is_not_readiness(self):
        raw = plan(encode(candidate()))
        one = {"Wan22ImageToVideoLatent": catalog()["Wan22ImageToVideoLatent"]}
        result = self.review(readiness=capture(raw, "READY_REPORTED", elapsed_seconds=1, catalog=one))
        self.assertEqual(result["status"], "DECLARED_CONFLICT")
        self.assertGreater(result["missing_classes"], 0)

    def test_missing_port_and_slot_rejected_as_gap(self):
        raw = plan(encode(candidate()))
        c = catalog()
        c["KSampler"]["inputs"].remove("positive")
        c["UNETLoader"]["output_slots"] = 0
        result = self.review(readiness=capture(raw, "READY_REPORTED", elapsed_seconds=1, catalog=c))
        self.assertEqual(result["status"], "DECLARED_CONFLICT")
        self.assertEqual(result["missing_ports"], 1)
        self.assertEqual(result["insufficient_slot_classes"], 1)

    def test_invalid_catalog_values(self):
        raw = plan(encode(candidate()))
        for malformed in (None, [], {"Wan22ImageToVideoLatent": None},
                          {"A": {"inputs": ["x", "x"], "output_slots": 1}},
                          {"A": {"inputs": ["x"], "output_slots": True}}):
            with self.assertRaises(ServiceReviewError):
                self.review(readiness=capture(raw, "READY_REPORTED", elapsed_seconds=1, catalog=malformed))

    def test_unbound_snapshots(self):
        raw = plan(encode(candidate()))
        for changes in ({"attempt_id": OTHER}, {"plan_sha256": "a"*64}, {"instance_id": "abc"}):
            with self.assertRaises(ServiceReviewError):
                self.review(start=capture(raw, "STARTED_REPORTED", **changes))

    def test_foreign_instance_conflicts(self):
        raw = plan(encode(candidate()))
        result = self.review(readiness=capture(raw, "READY_REPORTED", elapsed_seconds=1,
                                               catalog=catalog(), instance_id=OTHER))
        self.assertEqual(result["instance_binding"], "CONFLICT")
        self.assertEqual(result["status"], "DECLARED_CONFLICT")

    def test_early_exit_timeout_and_deadline(self):
        raw = plan(encode(candidate()))
        for changes in (
            {"start": capture(raw, "EXITED_REPORTED")},
            {"readiness": capture(raw, "TIMEOUT_REPORTED", elapsed_seconds=30, catalog=None)},
            {"readiness": capture(raw, "READY_REPORTED", elapsed_seconds=31, catalog=catalog())},
        ):
            self.assertEqual(self.review(**changes)["status"], "DECLARED_CONFLICT")

    def test_cleanup_claim_not_exit_or_exit_code_missing(self):
        raw = plan(encode(candidate()))
        for state, code, expected in (("RUNNING_REPORTED", None, "DECLARED_CONFLICT"),
                                      ("UNKNOWN", None, "DECLARED_INCOMPLETE"),
                                      ("EXITED_REPORTED", None, "DECLARED_INCOMPLETE")):
            result = self.review(cleanup=capture(raw, state, exit_code=code))
            self.assertEqual(result["status"], expected)
            self.assert_blocked(result)
        for state, code in (("RUNNING_REPORTED", 1), ("EXITED_REPORTED", False)):
            with self.assertRaises(ServiceReviewError):
                self.review(cleanup=capture(raw, state, exit_code=code))

    def test_no_network_process_or_filesystem_calls(self):
        with patch("urllib.request.urlopen") as net, patch("subprocess.Popen") as process, \
                patch("pathlib.Path.open") as file:
            self.assert_blocked(self.review())
            net.assert_not_called()
            process.assert_not_called()
            file.assert_not_called()


def paired_reports(values):
    n = len(values) + 1
    base = {"frames": n, "sha256": "a"*64}
    rows = [{"global_xy": None, "light": 0, "sharp": 0} for _ in range(n)]
    return {**base, "fps": 24, "mad": values}, {**base, "valid_pairs": 0, "data": rows}


class ExistingQualityRegressionTests(unittest.TestCase):
    """Reuse the existing summary; no metric, detector, image library or CLI added."""

    def test_duplicate_transition(self):
        self.assertEqual(summarize(*paired_reports([0, 0]))["repeticoes"], 2)

    def test_static_transition_run(self):
        self.assertEqual(summarize(*paired_reports([1, .2, .3, 1]))["maior_sequencia_quase_estatica"], 2)

    def test_jump_and_no_jump(self):
        self.assertEqual(summarize(*paired_reports([1, 1, 25]))["saltos"], [3])
        self.assertEqual(summarize(*paired_reports([2, 3]))["saltos"], [])

    def test_empty_transition_rejected(self):
        with self.assertRaises(ValueError):
            summarize(*paired_reports([]))

    def test_technical_summary_never_claims_subject_or_publication(self):
        r = summarize(*paired_reports([1, 2]))
        self.assertEqual(r["subject_motion"], "NOT_ASSESSED")
        self.assertTrue(r["human_review_required"])
        self.assertFalse(r["publication_eligible"])


if __name__ == "__main__":
    unittest.main()
