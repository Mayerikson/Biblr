"""Compose existing offline service and inference declarations, not a runtime gate.

A separately pinned correlation declaration binds exact captured bytes and
distinct service-attempt, instance and receipt identifiers. This only checks
consistency of claims; no authentication, chronology, execution or artifact
inspection is implied. Every outcome retains the operational prohibitions.
"""
from __future__ import annotations

import hashlib

from .inference_contract import ContractReviewError, review_inference_contract
from .recovery_review import RecoveryReviewError, _job_id
from .service_review import ServiceReviewError, review_service_contract
from .storage_review import StorageReviewError, _optional_integer, _parse, _sha

PROFILE = "oi-composition-review-v1"
_CONSISTENT = "DECLARED_CONSISTENT"
_INCOMPLETE = "DECLARED_INCOMPLETE"
_CONFLICT = "DECLARED_CONFLICT"
_BINDING_FIELDS = {
    "profile", "workflow_sha256", "source_sha256", "service_plan_sha256",
    "request_sha256", "attempt_id", "instance_id", "prompt_id",
    "reported_free_bytes", "declared_budget_bytes", "snapshot_sha256",
}
_SNAPSHOTS = {
    "acquisition_plan", "observations", "start", "readiness", "cleanup",
    "checkpoint", "receipt", "history", "queue", "saved", "before", "after",
}
_REQUIRED = _SNAPSHOTS - {"history", "saved"}


def _required_digest(value):
    if _sha(value) is None:
        raise StorageReviewError("Expected digest")
    return value


def _digest(raw):
    return None if raw is None else hashlib.sha256(raw).hexdigest()


def review_composition(*, workflow, service_plan, expected_service_plan_sha256,
                       request, expected_request_sha256, acquisition_plan,
                       binding=None, expected_binding_sha256=None, start=None,
                       readiness=None, cleanup=None, observations=None,
                       reported_free_bytes=None, declared_budget_bytes=None,
                       checkpoint=None, receipt=None, history=None, queue=None,
                       saved=None, before=None, after=None):
    """Review one declared service and inference pair with explicit linkage.

    The binding is a bounded JSON object with PROFILE, graph/source, service
    plan and request digests, three separately named IDs, capacity claims and
    a snapshot_sha256 mapping with exactly the declared evidence keys.
    A null digest denotes absent evidence, never proof of absence in reality.
    The caller supplies the expected binding digest from its review context;
    it is not computed here to authorize an unpinned declaration. No caller-
    supplied precomputed review results are accepted.
    """
    report = {
        "profile": PROFILE,
        "service_status": "NOT_EVALUATED",
        "inference_status": "NOT_EVALUATED",
        "binding_status": "NOT_ESTABLISHED",
        "execution_eligible": False, "reuse_eligible": False,
        "retry_eligible": False, "download_allowed": False,
        "start_allowed": False, "terminate_allowed": False,
        "g0_eligible": False,
        "runtime_status": "NOT_ASSESSED", "rights_status": "NOT_ASSESSED",
        "actual_integrity": "NOT_ASSESSED", "actual_cleanup": "NOT_ASSESSED",
        "media_quality": "NOT_ASSESSED", "quota_status": "NOT_ASSESSED",
        "actual_schema": "NOT_ASSESSED", "model_availability": "NOT_ASSESSED",
        "artifact_status": "NOT_ASSESSED",
        "chronology_status": "NOT_ASSESSED", "provenance_status": "NOT_ASSESSED",
    }

    def conclude(status, reason, binding_status=None):
        result = dict(report, status=status, reason=reason)
        if binding_status is not None:
            result["binding_status"] = binding_status
        return result

    if any(value is None for value in (workflow, service_plan,
            expected_service_plan_sha256, request, expected_request_sha256,
            acquisition_plan)):
        return conclude(_INCOMPLETE, "REQUIRED_INPUT_MISSING")

    try:
        service = review_service_contract(
            service_plan, expected_plan_sha256=expected_service_plan_sha256,
            workflow=workflow, start=start, readiness=readiness, cleanup=cleanup)
        report["service_status"] = service["status"]
        inference = review_inference_contract(
            request, expected_request_sha256=expected_request_sha256,
            plan=acquisition_plan, observations=observations,
            reported_free_bytes=reported_free_bytes, declared_budget_bytes=declared_budget_bytes,
            checkpoint=checkpoint, receipt=receipt, history=history, queue=queue,
            saved=saved, before=before, after=after)
        report["inference_status"] = inference["status"]

        spec, _ = _parse(service_plan)
        req, request_sha = _parse(request)
        if req["workflow_sha256"] != service["workflow_sha256"]:
            return conclude(_CONFLICT, "WORKFLOW_MISMATCH", "CONFLICT")
        if _CONFLICT in (service["status"], inference["status"]):
            return conclude(_CONFLICT, "COMPONENT_CONFLICT", "CONFLICT")
        if binding is None or expected_binding_sha256 is None:
            return conclude(_INCOMPLETE, "PINNED_BINDING_MISSING")

        link, link_sha = _parse(binding)
        if (link_sha != _required_digest(expected_binding_sha256)
                or set(link) != _BINDING_FIELDS or link["profile"] != PROFILE):
            return conclude(_CONFLICT, "INVALID_BINDING", "CONFLICT")

        fixed = {"workflow_sha256": service["workflow_sha256"],
                 "source_sha256": req["source_sha256"],
                 "service_plan_sha256": service["plan_sha256"],
                 "request_sha256": request_sha}
        if any(_required_digest(link[key]) != value for key, value in fixed.items()):
            return conclude(_CONFLICT, "BOUND_IDENTITY_MISMATCH", "CONFLICT")

        attempt = _job_id(link["attempt_id"])
        instance = _job_id(link["instance_id"])
        prompt = _job_id(link["prompt_id"])
        if attempt != spec["attempt_id"]:
            return conclude(_CONFLICT, "ATTEMPT_MISMATCH", "CONFLICT")
        for raw in (start, readiness, cleanup):
            if raw is not None and _parse(raw)[0]["instance_id"] != instance:
                return conclude(_CONFLICT, "INSTANCE_MISMATCH", "CONFLICT")
        if receipt is not None and _parse(receipt)[0]["prompt_id"] != prompt:
            return conclude(_CONFLICT, "RECEIPT_MISMATCH", "CONFLICT")
        if (_optional_integer(link["reported_free_bytes"]) != reported_free_bytes
                or _optional_integer(link["declared_budget_bytes"]) != declared_budget_bytes):
            return conclude(_CONFLICT, "CAPACITY_BINDING_MISMATCH", "CONFLICT")

        evidence = dict(acquisition_plan=acquisition_plan, observations=observations,
                        start=start, readiness=readiness, cleanup=cleanup,
                        checkpoint=checkpoint, receipt=receipt, history=history,
                        queue=queue, saved=saved, before=before, after=after)
        claims = link["snapshot_sha256"]
        if type(claims) is not dict or set(claims) != _SNAPSHOTS:
            return conclude(_CONFLICT, "INVALID_SNAPSHOT_BINDING", "CONFLICT")
        missing = False
        for key, raw in evidence.items():
            claimed = _sha(claims[key])
            if raw is None:
                missing |= key in _REQUIRED or claimed is not None
            elif claimed != _digest(raw):
                return conclude(_CONFLICT, "SNAPSHOT_DIGEST_MISMATCH", "CONFLICT")
        if history is None and saved is None:
            missing = True
        if missing or service["status"] != _CONSISTENT or inference["status"] != _CONSISTENT:
            return conclude(_INCOMPLETE, "COMPONENT_OR_EVIDENCE_INCOMPLETE", "INCOMPLETE")
        return conclude(_CONSISTENT, "LINKED_DECLARATIONS_ONLY", _CONSISTENT)
    except (ContractReviewError, ServiceReviewError, RecoveryReviewError, StorageReviewError):
        # Malformed and mismatched declarations fail closed without echoing identifiers.
        return conclude(_CONFLICT, "INVALID_COMPONENT_OR_BINDING", "CONFLICT")
