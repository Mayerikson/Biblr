import hashlib
import json
import unittest
from unittest.mock import patch

from labs.mvp4.oi.inference_contract import (
    ContractReviewError, review_acquisition_contract, review_inference_contract,
)

GIB = 2**30
SHA = "a" * 64
REV = "b" * 40
JOB = "11111111-1111-4111-8111-111111111111"
OTHER_JOB = "22222222-2222-4222-8222-222222222222"
IDENTITY = {"workflow_sha256": "c" * 64, "source_sha256": "d" * 64}
LIMITS = {"reported_free_bytes": 10 * GIB, "declared_budget_bytes": 10 * GIB}


def encode(data):
    return json.dumps(data).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def item(**changes):
    return {"source_id": "synthetic", "revision": REV, "source_path": "source.bin",
            "target": "models/model.bin", "bytes": 12, "sha256": SHA, **changes}


def plan(*rows, mode="DRY_RUN"):
    return encode({"mode": mode, "files": list(rows or (item(),))})


def claim(**changes):
    return {"target": "models/model.bin", "source_id": "synthetic", "revision": REV,
            "bytes": 12, "sha256": SHA, **changes}


def observed(raw, *rows, **changes):
    return encode({"plan_sha256": digest(raw), "files": list(rows or (claim(),)), **changes})


def request(raw, **changes):
    return encode({"plan_sha256": digest(raw), **IDENTITY,
                   "timeout_seconds": 30, "expected_output": "render.mp4", **changes})


def receipt(job=JOB):
    return encode({"identity": IDENTITY, "prompt_id": job})


def checkpoint():
    return encode({"identity": IDENTITY, "status": "SUBMISSION_PENDING"})


def history(job=JOB, status="success", completed=True):
    return encode({JOB: {"prompt": [1, job], "status": {
        "status_str": status, "completed": completed}, "outputs": {}}})


def output(**changes):
    return {"path": "render.mp4", "kind": "regular", "bytes": 12, "sha256": SHA, **changes}


def snapshot(req, *rows, complete=True, after=False, job=JOB, **changes):
    value = {"request_sha256": digest(req), "complete": complete, "files": list(rows), **changes}
    if after:
        value["prompt_id"] = job
    return encode(value)


class InferenceContractTests(unittest.TestCase):
    def assert_blocked(self, result):
        for field in ("download_allowed", "execution_eligible", "reuse_eligible", "retry_eligible"):
            self.assertIs(result[field], False)
        for field in ("rights_status", "runtime_status", "quota_status", "actual_integrity", "media_quality"):
            self.assertEqual(result[field], "NOT_ASSESSED")

    def acquire(self, raw=None, obs=None, **limits):
        raw = plan() if raw is None else raw
        return review_acquisition_contract(raw, expected_plan_sha256=digest(raw),
                                           observations=obs, **limits)

    def infer(self, **overrides):
        raw = plan()
        req = request(raw)
        args = {"expected_request_sha256": digest(req), "plan": raw,
                "observations": observed(raw), **LIMITS, "checkpoint": checkpoint(),
                "receipt": receipt(), "history": history(), "before": snapshot(req),
                "after": snapshot(req, output(), after=True)}
        req = overrides.pop("request", req)
        args.update(overrides)
        return review_inference_contract(req, **args)

    def test_acquisition_consistent_never_authorizes(self):
        raw = plan()
        result = self.acquire(raw, observed(raw), **LIMITS)
        self.assertEqual(result["status"], "DECLARED_CONSISTENT")
        self.assertEqual(result["counts"]["DECLARED_MATCH"], 1)
        self.assert_blocked(result)

    def test_execute_mode_not_accepted_and_wrong_digest(self):
        with self.assertRaises(ContractReviewError):
            self.acquire(plan(mode="EXECUTE"), **LIMITS)
        with self.assertRaises(ContractReviewError):
            review_acquisition_contract(plan(), expected_plan_sha256=SHA)

    def test_invalid_source_revision_target_or_hash(self):
        for row in (item(source_id="https://example.invalid"), item(revision="latest"),
                    item(target="../escape"), item(sha256=None), item(bytes=True)):
            with self.subTest(row=row), self.assertRaises(ContractReviewError):
                self.acquire(plan(row), **LIMITS)

    def test_duplicate_destination_or_source(self):
        for row in (item(source_path="other.bin", target="MODELS/MODEL.BIN"),
                    item(target="models/other.bin")):
            with self.assertRaises(ContractReviewError):
                self.acquire(plan(item(), row), **LIMITS)

    def test_acquisition_revision_source_conflict(self):
        raw = plan()
        for row in (claim(revision="f"*40), claim(source_id="other")):
            result = self.acquire(raw, observed(raw, row), **LIMITS)
            self.assertEqual(result["status"], "DECLARED_CONFLICT")
            self.assertEqual(result["source_conflicts"], 1)
            self.assert_blocked(result)

    def test_acquisition_size_hash_conflicts_or_missing(self):
        raw = plan()
        for row in (claim(bytes=11), claim(sha256="f"*64)):
            self.assertEqual(self.acquire(raw, observed(raw, row), **LIMITS)["status"],
                             "DECLARED_CONFLICT")
        for row in (claim(bytes=None), claim(sha256=None)):
            self.assertEqual(self.acquire(raw, observed(raw, row), **LIMITS)["status"],
                             "DECLARED_INCOMPLETE")

    def test_acquisition_unbound_duplicate_or_foreign_claim(self):
        raw = plan()
        for obs in (observed(raw, plan_sha256=SHA),
                    observed(raw, claim(), claim()), observed(raw, claim(target="foreign.bin"))):
            with self.assertRaises(ContractReviewError):
                self.acquire(raw, obs, **LIMITS)

    def test_missing_or_insufficient_capacity_cannot_pass(self):
        raw = plan()
        self.assertEqual(self.acquire(raw, observed(raw))["status"], "DECLARED_INCOMPLETE")
        self.assertEqual(self.acquire(raw, observed(raw), declared_budget_bytes=0)["status"],
                         "DECLARED_CONFLICT")

    def test_missing_observation_cannot_pass(self):
        self.assertEqual(self.acquire(**LIMITS)["status"], "DECLARED_INCOMPLETE")

    def test_complete_declared_attempt_never_authorizes(self):
        result = self.infer()
        self.assertEqual(result["status"], "DECLARED_CONSISTENT")
        self.assertEqual(result["recovery_status"], "SUCCESS_REPORTED")
        self.assert_blocked(result)
        self.assertNotIn(JOB, repr(result))
        self.assertNotIn("render.mp4", repr(result))

    def test_invalid_deadline_or_unbound_request(self):
        raw = plan()
        for value in (0, True, 1801, 1.5):
            req = request(raw, timeout_seconds=value)
            with self.assertRaises(ContractReviewError):
                self.infer(request=req, expected_request_sha256=digest(req))
        with self.assertRaises(ContractReviewError):
            self.infer(expected_request_sha256=SHA)

    def test_request_plan_mismatch(self):
        req = request(plan(), plan_sha256=SHA)
        with self.assertRaises(ContractReviewError):
            self.infer(request=req, expected_request_sha256=digest(req))

    def test_missing_receipt_or_history_cannot_pass(self):
        for overrides in ({"receipt": None}, {"history": None}, {"checkpoint": None}):
            self.assertEqual(self.infer(**overrides)["status"], "DECLARED_INCOMPLETE")

    def test_error_or_identity_conflict_never_pass(self):
        for h in (history(status="error", completed=False), history(job=OTHER_JOB)):
            self.assertEqual(self.infer(history=h)["status"], "DECLARED_CONFLICT")

    def test_preexisting_output_or_false_success_without_output(self):
        req = request(plan())
        self.assertEqual(self.infer(before=snapshot(req, output()))["status"], "DECLARED_CONFLICT")
        self.assertEqual(self.infer(after=snapshot(req, after=True))["status"], "DECLARED_CONFLICT")

    def test_wrong_job_wrong_path_extra_or_empty_file(self):
        req = request(plan())
        for snap in (snapshot(req, output(), after=True, job=OTHER_JOB),
                     snapshot(req, output(path="unrelated.mp4"), after=True),
                     snapshot(req, output(), output(path="two.mp4"), after=True),
                     snapshot(req, output(bytes=0), after=True)):
            self.assertEqual(self.infer(after=snap)["status"], "DECLARED_CONFLICT")

    def test_partial_or_absent_snapshots_cannot_pass(self):
        req = request(plan())
        for overrides in ({"before": None}, {"after": None},
                          {"before": snapshot(req, complete=False)},
                          {"after": snapshot(req, output(), after=True, complete=False)},
                          {"after": snapshot(req, output(sha256=None), after=True)}):
            self.assertEqual(self.infer(**overrides)["status"], "DECLARED_INCOMPLETE")

    def test_bad_output_metadata_rejected(self):
        req = request(plan())
        for snap in (snapshot(req, output(kind="symlink"), after=True),
                     snapshot(req, output(path="../escape"), after=True),
                     snapshot(req, output(), after=True, request_sha256=SHA)):
            with self.assertRaises(ContractReviewError):
                self.infer(after=snap)

    def test_acquisition_conflict_blocks_consistent_output(self):
        raw = plan()
        self.assertEqual(self.infer(observations=observed(raw, claim(revision="f"*40)))["status"],
                         "DECLARED_CONFLICT")
        self.assertEqual(self.infer(observations=None)["status"], "DECLARED_INCOMPLETE")

    def test_no_external_or_filesystem_calls(self):
        with patch("urllib.request.urlopen") as net, patch("pathlib.Path.open") as path:
            result = self.infer()
            self.assert_blocked(result)
            net.assert_not_called()
            path.assert_not_called()


if __name__ == "__main__":
    unittest.main()
