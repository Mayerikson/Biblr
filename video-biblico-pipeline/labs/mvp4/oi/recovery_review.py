"""Read-only reconciliation of captured OI checkpoint/receipt/queue/history data.

No live service, persistence, filesystem reads or executor. The caller supplies
already captured bytes and expected input hashes from a trusted review context.
Even consistent reports cannot prove completion, output integrity or authority.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from uuid import UUID

PROFILE = "oi-recovery-review-v1"
MAX_SNAPSHOT_BYTES = 1024 * 1024
_SHA256 = re.compile(r"[0-9a-f]{64}")
_IDENTITY_FIELDS = {"workflow_sha256", "source_sha256"}
_TERMINAL = {"SUCCESS_REPORTED", "ERROR_REPORTED"}


class RecoveryReviewError(ValueError):
    """Malformed or mismatched evidence; messages do not echo input data."""


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RecoveryReviewError("Duplicate snapshot field")
        result[key] = value
    return result


def _reject_constant(_value):
    raise RecoveryReviewError("Nonfinite snapshot number")


def _finite_float(value):
    result = float(value)
    if not math.isfinite(result):
        raise RecoveryReviewError("Nonfinite snapshot number")
    return result


def _parse_snapshot(raw):
    if raw is None:
        return None, None
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_SNAPSHOT_BYTES:
        raise RecoveryReviewError("Expected bounded snapshot bytes")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields,
                          parse_constant=_reject_constant, parse_float=_finite_float)
    except (ValueError, RecursionError) as exc:
        if isinstance(exc, RecoveryReviewError):
            raise
        raise RecoveryReviewError("Invalid or excessively nested snapshot JSON") from None
    if type(data) is not dict:
        raise RecoveryReviewError("Expected snapshot object")
    return data, hashlib.sha256(raw).hexdigest()


def _identity(value, expected):
    if type(value) is not dict or set(value) != _IDENTITY_FIELDS:
        raise RecoveryReviewError("Invalid input identity")
    if value != expected:
        raise RecoveryReviewError("Input identity mismatch")


def _job_id(value):
    if type(value) is not str or len(value) != 36:
        raise RecoveryReviewError("Invalid job identifier")
    try:
        parsed = UUID(value)
    except ValueError:
        raise RecoveryReviewError("Invalid job identifier") from None
    if str(parsed) != value or parsed.int == 0:
        raise RecoveryReviewError("Invalid job identifier")
    return value


def _checkpoint(data, expected):
    if data is None:
        return "NOT_CAPTURED", None
    status = data.get("status")
    fields = {"identity", "status"}
    if status == "RENDER_REPORTED":
        fields.add("report")
    if status not in ("SUBMISSION_PENDING", "RENDER_REPORTED") or set(data) != fields:
        raise RecoveryReviewError("Unreviewed checkpoint shape or status")
    _identity(data["identity"], expected)
    if status == "SUBMISSION_PENDING":
        return status, None
    report = data["report"]
    if type(report) is not dict or set(report) != {"prompt_id", "elapsed_seconds", "outputs"}:
        raise RecoveryReviewError("Invalid render report shape")
    duration = report["elapsed_seconds"]
    if (type(duration) not in (int, float) or duration <= 0
            or (type(duration) is float and not math.isfinite(duration))
            or type(report["outputs"]) is not dict):
        raise RecoveryReviewError("Invalid render report metadata")
    return status, _job_id(report["prompt_id"])


def _receipt(data, expected):
    if data is None:
        return None
    if set(data) != {"identity", "prompt_id"}:
        raise RecoveryReviewError("Invalid receipt shape")
    _identity(data["identity"], expected)
    return _job_id(data["prompt_id"])


def _result_status(data, job_id):
    if type(data) is not dict:
        raise RecoveryReviewError("Invalid result object")
    prompt = data.get("prompt")
    if type(prompt) is not list or len(prompt) < 2:
        raise RecoveryReviewError("Missing result job binding")
    if _job_id(prompt[1]) != job_id:
        return "IDENTITY_MISMATCH"
    status = data.get("status")
    if (type(status) is not dict or type(status.get("status_str")) is not str
            or type(status.get("completed")) is not bool):
        raise RecoveryReviewError("Invalid result status")
    if status["status_str"] == "success" and status["completed"] is True:
        return "SUCCESS_REPORTED"
    if status["status_str"] == "error":
        return "ERROR_REPORTED"
    return "INDETERMINATE"


def _history_status(data, job_id):
    if data is None:
        return "NOT_CAPTURED"
    if job_id not in data:
        return "TARGET_NOT_LISTED"
    return _result_status(data[job_id], job_id)


def _queue_status(data, job_id):
    if data is None:
        return "NOT_CAPTURED"
    matches = []
    for key, label in (("queue_running", "RUNNING_REPORTED"),
                       ("queue_pending", "PENDING_REPORTED")):
        rows = data.get(key)
        if type(rows) is not list:
            raise RecoveryReviewError("Incomplete queue snapshot")
        for row in rows:
            if type(row) is not list or len(row) < 2:
                raise RecoveryReviewError("Invalid queue row")
            if _job_id(row[1]) == job_id:
                matches.append(label)
    if len(matches) > 1:
        return "DUPLICATE_TARGET"
    return matches[0] if matches else "TARGET_NOT_LISTED"


def review_recovery(
    *, workflow_sha256: str, source_sha256: str, checkpoint: bytes | None,
    receipt: bytes | None = None, history: bytes | None = None,
    queue: bytes | None = None, saved: bytes | None = None,
) -> dict:
    """Reconcile historical evidence, without granting retry or reuse.

    Optional receipt = {"identity": {two input hashes}, "prompt_id": UUID}.
    It must come from a separately captured trusted receipt, not a guessed job
    or a queue search. This checks declared consistency, not provenance.
    History and queue use OI's historical response shapes, saved is one result.
    None means no capture, never proof of no active job.
    """
    expected = {"workflow_sha256": workflow_sha256, "source_sha256": source_sha256}
    if any(type(value) is not str or _SHA256.fullmatch(value) is None
           for value in expected.values()):
        raise RecoveryReviewError("Expected canonical input hashes")
    data, hashes = {}, {}
    for key, raw in (("checkpoint", checkpoint), ("receipt", receipt),
                     ("history", history), ("queue", queue), ("saved", saved)):
        data[key], hashes[key] = _parse_snapshot(raw)

    checkpoint_status, checkpoint_id = _checkpoint(data["checkpoint"], expected)
    receipt_id = _receipt(data["receipt"], expected)
    report = {
        "profile": PROFILE,
        "snapshot_sha256": hashes,
        "checkpoint_status": checkpoint_status,
        "binding_status": "NOT_ESTABLISHED",
        "history_status": "NOT_EVALUATED",
        "saved_status": "NOT_EVALUATED",
        "queue_status": "NOT_EVALUATED",
        "artifact_status": "NOT_ASSESSED",
        "rights_status": "NOT_ASSESSED",
        "runtime_status": "NOT_ASSESSED",
        "execution_eligible": False,
        "retry_eligible": False,
        "reuse_eligible": False,
    }

    def conclude(status, next_review):
        return dict(report, status=status, next_review=next_review)

    if checkpoint_status == "NOT_CAPTURED":
        return conclude("MISSING_CHECKPOINT", "RECOVER_CHECKPOINT_MANUALLY")
    if checkpoint_id and receipt_id and checkpoint_id != receipt_id:
        report["binding_status"] = "CONFLICT"
        return conclude("CONFLICT", "RECONCILE_MANUALLY")
    job_id = checkpoint_id or receipt_id
    if job_id is None:
        # OI writes SUBMISSION_PENDING before invoking run. A crash here may
        # have submitted a job. Never guess a receipt from a queue or filename.
        return conclude("UNRESOLVED_SUBMISSION", "RECOVER_RECEIPT_MANUALLY")
    report["binding_status"] = "DECLARED_CONSISTENT"
    h = report["history_status"] = _history_status(data["history"], job_id)
    s = report["saved_status"] = (
        "NOT_CAPTURED" if data["saved"] is None else _result_status(data["saved"], job_id)
    )
    q = report["queue_status"] = _queue_status(data["queue"], job_id)
    terminal = {status for status in (h, s) if status in _TERMINAL}
    active = q in {"RUNNING_REPORTED", "PENDING_REPORTED"}
    conflict = (
        "IDENTITY_MISMATCH" in (h, s) or q == "DUPLICATE_TARGET"
        or len(terminal) > 1
        or (active and bool(terminal))
        or (bool(terminal) and "INDETERMINATE" in (h, s))
        or (checkpoint_status == "RENDER_REPORTED"
            and (active or "ERROR_REPORTED" in terminal or "INDETERMINATE" in (h, s)))
    )
    if conflict:
        return conclude("CONFLICT", "RECONCILE_MANUALLY")
    if active:
        return conclude("ACTIVE_REPORTED", "WAIT_AND_RECONCILE")
    if terminal == {"SUCCESS_REPORTED"}:
        return conclude("SUCCESS_REPORTED", "VERIFY_ARTIFACT_AND_RIGHTS")
    if terminal == {"ERROR_REPORTED"}:
        return conclude("ERROR_REPORTED", "REVIEW_FAILURE_MANUALLY")
    if checkpoint_status == "RENDER_REPORTED":
        return conclude("RENDER_REPORTED_UNVERIFIED", "RECOVER_TERMINAL_EVIDENCE")
    return conclude("UNKNOWN", "RECONCILE_MANUALLY")
