"""Offline review of declared OI storage and model metadata, not an acquisition gate.

No filesystem, provider, download, hashing of weights, or runtime access. Input
SHA-256 values are claims; even a matching claim cannot prove file integrity.
"""
from __future__ import annotations

import hashlib
import json
import math
import re

GIB = 2**30
WAN_RESERVE_BYTES = 8 * GIB
MAX_BYTES = 2**63 - 1
MAX_SNAPSHOT_BYTES = 1024 * 1024
MAX_RECORDS = 4096
_HASH = re.compile(r"[0-9a-f]{64}")
_COMPONENT = re.compile(r"[A-Za-z0-9_.-]{1,255}")
_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {
    f"{prefix}{n}" for prefix in ("COM", "LPT") for n in range(1, 10)
}


class StorageReviewError(ValueError):
    """Invalid evidence; never includes raw input in its message."""


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise StorageReviewError("Duplicate metadata field")
        result[key] = value
    return result


def _reject_constant(_value):
    raise StorageReviewError("Nonfinite metadata number")


def _finite_float(value):
    result = float(value)
    if not math.isfinite(result):
        raise StorageReviewError("Nonfinite metadata number")
    return result


def _parse(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_SNAPSHOT_BYTES:
        raise StorageReviewError("Expected bounded metadata bytes")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields,
                          parse_constant=_reject_constant, parse_float=_finite_float)
    except (ValueError, RecursionError):
        raise StorageReviewError("Invalid metadata JSON") from None
    if type(data) is not dict:
        raise StorageReviewError("Expected metadata object")
    return data, hashlib.sha256(raw).hexdigest()


def _integer(value, *, positive=False):
    if type(value) is not int or not int(positive) <= value <= MAX_BYTES:
        raise StorageReviewError("Invalid byte count or identifier")
    return value


def _optional_integer(value):
    return None if value is None else _integer(value)


def _sum(values):
    return _integer(sum(values))


def _path(value):
    if type(value) is not str or not 0 < len(value) <= 1024:
        raise StorageReviewError("Invalid relative metadata path")
    parts = value.split("/")
    if any(not _COMPONENT.fullmatch(p) or p in (".", "..") or p.endswith(".")
           or p.split(".")[0].upper() in _RESERVED for p in parts):
        raise StorageReviewError("Invalid relative metadata path")
    return value


def _insert(records, path, value):
    key = path.casefold()
    if key in records:
        raise StorageReviewError("Duplicate metadata path")
    records[key] = (path, value)


def _no_prefix_conflicts(records):
    for key in records:
        parts = key.split("/")
        if any("/".join(parts[:i]) in records for i in range(1, len(parts))):
            raise StorageReviewError("Conflicting file paths")


def _record_list(data, key):
    records = data.get(key)
    if (type(records) is not list or len(records) > MAX_RECORDS
            or any(type(row) is not dict for row in records)):
        raise StorageReviewError("Invalid metadata records")
    return records


def _sha(value):
    if value is not None and (type(value) is not str or not _HASH.fullmatch(value)):
        raise StorageReviewError("Invalid SHA-256 claim")
    return value


def _guards():
    return {"download_allowed": False, "execution_eligible": False,
            "rights_status": "NOT_ASSESSED", "quota_status": "NOT_ASSESSED",
            "memory_status": "NOT_ASSESSED", "actual_integrity": "NOT_ASSESSED"}


def _manifest(raw):
    data, digest = _parse(raw)
    if ("files" in data) == ("models" in data):
        raise StorageReviewError("Expected one inventory format")
    wan = "files" in data
    models, sources = {}, {}
    for row in _record_list(data, "files" if wan else "models"):
        if "sha256" not in row:
            raise StorageReviewError("Missing expected SHA-256 field")
        path = _path(row.get("target" if wan else "path"))
        if wan:
            _insert(sources, _path(row.get("path")), None)
            size = _integer(row.get("bytes"), positive=True)
        else:
            size = (_integer(row["bytes"], positive=True)
                    if row.get("bytes") is not None else None)
        _insert(models, path, (size, _sha(row["sha256"])))
    if not models:
        raise StorageReviewError("Empty model inventory")
    _no_prefix_conflicts(models)
    _no_prefix_conflicts(sources)
    sizes = [value[0] for _, value in models.values()]
    known_total = _sum(s for s in sizes if s is not None)
    total = None if None in sizes else known_total
    if "total_bytes" in data and (total is None or _integer(data["total_bytes"]) != total):
        raise StorageReviewError("Inconsistent inventory byte total")
    return models, digest, total, wan


def review_capacity(inventory, *, reported_free_bytes=None, declared_budget_bytes=None):
    """Compare Wan full inventory + fixed reserve to *remaining* declared limits.

    Missing values remain UNKNOWN. No account quota, disk or memory measurement.
    Existing files do not reduce the conservative full-inventory requirement.
    """
    _, digest, weights, wan = _manifest(inventory)
    if not wan:
        raise StorageReviewError("Capacity requires Wan byte inventory")
    required = _sum((weights, WAN_RESERVE_BYTES))
    free = _optional_integer(reported_free_bytes)
    budget = _optional_integer(declared_budget_bytes)
    if any(value is not None and value < required for value in (free, budget)):
        status = "DECLARED_INSUFFICIENT"
    elif free is None or budget is None:
        status = "UNKNOWN"
    else:
        status = "DECLARED_SUFFICIENT"
    return {**_guards(), "inventory_sha256": digest, "weights_bytes": weights,
            "reserve_bytes": WAN_RESERVE_BYTES, "required_bytes": required,
            "reported_free_bytes": free, "declared_budget_bytes": budget,
            "capacity_status": status}


def review_models(inventory, *, observations=None):
    """Reconcile supplied size/hash claims, without claiming verified artifacts.

    Observations: {"files": [{"path": ..., "bytes": int|null, "sha256": str|null}]}.
    Absent observations are NOT_REPORTED; unlisted paths reject the whole review.
    Historical URLs, license strings and download flags confer no authority.
    """
    models, digest, total, _ = _manifest(inventory)
    observed = {}
    observation_digest = None
    if observations is not None:
        data, observation_digest = _parse(observations)
        if set(data) != {"files"}:
            raise StorageReviewError("Unexpected observation fields")
        for row in _record_list(data, "files"):
            if set(row) != {"path", "bytes", "sha256"}:
                raise StorageReviewError("Unexpected observation record")
            path = _path(row["path"])
            if path.casefold() not in models or models[path.casefold()][0] != path:
                raise StorageReviewError("Observation outside inventory")
            _insert(observed, path, (_optional_integer(row["bytes"]), _sha(row["sha256"])))
    counts = dict.fromkeys(("DECLARED_MATCH", "MISMATCH", "UNVERIFIED", "NOT_REPORTED"), 0)
    for key, (_, (size, expected_sha)) in models.items():
        if key not in observed:
            status = "NOT_REPORTED"
        else:
            _, (reported_size, reported_sha) = observed[key]
            size_conflict = (size is not None and reported_size is not None
                             and size != reported_size)
            hash_conflict = (expected_sha is not None and reported_sha is not None
                             and expected_sha != reported_sha)
            if reported_size == 0 or size_conflict or hash_conflict:
                status = "MISMATCH"
            elif (expected_sha is None or reported_sha is None or reported_size is None
                  or size is None):
                status = "UNVERIFIED"
            else:
                status = "DECLARED_MATCH"
        counts[status] += 1
    return {**_guards(), "inventory_sha256": digest, "observations_sha256": observation_digest,
            "declared_total_bytes": total, "model_count": len(models), "counts": counts}


def review_scratch(snapshot, *, declared_budget_bytes=None):
    """Estimate logical bytes from a declared snapshot, deduplicating hardlinks.

    Caller declares completeness; this review cannot establish it. Reject nonregular
    records and inconsistent hardlink sizes, never silently omit them.
    """
    data, digest = _parse(snapshot)
    if set(data) != {"complete", "files"} or type(data["complete"]) is not bool:
        raise StorageReviewError("Expected declared scratch completeness")
    paths, inodes = {}, {}
    for row in _record_list(data, "files"):
        if (set(row) != {"path", "kind", "device", "inode", "bytes"}
                or row["kind"] != "regular"):
            raise StorageReviewError("Unsupported scratch record")
        size = _integer(row["bytes"])
        identity = (_integer(row["device"]), _integer(row["inode"], positive=True))
        _insert(paths, _path(row["path"]), None)
        if identity in inodes and inodes[identity] != size:
            raise StorageReviewError("Inconsistent hardlink size")
        inodes[identity] = size
    _no_prefix_conflicts(paths)
    used = _sum(inodes.values())
    budget = _optional_integer(declared_budget_bytes)
    if budget is not None and used > budget:
        status = "DECLARED_EXCEEDED"
    elif budget is None or not data["complete"]:
        status = "UNKNOWN"
    else:
        status = "DECLARED_WITHIN"
    return {**_guards(), "snapshot_sha256": digest, "declared_complete": data["complete"],
            "logical_bytes": used, "record_count": len(paths), "unique_inode_count": len(inodes),
            "declared_budget_bytes": budget, "budget_status": status}
