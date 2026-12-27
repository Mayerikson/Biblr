"""Read-only review of synthetic/captured acquisition and inference declarations.

This is not a downloader, preflight, executor, or authorization mechanism.
The caller supplies exact input digests; claims are never artifact evidence.
"""
from __future__ import annotations

import json
import re

from .recovery_review import RecoveryReviewError, _job_id, review_recovery
from .storage_review import (
    StorageReviewError, _insert, _integer, _no_prefix_conflicts, _parse,
    _path, _record_list, _sha, review_capacity, review_models,
)

_SOURCE_ID = re.compile(r"[a-z][a-z0-9_-]{0,63}")
_REVISION = re.compile(r"[0-9a-f]{40}")


class ContractReviewError(ValueError):
    """Invalid or unbound declaration, without raw metadata in the error."""


def _encode(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _shape(data, keys):
    if type(data) is not dict or set(data) != keys:
        raise ContractReviewError("Unexpected declaration fields")


def _required_sha(value):
    if _sha(value) is None:
        raise ContractReviewError("Missing digest")
    return value


def _bound(raw, expected_sha256):
    data, digest = _parse(raw)
    if _required_sha(expected_sha256) != digest:
        raise ContractReviewError("Declaration digest mismatch")
    return data, digest


def _source(value):
    if type(value) is not str or not _SOURCE_ID.fullmatch(value):
        raise ContractReviewError("Invalid opaque source identifier")
    return value


def _revision(value):
    if type(value) is not str or not _REVISION.fullmatch(value):
        raise ContractReviewError("Expected pinned revision")
    return value


def _guards():
    return {"download_allowed": False, "execution_eligible": False,
            "reuse_eligible": False, "retry_eligible": False,
            "rights_status": "NOT_ASSESSED", "runtime_status": "NOT_ASSESSED",
            "quota_status": "NOT_ASSESSED", "actual_integrity": "NOT_ASSESSED",
            "media_quality": "NOT_ASSESSED"}


def review_acquisition_contract(plan, *, expected_plan_sha256, observations=None,
                                reported_free_bytes=None, declared_budget_bytes=None):
    """Review a normalized dry-run plan, revision claims and remaining capacity.

    Each file declares an opaque source ID, pinned revision, source_path, target,
    bytes and SHA-256. Observations bind the exact plan and claim source/revision,
    target, bytes and SHA-256. No URLs, tokens, real artifact access or acquisition.
    """
    try:
        data, digest = _bound(plan, expected_plan_sha256)
        _shape(data, {"mode", "files"})
        if data["mode"] != "DRY_RUN":
            raise ContractReviewError("Only dry-run declarations are reviewed")
        records = {}
        normalized = []
        for row in _record_list(data, "files"):
            _shape(row, {"source_id", "revision", "source_path", "target", "bytes", "sha256"})
            source = _source(row["source_id"])
            rev = _revision(row["revision"])
            target = _path(row["target"])
            path = _path(row["source_path"])
            size = _integer(row["bytes"], positive=True)
            sha = _required_sha(row["sha256"])
            _insert(records, target, (source, rev))
            normalized.append({"path": _path(f"{source}/{rev}/{path}"),
                               "target": target, "bytes": size, "sha256": sha})
        # Reuse the storage review's strict normalized inventory/capacity contract.
        inventory = _encode({"files": normalized})
        capacity = review_capacity(inventory, reported_free_bytes=reported_free_bytes,
                                   declared_budget_bytes=declared_budget_bytes)
        claims = None
        observation_sha256 = None
        source_conflicts = 0
        if observations is not None:
            observed, observation_sha256 = _parse(observations)
            _shape(observed, {"plan_sha256", "files"})
            if _required_sha(observed["plan_sha256"]) != digest:
                raise ContractReviewError("Observations are not bound to this plan")
            claims = []
            for row in _record_list(observed, "files"):
                _shape(row, {"target", "source_id", "revision", "bytes", "sha256"})
                target = _path(row["target"])
                source_rev = (_source(row["source_id"]), _revision(row["revision"]))
                if target.casefold() not in records or records[target.casefold()][0] != target:
                    raise ContractReviewError("Observation outside plan")
                if records[target.casefold()][1] != source_rev:
                    source_conflicts += 1
                claims.append({"path": target, "bytes": row["bytes"], "sha256": row["sha256"]})
        models = review_models(inventory, observations=None if claims is None
                               else _encode({"files": claims}))
        counts = models["counts"]
        capacity_status = capacity["capacity_status"]
        if source_conflicts or counts["MISMATCH"] or capacity_status == "DECLARED_INSUFFICIENT":
            status = "DECLARED_CONFLICT"
        elif counts["UNVERIFIED"] or counts["NOT_REPORTED"] or capacity_status == "UNKNOWN":
            status = "DECLARED_INCOMPLETE"
        else:
            status = "DECLARED_CONSISTENT"
        return {**_guards(), "status": status, "plan_sha256": digest,
                "observations_sha256": observation_sha256, "counts": counts,
                "source_conflicts": source_conflicts, "capacity_status": capacity_status,
                "required_bytes": capacity["required_bytes"]}
    except StorageReviewError:
        raise ContractReviewError("Invalid acquisition metadata") from None


def _output_snapshot(raw, request_sha256, *, after):
    if raw is None:
        return None, None
    data, digest = _parse(raw)
    keys = {"request_sha256", "complete", "files"}
    if after:
        keys.add("prompt_id")
    _shape(data, keys)
    if _required_sha(data["request_sha256"]) != request_sha256 or type(data["complete"]) is not bool:
        raise ContractReviewError("Unbound or invalid output snapshot")
    files = {}
    for row in _record_list(data, "files"):
        _shape(row, {"path", "kind", "bytes", "sha256"})
        if row["kind"] != "regular":
            raise ContractReviewError("Only regular-file declarations are reviewed")
        path = _path(row["path"])
        _insert(files, path, (_integer(row["bytes"]), _sha(row["sha256"])))
    _no_prefix_conflicts(files)
    return (data["complete"], files, _job_id(data["prompt_id"]) if after else None), digest


def review_inference_contract(request, *, expected_request_sha256, plan, observations=None,
                              reported_free_bytes=None, declared_budget_bytes=None,
                              checkpoint=None, receipt=None, history=None, queue=None, saved=None,
                              before=None, after=None):
    """Review one declared inference attempt with a pinned request and dry-run plan.

    Input hashes and metadata are caller-supplied declarations, not trusted proofs.
    Reuses recovery reconciliation rather than implementing submission or polling.
    Before/after are declared full output-directory snapshots; after must also
    bind a canonical prompt ID to the receipt. No files or service are accessed.
    """
    try:
        data, digest = _bound(request, expected_request_sha256)
        _shape(data, {"plan_sha256", "workflow_sha256", "source_sha256",
                      "timeout_seconds", "expected_output"})
        for key in ("plan_sha256", "workflow_sha256", "source_sha256"):
            _required_sha(data[key])
        deadline = _integer(data["timeout_seconds"], positive=True)
        if deadline > 1800:
            raise ContractReviewError("Invalid declared deadline")
        expected_output = _path(data["expected_output"])
        if not expected_output.endswith(".mp4"):
            raise ContractReviewError("Expected MP4 output declaration")
        acquisition = review_acquisition_contract(
            plan, expected_plan_sha256=data["plan_sha256"], observations=observations,
            reported_free_bytes=reported_free_bytes, declared_budget_bytes=declared_budget_bytes,
        )
        recovery = review_recovery(
            workflow_sha256=data["workflow_sha256"], source_sha256=data["source_sha256"],
            checkpoint=checkpoint, receipt=receipt, history=history, queue=queue, saved=saved,
        )
        prior, prior_sha = _output_snapshot(before, digest, after=False)
        final, final_sha = _output_snapshot(after, digest, after=True)
        receipt_id = None
        if receipt is not None:
            receipt_data, _ = _parse(receipt)
            receipt_id = _job_id(receipt_data["prompt_id"])
        recovery_status = recovery["status"]
        output_status = "UNKNOWN"
        if prior is not None and prior[1]:
            output_status = "DECLARED_CONFLICT"
        elif final is not None:
            complete, files, job = final
            if (receipt_id is not None and job != receipt_id) or len(files) > 1:
                output_status = "DECLARED_CONFLICT"
            elif files:
                path, file_metadata = next(iter(files.values()))
                size, sha = file_metadata
                if path != expected_output or size == 0:
                    output_status = "DECLARED_CONFLICT"
                elif (prior is not None and prior[0] and complete and
                      receipt_id is not None and sha is not None):
                    output_status = "DECLARED_CONSISTENT"
            elif complete and recovery_status == "SUCCESS_REPORTED":
                output_status = "DECLARED_CONFLICT"
        if (acquisition["status"] == "DECLARED_CONFLICT" or
                recovery_status in ("CONFLICT", "ERROR_REPORTED") or
                output_status == "DECLARED_CONFLICT"):
            status = "DECLARED_CONFLICT"
        elif (acquisition["status"] == "DECLARED_CONSISTENT" and
              recovery_status == "SUCCESS_REPORTED" and
              output_status == "DECLARED_CONSISTENT"):
            status = "DECLARED_CONSISTENT"
        else:
            status = "DECLARED_INCOMPLETE"
        return {**_guards(), "status": status, "request_sha256": digest,
                "acquisition_status": acquisition["status"], "recovery_status": recovery_status,
                "output_status": output_status, "before_sha256": prior_sha,
                "after_sha256": final_sha}
    except (StorageReviewError, RecoveryReviewError):
        raise ContractReviewError("Invalid inference metadata") from None
