import hashlib
import json
import unittest

from labs.mvp4.oi.recovery_review import (
    MAX_SNAPSHOT_BYTES, RecoveryReviewError, review_recovery,
)

WORKFLOW = "1" * 64
SOURCE = "2" * 64
JOB = "11111111-1111-4111-8111-111111111111"
OTHER = "22222222-2222-4222-8222-222222222222"
IDENTITY = {"workflow_sha256": WORKFLOW, "source_sha256": SOURCE}


def encode(obj):
    return json.dumps(obj).encode("utf-8")


def pending():
    return {"identity": dict(IDENTITY), "status": "SUBMISSION_PENDING"}


def rendered():
    return {"identity": dict(IDENTITY), "status": "RENDER_REPORTED",
            "report": {"prompt_id": JOB, "elapsed_seconds": 12, "outputs": {}}}


def receipt(job=JOB):
    return {"identity": dict(IDENTITY), "prompt_id": job}


def result(job=JOB, status="success", completed=True):
    return {"prompt": [1, job], "status": {"status_str": status, "completed": completed},
            "outputs": {"opaque": "PRIVATE_OUTPUT_PATH"}}


def queue(*, running=(), waiting=()):
    return {"queue_running": [[1, j] for j in running],
            "queue_pending": [[2, j] for j in waiting]}


def review(checkpoint, **kwargs):
    return review_recovery(workflow_sha256=WORKFLOW, source_sha256=SOURCE,
                           checkpoint=encode(checkpoint) if checkpoint is not None else None,
                           **{k: encode(v) if v is not None else None for k, v in kwargs.items()})


class RecoveryReviewTests(unittest.TestCase):
    def assert_blocked(self, report, status):
        self.assertEqual(report["status"], status)
        for key in ("execution_eligible", "retry_eligible", "reuse_eligible"):
            self.assertIs(report[key], False)
        for key in ("artifact_status", "rights_status", "runtime_status"):
            self.assertEqual(report[key], "NOT_ASSESSED")

    def test_missing_checkpoint_is_not_permission_to_submit(self):
        report = review(None, receipt=receipt(), queue=queue())
        self.assert_blocked(report, "MISSING_CHECKPOINT")
        self.assertEqual(report["queue_status"], "NOT_EVALUATED")

    def test_pending_without_receipt_does_not_guess_job_from_queue_or_result(self):
        report = review(pending(), queue=queue(running=[JOB]), history={JOB: result()})
        self.assert_blocked(report, "UNRESOLVED_SUBMISSION")
        self.assertEqual(report["next_review"], "RECOVER_RECEIPT_MANUALLY")

    def test_running_pending_and_no_target(self):
        for q, qstatus in ((queue(running=[JOB]), "RUNNING_REPORTED"),
                           (queue(waiting=[JOB]), "PENDING_REPORTED")):
            with self.subTest(q=q):
                report = review(pending(), receipt=receipt(), queue=q)
                self.assert_blocked(report, "ACTIVE_REPORTED")
                self.assertEqual(report["queue_status"], qstatus)
        report = review(pending(), receipt=receipt(), queue=queue(running=[OTHER]))
        self.assert_blocked(report, "UNKNOWN")
        self.assertEqual(report["queue_status"], "TARGET_NOT_LISTED")

    def test_missing_capture_is_not_empty_queue_or_failure(self):
        report = review(pending(), receipt=receipt())
        self.assert_blocked(report, "UNKNOWN")
        self.assertEqual(report["queue_status"], "NOT_CAPTURED")
        self.assertEqual(report["history_status"], "NOT_CAPTURED")

    def test_render_report_without_terminal_evidence(self):
        report = review(rendered())
        self.assert_blocked(report, "RENDER_REPORTED_UNVERIFIED")

    def test_saved_success_without_live_capture_is_only_report(self):
        report = review(pending(), receipt=receipt(), saved=result())
        self.assert_blocked(report, "SUCCESS_REPORTED")
        self.assertEqual(report["queue_status"], "NOT_CAPTURED")
        self.assertEqual(report["next_review"], "VERIFY_ARTIFACT_AND_RIGHTS")

    def test_bound_history_success_and_digests_without_echo(self):
        state = encode(rendered())
        history = encode({JOB: result()})
        report = review_recovery(workflow_sha256=WORKFLOW, source_sha256=SOURCE,
                                 checkpoint=state, history=history)
        self.assert_blocked(report, "SUCCESS_REPORTED")
        self.assertEqual(report["snapshot_sha256"]["checkpoint"], hashlib.sha256(state).hexdigest())
        self.assertEqual(report["snapshot_sha256"]["history"], hashlib.sha256(history).hexdigest())
        self.assertIsNone(report["snapshot_sha256"]["queue"])
        self.assertNotIn(JOB, str(report))
        self.assertNotIn("PRIVATE_OUTPUT_PATH", str(report))
        self.assertNotIn(WORKFLOW, str(report))

    def test_error_report_never_retries(self):
        report = review(pending(), receipt=receipt(), history={JOB: result(status="error", completed=False)})
        self.assert_blocked(report, "ERROR_REPORTED")
        self.assertEqual(report["next_review"], "REVIEW_FAILURE_MANUALLY")

    def test_active_and_terminal_evidence_conflict(self):
        for status in ("success", "error"):
            report = review(pending(), receipt=receipt(), history={JOB: result(status=status)},
                            queue=queue(running=[JOB]))
            self.assert_blocked(report, "CONFLICT")
        report = review(pending(), receipt=receipt(), saved=result(), queue=queue(waiting=[JOB]))
        self.assert_blocked(report, "CONFLICT")

    def test_history_and_saved_disagree(self):
        report = review(pending(), receipt=receipt(), saved=result(),
                        history={JOB: result(status="error", completed=False)})
        self.assert_blocked(report, "CONFLICT")
        report = review(pending(), receipt=receipt(), saved=result(),
                        history={JOB: result(completed=False)})
        self.assert_blocked(report, "CONFLICT")

    def test_job_binding_conflicts(self):
        for kwargs in ({"history": {JOB: result(OTHER)}}, {"saved": result(OTHER)}):
            with self.subTest(kwargs=kwargs):
                self.assert_blocked(review(pending(), receipt=receipt(), **kwargs), "CONFLICT")
        self.assert_blocked(review(rendered(), receipt=receipt(OTHER)), "CONFLICT")

    def test_render_report_conflicts_with_queue_or_error(self):
        self.assert_blocked(review(rendered(), queue=queue(waiting=[JOB])), "CONFLICT")
        self.assert_blocked(review(rendered(), history={JOB: result(status="error")}), "CONFLICT")

    def test_duplicate_queue_target(self):
        report = review(pending(), receipt=receipt(), queue=queue(running=[JOB], waiting=[JOB]))
        self.assert_blocked(report, "CONFLICT")

    def test_changed_input_mismatch(self):
        state = pending()
        state["identity"]["source_sha256"] = "3" * 64
        with self.assertRaises(RecoveryReviewError):
            review(state, receipt=receipt())
        wrong = receipt()
        wrong["identity"]["workflow_sha256"] = "4" * 64
        with self.assertRaises(RecoveryReviewError):
            review(pending(), receipt=wrong)

    def test_malformed_evidence_is_never_success(self):
        for kwargs in ({"queue": {"queue_running": []}},
                       {"queue": {"queue_running": [[1]], "queue_pending": []}},
                       {"queue": queue(running=["not-a-uuid"])},
                       {"history": {JOB: {"status": {"status_str": "success", "completed": True}}}},
                       {"history": {JOB: result(completed=1)}},
                       {"saved": {"prompt": [1, JOB], "status": {}}},
                       {"history": {JOB: None}}):
            with self.subTest(kwargs=kwargs), self.assertRaises(RecoveryReviewError):
                review(pending(), receipt=receipt(), **kwargs)

    def test_invalid_checkpoint_or_receipt(self):
        for state in ({"identity": IDENTITY, "status": "DONE"},
                      dict(pending(), report={}), dict(rendered(), report={"prompt_id": JOB})):
            with self.subTest(state=state), self.assertRaises(RecoveryReviewError):
                review(state)
        for job in ("", JOB.upper().replace("1", "A"),
                    "00000000-0000-0000-0000-000000000000", 123):
            with self.subTest(job=job), self.assertRaises(RecoveryReviewError):
                review(pending(), receipt=receipt(job))

    def test_bounded_utf8_unique_json_and_no_error_echo(self):
        for raw in (b"", b" " * (MAX_SNAPSHOT_BYTES + 1), b"\xff", b"{",
                    b"[" * 3000, b'{"a":1,"a":2}', b'{"a":{"b":1,"b":2}}',
                    b'{"secret":NaN}', b'{"secret":1e999}', b"[]"):
            with self.subTest(raw=raw[:20]), self.assertRaises(RecoveryReviewError) as caught:
                review_recovery(workflow_sha256=WORKFLOW, source_sha256=SOURCE, checkpoint=raw)
            self.assertNotIn("secret", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
