"""Offline reconciliation of declared service lifecycle and catalog evidence.

No launch, probe, network, process control, or automatic operational authorization.
A normalized catalog is a claim of port names and output counts, not a live schema.
"""
from __future__ import annotations

import json
import re

from .recovery_review import RecoveryReviewError, _job_id
from .storage_review import StorageReviewError, _integer, _parse, _sha
from .workflow_review import WorkflowReviewError, review_wan_candidate

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,127}")
MAX_CLASSES = 512
MAX_PORTS = 256


class ServiceReviewError(ValueError):
    """Invalid or unbound evidence; does not echo raw metadata."""


def _shape(data, keys):
    if type(data) is not dict or set(data) != keys:
        raise ServiceReviewError("Unexpected service declaration fields")


def _digest(value):
    if _sha(value) is None:
        raise ServiceReviewError("Expected digest")
    return value


def _name(value):
    if type(value) is not str or not _NAME.fullmatch(value):
        raise ServiceReviewError("Invalid catalog identifier")
    return value


def _required_catalog(graph):
    """Derive requirements only from an already validated closed-profile graph."""
    requirements = {}
    for node in graph.values():
        kind = node["class_type"]
        ports, slots = requirements.setdefault(kind, (set(), 0))
        ports.update(node["inputs"])
    for node in graph.values():
        for value in node["inputs"].values():
            if type(value) is list:  # closed profile guarantees a valid link
                parent = graph[value[0]]["class_type"]
                ports, slots = requirements[parent]
                requirements[parent] = (ports, max(slots, value[1] + 1))
    return requirements


def _catalog(value, required):
    if type(value) is not dict or len(value) > MAX_CLASSES:
        raise ServiceReviewError("Invalid normalized catalog")
    normalized = {}
    for kind, row in value.items():
        _name(kind)
        _shape(row, {"inputs", "output_slots"})
        ports = row["inputs"]
        if type(ports) is not list or len(ports) > MAX_PORTS:
            raise ServiceReviewError("Invalid catalog inputs")
        unique = {_name(port) for port in ports}
        if len(unique) != len(ports):
            raise ServiceReviewError("Duplicate catalog input")
        slots = _integer(row["output_slots"])
        if slots > MAX_PORTS:
            raise ServiceReviewError("Invalid catalog output count")
        normalized[kind] = (unique, slots)
    missing_classes = set(required) - set(normalized)
    missing_ports = 0
    insufficient_slots = 0
    for kind in set(required) & set(normalized):
        inputs, slots = normalized[kind]
        expected_inputs, expected_slots = required[kind]
        missing_ports += len(expected_inputs - inputs)
        insufficient_slots += int(slots < expected_slots)
    status = "DECLARED_GAPS" if missing_classes or missing_ports or insufficient_slots else "DECLARED_MATCH"
    return status, len(missing_classes), missing_ports, insufficient_slots


def _snapshot(raw, plan_sha256, attempt_id, *, kind):
    if raw is None:
        return None, None
    data, sha = _parse(raw)
    keys = {"plan_sha256", "attempt_id", "instance_id", "state"}
    if kind == "readiness":
        keys |= {"elapsed_seconds", "catalog"}
    elif kind == "cleanup":
        keys.add("exit_code")
    _shape(data, keys)
    if _digest(data["plan_sha256"]) != plan_sha256 or _job_id(data["attempt_id"]) != attempt_id:
        raise ServiceReviewError("Snapshot is not bound to this declared attempt")
    _job_id(data["instance_id"])
    states = {
        "start": ("STARTED_REPORTED", "EXITED_REPORTED"),
        "readiness": ("READY_REPORTED", "TIMEOUT_REPORTED"),
        "cleanup": ("EXITED_REPORTED", "RUNNING_REPORTED", "UNKNOWN"),
    }
    if data["state"] not in states[kind]:
        raise ServiceReviewError("Unrecognized declared lifecycle state")
    if kind == "readiness":
        _integer(data["elapsed_seconds"])
        if data["state"] == "TIMEOUT_REPORTED" and data["catalog"] is not None:
            raise ServiceReviewError("Timeout must not carry a ready catalog")
    if kind == "cleanup":
        exit_code = data["exit_code"]
        if exit_code is not None and (type(exit_code) is not int or not -2**31 <= exit_code < 2**31):
            raise ServiceReviewError("Invalid declared exit code")
        if data["state"] != "EXITED_REPORTED" and exit_code is not None:
            raise ServiceReviewError("Exit code contradicts declared state")
    return data, sha


def review_service_contract(plan, *, expected_plan_sha256, workflow,
                            start=None, readiness=None, cleanup=None):
    """Review one declared service attempt and a closed-profile graph.

    The plan names a graph by its exact digest, a canonical attempt ID and a
    bounded readiness deadline. Snapshots bind plan/attempt/instance, and the
    catalog describes only names/counts. Even a consistent report is not proof
    of listener identity, health, runtime compatibility or cleanup.
    """
    try:
        spec, digest = _parse(plan)
        if _digest(expected_plan_sha256) != digest:
            raise ServiceReviewError("Plan digest mismatch")
        _shape(spec, {"mode", "workflow_sha256", "attempt_id", "timeout_seconds"})
        if spec["mode"] != "OFFLINE_REVIEW":
            raise ServiceReviewError("Only offline review plans are accepted")
        attempt = _job_id(spec["attempt_id"])
        timeout = _integer(spec["timeout_seconds"], positive=True)
        if timeout > 300:
            raise ServiceReviewError("Invalid declared readiness deadline")
        graph_report = review_wan_candidate(workflow)
        if _digest(spec["workflow_sha256"]) != graph_report["graph_sha256"]:
            raise ServiceReviewError("Graph is not bound to this plan")
        required = _required_catalog(json.loads(workflow))
        started, start_sha = _snapshot(start, digest, attempt, kind="start")
        ready, ready_sha = _snapshot(readiness, digest, attempt, kind="readiness")
        stopped, stop_sha = _snapshot(cleanup, digest, attempt, kind="cleanup")
        instances = {row["instance_id"] for row in (started, ready, stopped) if row is not None}
        catalog_status, missing, ports, slots = "NOT_REPORTED", None, None, None
        if ready is not None and ready["state"] == "READY_REPORTED":
            catalog_status, missing, ports, slots = _catalog(ready["catalog"], required)
        start_status = started["state"] if started is not None else "NOT_REPORTED"
        ready_status = ready["state"] if ready is not None else "NOT_REPORTED"
        cleanup_status = stopped["state"] if stopped is not None else "NOT_REPORTED"
        missed_deadline = ready is not None and ready["elapsed_seconds"] > timeout
        early_exit = start_status == "EXITED_REPORTED"
        conflicting = (len(instances) > 1 or early_exit or missed_deadline
                       or ready_status == "TIMEOUT_REPORTED" or catalog_status == "DECLARED_GAPS"
                       or cleanup_status == "RUNNING_REPORTED")
        if conflicting:
            status = "DECLARED_CONFLICT"
        elif (start_status == "STARTED_REPORTED" and ready_status == "READY_REPORTED"
              and catalog_status == "DECLARED_MATCH" and cleanup_status == "EXITED_REPORTED"
              and stopped["exit_code"] is not None):
            status = "DECLARED_CONSISTENT"
        else:
            status = "DECLARED_INCOMPLETE"
        return {
            "status": status, "plan_sha256": digest, "workflow_sha256": graph_report["graph_sha256"],
            "start_sha256": start_sha, "readiness_sha256": ready_sha, "cleanup_sha256": stop_sha,
            "start_status": start_status, "readiness_status": ready_status,
            "cleanup_status": cleanup_status, "catalog_status": catalog_status,
            "missing_classes": missing, "missing_ports": ports, "insufficient_slot_classes": slots,
            "instance_binding": "CONFLICT" if len(instances) > 1 else
            "DECLARED_CONSISTENT" if len(instances) == 1 and started is not None and ready is not None
            and stopped is not None else "INCOMPLETE",
            "start_allowed": False, "execution_eligible": False, "retry_eligible": False,
            "terminate_allowed": False, "reuse_eligible": False, "runtime_status": "NOT_ASSESSED",
            "actual_cleanup": "NOT_ASSESSED", "actual_schema": "NOT_ASSESSED",
            "rights_status": "NOT_ASSESSED", "model_availability": "NOT_ASSESSED",
            "quota_status": "NOT_ASSESSED",
        }
    except (StorageReviewError, RecoveryReviewError, WorkflowReviewError):
        raise ServiceReviewError("Invalid service metadata") from None
