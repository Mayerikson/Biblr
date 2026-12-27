"""Synthetic composition boundary checks; no runtime or private assets."""
import hashlib
import json
import unittest
from unittest.mock import patch

from labs.mvp4.oi.composition_review import PROFILE, review_composition
from labs.mvp4.oi.inference_contract import review_inference_contract
from labs.mvp4.oi.service_review import review_service_contract
from labs.mvp4.oi.workflow_review import review_wan_candidate
import test_mvp4_oi_inference_contract as inf
import test_mvp4_oi_service_quality_review as svc

ATTEMPT = svc.ATTEMPT
INSTANCE = svc.INSTANCE
# Distinct attempt and receipt identifiers; common strings are not linkage.
JOB = "44444444-4444-4444-8444-444444444444"
OTHER = svc.OTHER
SNAPSHOTS = (
    "acquisition_plan", "observations", "start", "readiness", "cleanup",
    "checkpoint", "receipt", "history", "queue", "saved", "before", "after",
)


def encode(obj):
    return json.dumps(obj).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def make_binding(args, **changes):
    link = {
        "profile": PROFILE,
        "workflow_sha256": digest(args["workflow"]),
        "source_sha256": json.loads(args["request"])["source_sha256"],
        "service_plan_sha256": digest(args["service_plan"]),
        "request_sha256": digest(args["request"]),
        "attempt_id": ATTEMPT, "instance_id": INSTANCE, "prompt_id": JOB,
        "reported_free_bytes": args["reported_free_bytes"],
        "declared_budget_bytes": args["declared_budget_bytes"],
        "snapshot_sha256": {k: None if args.get(k) is None else digest(args[k])
                            for k in SNAPSHOTS},
        **changes,
    }
    raw = encode(link)
    args.update(binding=raw, expected_binding_sha256=digest(raw))
    return args


def fixture(*, alternate_graph=False, job=JOB, **changes):
    workflow = svc.encode(svc.candidate())
    graph_sha = digest(workflow)
    if alternate_graph:
        other = svc.candidate()
        sampler = next(node for node in other.values() if node["class_type"] == "KSampler")
        sampler["inputs"]["seed"] = (sampler["inputs"]["seed"] + 1) % (2**64)
        graph_sha = review_wan_candidate(svc.encode(other))["graph_sha256"]
        assert graph_sha != digest(workflow)
    identity = {"workflow_sha256": graph_sha, "source_sha256": "d" * 64}
    service_plan = svc.plan(workflow)
    acquisition_plan = inf.plan()
    request = inf.request(acquisition_plan, **identity)
    terminal = {"prompt": [1, job],
                "status": {"status_str": "success", "completed": True}, "outputs": {}}
    args = dict(workflow=workflow, service_plan=service_plan,
                expected_service_plan_sha256=digest(service_plan), request=request,
                expected_request_sha256=digest(request), acquisition_plan=acquisition_plan,
                **svc.lifecycle(service_plan), observations=inf.observed(acquisition_plan),
                **inf.LIMITS, checkpoint=encode({"identity": identity, "status": "SUBMISSION_PENDING"}),
                receipt=encode({"identity": identity, "prompt_id": job}),
                history=encode({job: terminal}),
                queue=encode({"queue_running": [], "queue_pending": []}), saved=None,
                before=inf.snapshot(request), after=inf.snapshot(request, inf.output(),
                                                              after=True, job=job))
    args.update(changes)
    return make_binding(args, prompt_id=job)


def individual(args):
    service = review_service_contract(args["service_plan"],
                                      expected_plan_sha256=args["expected_service_plan_sha256"],
                                      workflow=args["workflow"], start=args["start"],
                                      readiness=args["readiness"], cleanup=args["cleanup"])
    keys = ("observations", "reported_free_bytes", "declared_budget_bytes",
            "checkpoint", "receipt", "history", "queue", "saved", "before", "after")
    inference = review_inference_contract(args["request"],
                                          expected_request_sha256=args["expected_request_sha256"],
                                          plan=args["acquisition_plan"], **{k: args[k] for k in keys})
    return service, inference


class CompositionReviewTests(unittest.TestCase):
    def assert_blocked(self, result, status, reason=None):
        self.assertEqual(result["status"], status)
        if reason is not None:
            self.assertEqual(result["reason"], reason)
        for field in ("execution_eligible", "reuse_eligible", "retry_eligible",
                      "download_allowed", "start_allowed", "terminate_allowed", "g0_eligible"):
            self.assertIs(result[field], False)
        for field in ("runtime_status", "rights_status", "actual_integrity", "actual_cleanup",
                      "media_quality", "quota_status", "chronology_status", "provenance_status",
                      "actual_schema", "model_availability", "artifact_status"):
            self.assertEqual(result[field], "NOT_ASSESSED")
        for value in (ATTEMPT, INSTANCE, JOB, "render.mp4"):
            self.assertNotIn(value, repr(result))

    def test_explicitly_linked_distinct_ids_positive(self):
        self.assertNotEqual(ATTEMPT, JOB)
        args = fixture()
        result = review_composition(**args)
        self.assert_blocked(result, "DECLARED_CONSISTENT", "LINKED_DECLARATIONS_ONLY")
        self.assertEqual(result["binding_status"], "DECLARED_CONSISTENT")
        self.assertEqual(result["service_status"], "DECLARED_CONSISTENT")
        self.assertEqual(result["inference_status"], "DECLARED_CONSISTENT")

    def test_individually_consistent_different_workflow_conflicts(self):
        args = fixture(alternate_graph=True)
        self.assertEqual([r["status"] for r in individual(args)],
                         ["DECLARED_CONSISTENT", "DECLARED_CONSISTENT"])
        self.assert_blocked(review_composition(**args), "DECLARED_CONFLICT", "WORKFLOW_MISMATCH")

    def test_missing_cleanup_does_not_promote_inference(self):
        args = fixture(cleanup=None)
        self.assertEqual([r["status"] for r in individual(args)],
                         ["DECLARED_INCOMPLETE", "DECLARED_CONSISTENT"])
        self.assert_blocked(review_composition(**args), "DECLARED_INCOMPLETE")

    def test_missing_cleanup_with_old_digest_is_incomplete(self):
        args = fixture()
        args["cleanup"] = None
        self.assert_blocked(review_composition(**args), "DECLARED_INCOMPLETE")

    def test_missing_pinned_binding_is_incomplete_even_with_equal_ids(self):
        args = fixture(job=ATTEMPT)
        self.assertEqual([r["status"] for r in individual(args)],
                         ["DECLARED_CONSISTENT", "DECLARED_CONSISTENT"])
        for changes in ({"binding": None}, {"expected_binding_sha256": None}):
            with self.subTest(changes=changes):
                self.assert_blocked(review_composition(**dict(args, **changes)),
                                    "DECLARED_INCOMPLETE", "PINNED_BINDING_MISSING")

    def test_wrong_binding_digest(self):
        self.assert_blocked(review_composition(**dict(fixture(), expected_binding_sha256="a"*64)),
                            "DECLARED_CONFLICT", "INVALID_BINDING")

    def test_attempt_instance_and_receipt_claims_conflict(self):
        for field, reason in (("attempt_id", "ATTEMPT_MISMATCH"),
                              ("instance_id", "INSTANCE_MISMATCH"),
                              ("prompt_id", "RECEIPT_MISMATCH")):
            with self.subTest(field=field):
                self.assert_blocked(review_composition(**make_binding(fixture(), **{field: OTHER})),
                                    "DECLARED_CONFLICT", reason)

    def test_request_service_and_source_digests_bound(self):
        for field in ("workflow_sha256", "source_sha256", "service_plan_sha256", "request_sha256"):
            with self.subTest(field=field):
                self.assert_blocked(review_composition(**make_binding(fixture(), **{field: "0"*64})),
                                    "DECLARED_CONFLICT", "BOUND_IDENTITY_MISMATCH")

    def test_receipt_replacement_rejected_even_with_consistent_component(self):
        args = fixture()
        # Same logical receipt but different exact bytes; the pinned digest cannot be recomputed silently.
        changed = dict(args, receipt=args["receipt"] + b" ")
        self.assertEqual(individual(changed)[1]["status"], "DECLARED_CONSISTENT")
        self.assert_blocked(review_composition(**changed), "DECLARED_CONFLICT", "SNAPSHOT_DIGEST_MISMATCH")

    def test_replaced_lifecycle_snapshot_rejected(self):
        args = fixture()
        changed = dict(args, cleanup=args["cleanup"] + b" ")
        self.assertEqual(individual(changed)[0]["status"], "DECLARED_CONSISTENT")
        self.assert_blocked(review_composition(**changed), "DECLARED_CONFLICT", "SNAPSHOT_DIGEST_MISMATCH")

    def test_missing_required_queue_receipt_and_observations(self):
        for name in ("queue", "receipt", "observations", "start", "readiness", "before", "after"):
            with self.subTest(name=name):
                self.assert_blocked(review_composition(**fixture(**{name: None})), "DECLARED_INCOMPLETE")

    def test_contradictory_running_service_or_job(self):
        args = fixture()
        cleanup = svc.capture(args["service_plan"], "RUNNING_REPORTED", exit_code=None)
        self.assert_blocked(review_composition(**fixture(cleanup=cleanup)),
                            "DECLARED_CONFLICT", "COMPONENT_CONFLICT")
        queue = encode({"queue_running": [[1, JOB]], "queue_pending": []})
        self.assert_blocked(review_composition(**fixture(queue=queue)),
                            "DECLARED_CONFLICT", "COMPONENT_CONFLICT")

    def test_unbound_extra_snapshot_conflict(self):
        args = fixture()
        saved = json.loads(args["history"])[JOB]
        self.assert_blocked(review_composition(**dict(args, saved=encode(saved))),
                            "DECLARED_CONFLICT", "SNAPSHOT_DIGEST_MISMATCH")

    def test_capacity_claim_bound(self):
        args = fixture()
        self.assert_blocked(review_composition(**dict(args, declared_budget_bytes=inf.LIMITS["declared_budget_bytes"]+1)),
                            "DECLARED_CONFLICT", "CAPACITY_BINDING_MISMATCH")

    def test_bad_binding_shapes_and_invalid_metadata(self):
        for changes in ({"profile": "wrong"}, {"extra": True},
                        {"snapshot_sha256": {}}, {"snapshot_sha256": None},
                        {"prompt_id": "not-uuid"}, {"reported_free_bytes": True}):
            with self.subTest(changes=changes):
                self.assert_blocked(review_composition(**make_binding(fixture(), **changes)), "DECLARED_CONFLICT")
        args = fixture()
        bad = b'{"profile":"x","profile":"y"}'
        self.assert_blocked(review_composition(**dict(args, binding=bad, expected_binding_sha256=digest(bad))),
                            "DECLARED_CONFLICT")

    def test_required_inputs_missing_and_malformed(self):
        for name in ("workflow", "service_plan", "request", "acquisition_plan"):
            with self.subTest(name=name):
                self.assert_blocked(review_composition(**dict(fixture(), **{name: None})), "DECLARED_INCOMPLETE")
                self.assert_blocked(review_composition(**dict(fixture(), **{name: b"invalid"})), "DECLARED_CONFLICT")

    def test_no_process_network_or_file_access(self):
        with patch("urllib.request.urlopen") as net, patch("subprocess.Popen") as process, \
                patch("pathlib.Path.open") as file:
            self.assert_blocked(review_composition(**fixture()), "DECLARED_CONSISTENT")
            net.assert_not_called()
            process.assert_not_called()
            file.assert_not_called()


if __name__ == "__main__":
    unittest.main()
