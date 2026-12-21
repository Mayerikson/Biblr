"""Read-only local operator diagnostics and receipt verification.

No network, State creation, source promotion, or approval issuance. A passing
local check is neither egress permission nor proof that a transport was live.
"""
from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

from . import crossref_bibliography, wikimedia_observations
from .registry_reporting import _pairs, _reject_constant
from .source_pilot import CROSSREF, MAX_FIXTURE_BYTES, WIKI, build_plan
from .source_pilot_preflight import MAX_OPERATOR_SPACING_SECONDS, SOURCES, prepare
from .source_pilot_quota import SHA, QuotaDenied, _digest
from .source_pilot_run import (
    ARTIFACT_DIRECTORY, read_review, require_credential_free_egress,
    validate_operator_review,
)

MAX_REPORT_BYTES = 64 * 1024
MAX_EVIDENCE_BYTES = 512 * 1024


def _hash(value: object) -> bool:
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def _ledger_timestamp(value: object) -> datetime:
    """Require the same explicit UTC representation used by the writer."""
    if not isinstance(value, str):
        raise ValueError("missing ledger timestamp")
    stamp = datetime.fromisoformat(value)
    if stamp.utcoffset() != timedelta(0):
        raise ValueError("ledger timestamp must be UTC-aware")
    return stamp


def _read(path: Path, limit: int) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing or unsafe local evidence file")
    with path.open("rb") as stream:
        payload = stream.read(limit + 1)
    if not 0 < len(payload) <= limit:
        raise ValueError("invalid or oversized local evidence file")
    return payload


def _json(path: Path, limit: int):
    try:
        return json.loads(_read(path, limit).decode("utf-8"),
                          object_pairs_hook=_pairs, parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid local evidence JSON") from exc


def _ledger(db_path: Path) -> tuple[list[dict], list[dict]]:
    """Use the configured existing SQLite in mode=ro; never instantiate State."""
    if db_path.is_symlink() or not db_path.is_file():
        raise ValueError("canonical State is absent or unsafe")
    uri = db_path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=2)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only = ON")
        # One consistent read transaction, including a concurrent reservation.
        conn.execute("BEGIN")
        names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"episodes", "events"} <= names:
            raise ValueError("not a recognized Biblr State")
        pilot = {"source_pilot_round", "source_pilot_attempts", "source_pilot_outcomes"}
        if not (names & pilot):
            return [], []
        if not {"source_pilot_attempts", "source_pilot_outcomes"} <= names:
            raise ValueError("incomplete pilot schema")
        rounds = ([dict(row) for row in conn.execute(
            "SELECT singleton, plan_sha256, review_sha256, started_at "
            "FROM source_pilot_round LIMIT 2")] if "source_pilot_round" in names else [])
        attempts = [dict(row) for row in conn.execute("""
            SELECT a.id, a.plan_sha256, a.source_id, a.request_sha256,
                   a.evidence_sha256, a.reserved_at, a.min_spacing_seconds,
                   a.source_attempt_limit, o.result, o.finished_at
            FROM source_pilot_attempts a
            LEFT JOIN source_pilot_outcomes o ON o.attempt_id=a.id
            ORDER BY a.id LIMIT 5
        """)]
        if conn.execute("""
            SELECT 1 FROM source_pilot_outcomes o
            LEFT JOIN source_pilot_attempts a ON a.id=o.attempt_id
            WHERE a.id IS NULL LIMIT 1
        """).fetchone():
            raise ValueError("orphaned pilot outcome")
        if len(rounds) > 1 or len(attempts) > 4:
            raise ValueError("pilot ledger exceeds expected one-shot bounds")
        return rounds, attempts


def _ledger_fingerprint_rows(rounds: list[dict], attempts: list[dict]) -> dict:
    """Digest an already captured consistent read transaction."""
    if len(rounds) != 1 or rounds[0]["singleton"] != 1:
        raise ValueError("expected an existing consumed round")
    return {
        "sha256": hashlib.sha256(json.dumps(
            {"schema_version": 1, "kind": "pilot-ledger", "rounds": rounds, "attempts": attempts},
            sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest(),
        "rounds": len(rounds),
        "attempts": len(attempts),
        "unsettled": sum(row["result"] is None for row in attempts),
    }


def ledger_fingerprint(db_path: Path) -> dict:
    """Fingerprint the one-shot ledger, not the entire database or its validity."""
    return _ledger_fingerprint_rows(*_ledger(db_path))


def _check_fingerprint(expected: str, actual: str) -> None:
    if not isinstance(expected, str) or not SHA.fullmatch(expected) or expected != actual:
        raise ValueError("missing or mismatched independent recovery fingerprint")


def verify_ledger_fingerprint(db_path: Path, expected: str) -> dict:
    """Compare against a trusted latest fingerprint kept outside this backup."""
    report = ledger_fingerprint(db_path)
    _check_fingerprint(expected, report["sha256"])
    return report


def inspect_ledger(db_path: Path) -> dict:
    directory = db_path.parent / ARTIFACT_DIRECTORY
    artifacts_present = directory.exists() or directory.is_symlink()
    result = {"artifacts_present": artifacts_present, "rounds": None,
              "reserved_attempts": None, "unsettled_attempts": None}
    if not db_path.exists() and not db_path.is_symlink():
        return {**result, "status": "STATE_NOT_FOUND"}
    try:
        rounds, attempts = _ledger(db_path)
    except (OSError, ValueError, sqlite3.Error):
        return {**result, "status": "STATE_UNREADABLE_OR_INVALID"}
    return {
        **result,
        "status": "ROUND_ALREADY_USED" if rounds or attempts or artifacts_present else "LEDGER_UNUSED",
        "rounds": len(rounds), "reserved_attempts": len(attempts),
        "unsettled_attempts": sum(row["result"] is None for row in attempts),
    }


def diagnose(as_of: date, *, db_path: Path, now: datetime,
             review_path: Path | None = None, review_sha256: str | None = None) -> dict:
    """Sanitized readiness check, useful before a one-time operator round."""
    packet = prepare(as_of)
    ledger = inspect_ledger(db_path)
    try:
        require_credential_free_egress()
        egress = "NO_PROXY_DETECTED_EGRESS_UNVERIFIED"
    except QuotaDenied:
        egress = "PROXY_CONFIGURED_BLOCKED"

    if review_path is None and review_sha256 is None:
        review_status = "REVIEW_REQUIRED"
    elif review_path is None or review_sha256 is None:
        review_status = "INVALID_OR_INCOMPLETE_REVIEW"
    else:
        try:
            validate_operator_review(
                read_review(review_path), trusted_review_sha256=review_sha256,
                as_of=as_of, now=now, confirm_network=True)
            review_status = "REVIEW_CONTRACT_PASS"
        except (OSError, ValueError, OverflowError):
            review_status = "INVALID_OR_EXPIRED_REVIEW"

    # Prefer the non-repeatable ledger diagnosis before any network readiness.
    if ledger["status"] == "ROUND_ALREADY_USED" or ledger["artifacts_present"]:
        status, action = "BLOCKED", "PRESERVE_LEDGER_AND_VERIFY_EXISTING_RECEIPT"
    elif ledger["status"] != "LEDGER_UNUSED":
        status, action = "BLOCKED", "LOCATE_EXISTING_CANONICAL_BIBLR_STATE"
    elif egress == "PROXY_CONFIGURED_BLOCKED":
        status, action = "BLOCKED", "USE_PERMITTED_CREDENTIAL_FREE_RUNTIME"
    elif review_status != "REVIEW_CONTRACT_PASS":
        status, action = "REVIEW_REQUIRED", "COMPLETE_INDEPENDENT_RUNTIME_REVIEW"
    else:
        status, action = "LOCAL_CHECKS_PASS", "VERIFY_RUNTIME_PERMISSION_AND_OPERATOR_REVIEW"
    return {
        "schema_version": 1, "mode": "offline_pilot_doctor",
        "status": status, "next_action": action,
        "plan_sha256": packet["plan_sha256"], "profile_sha256": packet["profile_sha256"],
        "planned_requests": packet["profile"]["max_total_attempts"],
        "cost_ceiling_brl": 0, "ledger": ledger, "egress": egress,
        "review": review_status, "external_approval_verified": False,
        "network_requests": 0, "source_grants_issued": False,
        "live_authorized": False, "ranking_authorized": False,
    }


def _check_evidence(directory: Path, request, result: dict, plan, *,
                    reserved: datetime, finished: datetime, include_evidence: bool = False) -> dict:
    encoded = _read(directory / f"{request.id}.evidence.json", MAX_EVIDENCE_BYTES)
    if not _hash(result.get("capture_sha256")) or hashlib.sha256(encoded).hexdigest() != result["capture_sha256"]:
        raise ValueError("normalized evidence digest mismatch or absent")
    try:
        evidence = json.loads(encoded.decode("utf-8"), object_pairs_hook=_pairs,
                              parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid normalized evidence JSON") from exc
    if (not isinstance(evidence, dict) or set(evidence) != {
            "metadata", "converted", "source_homologated", "ranking_authorized"}
            or evidence["source_homologated"] is not False
            or evidence["ranking_authorized"] is not False
            or not isinstance(evidence["metadata"], dict)):
        raise ValueError("invalid evidence envelope")
    meta = evidence["metadata"]
    for field in ("attempt_id", "source_id", "request_sha256", "payload_sha256", "bytes"):
        if field not in meta or field not in result or meta[field] != result[field]:
            raise ValueError("evidence does not match round receipt")
    if (not _hash(meta["payload_sha256"]) or type(meta["bytes"]) is not int
            or not 1 <= meta["bytes"] <= MAX_FIXTURE_BYTES
            or not isinstance(meta.get("audit"), dict)
            or meta["audit"].get("payload_sha256") != meta["payload_sha256"]
            or meta.get("source_homologated") is not False
            or meta.get("ranking_authorized") is not False):
        raise ValueError("invalid evidence provenance")
    captured = _ledger_timestamp(meta.get("captured_at"))
    if not reserved <= captured <= finished:
        raise ValueError("capture time outside reservation and outcome")
    # Optional in-process evidence projection for editorial review. It is built
    # from the same validated bytes below, never by reopening the artifact.
    projection = {"capture_sha256": result["capture_sha256"],
                  "request_sha256": request.request_sha256,
                  "payload_sha256": meta["payload_sha256"],
                  "captured_at": captured.isoformat(),
                  "pilot_topic_id": request.topic_id}
    if request.source_id == WIKI:
        payload = _read(directory / f"{request.id}.payload.json", MAX_FIXTURE_BYTES)
        if len(payload) != meta["bytes"] or hashlib.sha256(payload).hexdigest() != meta["payload_sha256"]:
            raise ValueError("Wikimedia raw evidence digest mismatch")
        converted, audit = wikimedia_observations.convert(
            payload, project=request.edition, article=request.term,
            start=plan.start, end=plan.end, collected_at=captured)
        if (converted != evidence["converted"] or audit != meta["audit"]
                or result.get("observations") != audit["observations"]
                or result.get("missing_days") != audit["missing_days"]):
            raise ValueError("Wikimedia converted evidence mismatch")
        checked = {"id": request.id, "source_id": WIKI, "raw_payload_reverified": True,
                   "observations": audit["observations"], "missing_days": audit["missing_days"]}
        if include_evidence:
            checked["evidence"] = {**projection, "converted": converted}
        return checked

    # Crossref raw envelope is deliberately not retained. Re-validate the
    # normalized allowlisted schema; the original payload digest is a claim.
    rows = evidence["converted"]
    if not isinstance(rows, list) or any(not isinstance(row, dict)
            or set(row) != {"doi", "title", "type"} for row in rows):
        raise ValueError("invalid normalized bibliography")
    validation_items = [
        {"DOI": row["doi"], "title": [] if row["title"] is None else [row["title"]],
         "type": row["type"]} for row in rows
    ]
    synthetic_envelope = json.dumps({"status": "ok", "message-type": "work-list",
                                     "message": {"items": validation_items}}).encode()
    converted, audit = crossref_bibliography.convert(synthetic_envelope)
    if (converted != rows or result.get("bibliographic_records") != len(rows)
            or meta["audit"].get("bibliographic_records") != len(rows)
            or meta["audit"].get("signal_kind") != "bibliographic_candidates"):
        raise ValueError("bibliographic evidence mismatch")
    raw_path = directory / f"{request.id}.payload.json"
    if raw_path.exists() or raw_path.is_symlink():
        raise ValueError("unexpected retained raw Crossref envelope")
    checked = {"id": request.id, "source_id": CROSSREF, "raw_payload_reverified": False,
               "bibliographic_records": audit["bibliographic_records"]}
    if include_evidence:
        checked["evidence"] = {**projection, "converted": converted}
    return checked


def verify_receipt(as_of: date, *, db_path: Path, include_evidence: bool = False) -> dict:
    """Check the local one-shot receipt and validated artifacts without retrying."""
    plan = build_plan(as_of, second_source=CROSSREF)
    directory = db_path.parent / ARTIFACT_DIRECTORY
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("missing private pilot artifact directory")
    rounds, attempts = _ledger(db_path)
    if len(rounds) != 1 or rounds[0]["singleton"] != 1:
        raise ValueError("missing one-shot round marker")
    marker = rounds[0]
    quota_plan = _digest({source: tuple(sorted(r.request_sha256 for r in plan.requests
                                               if r.source_id == source))
                         for source in (WIKI, CROSSREF)})
    if marker["plan_sha256"] != quota_plan or not _hash(marker["review_sha256"]):
        raise ValueError("round marker does not match canonical plan")
    started = _ledger_timestamp(marker["started_at"])
    report = _json(directory / "round-report.json", MAX_REPORT_BYTES)
    if (not isinstance(report, dict) or type(report.get("schema_version")) is not int
            or report["schema_version"] != 1
            or report.get("pilot_id") != plan.pilot_id
            or report.get("plan_sha256") != plan.report()["plan_sha256"]
            or report.get("review_sha256") != marker["review_sha256"]
            or report.get("status") not in {"PASS", "PARTIAL_OR_BLOCKED"}
            or report.get("source_homologated") is not False
            or report.get("ranking_authorized") is not False
            or "actual_audience_market" not in report or report["actual_audience_market"] is not None
            or type(report.get("cost_ceiling_brl")) is not int or report["cost_ceiling_brl"] != 0
            or type(report.get("reserved_attempts_returned")) is not int
            or report["reserved_attempts_returned"] != len(attempts)
            or type(report.get("max_allowed_attempts")) is not int
            or not max(2, len(attempts)) <= report["max_allowed_attempts"] <= 4
            or not isinstance(report.get("results"), list)
            or len(report["results"]) != len(plan.requests)):
        raise ValueError("invalid or inconsistent round report")
    mapped = {row["request_sha256"]: row for row in attempts}
    if len(mapped) != len(attempts):
        raise ValueError("duplicate attempt ledger records")
    checked, stopped = [], False
    used = {WIKI: 0, CROSSREF: 0}
    prior_limits = {}
    prior_spacings = {}
    prior_source_finish = {}
    last_finished, last_attempt_id = started, 0
    for request, result in zip(plan.requests, report["results"]):
        if (not isinstance(result, dict) or result.get("id") != request.id
                or result.get("source_id") != request.source_id
                or result.get("request_sha256") != request.request_sha256):
            raise ValueError("receipt request identity mismatch")
        row = mapped.pop(request.request_sha256, None)
        if row is None:
            status = result.get("status")
            if status not in {"SKIPPED_REVIEW_LIMIT", "SKIPPED_ROUND_STOPPED",
                              "BLOCKED_CLOCK_OR_SPACING", "BLOCKED_REVIEW_OR_QUOTA"}:
                raise ValueError("unreserved attempt reported as dispatched")
            if stopped != (status == "SKIPPED_ROUND_STOPPED"):
                raise ValueError("receipt stop sequence mismatch")
            if status == "SKIPPED_REVIEW_LIMIT":
                if request.source_id not in prior_limits or used[request.source_id] < prior_limits[request.source_id]:
                    raise ValueError("unjustified review-limit skip")
            else:
                stopped = True
            continue
        if (stopped or row["source_id"] != request.source_id
                or row["plan_sha256"] != quota_plan
                or row["evidence_sha256"] != marker["review_sha256"]
                or row["result"] not in {"ok", "unknown", "invalid", "billing", "forbidden", "rate_limited"}
                or row["finished_at"] is None or result.get("outcome") != row["result"]
                or result.get("status") != row["result"].upper()
                or result.get("source_homologated") is not False
                or result.get("ranking_authorized") is not False
                or type(row["id"]) is not int or row["id"] <= last_attempt_id
                or type(result.get("attempt_id")) is not int or result["attempt_id"] != row["id"]):
            raise ValueError("attempt ledger and result mismatch")
        source = request.source_id
        limit, spacing = row["source_attempt_limit"], row["min_spacing_seconds"]
        if type(limit) is not int or not 1 <= limit <= 2:
            raise ValueError("invalid recorded source limit")
        if (type(spacing) is not int
                or not SOURCES[source]["spacing_seconds"] <= spacing <= MAX_OPERATOR_SPACING_SECONDS
                or (source in prior_spacings and spacing != prior_spacings[source])
                or (source in prior_limits and limit != prior_limits[source])):
            raise ValueError("inconsistent recorded source grant bounds")
        reserved = _ledger_timestamp(row["reserved_at"])
        finished = _ledger_timestamp(row["finished_at"])
        if not last_finished <= reserved <= finished:
            raise ValueError("reservation/outcome chronology or overlap violation")
        if (source in prior_source_finish
                and reserved - prior_source_finish[source] < timedelta(seconds=spacing)):
            raise ValueError("recorded source spacing not elapsed")
        last_finished, last_attempt_id = finished, row["id"]
        prior_source_finish[source], prior_spacings[source] = finished, spacing
        used[source] += 1
        prior_limits[source] = limit
        if used[source] > limit:
            raise ValueError("receipt exceeds source limit")
        if row["result"] == "ok":
            checked.append(_check_evidence(directory, request, result, plan,
                                           reserved=reserved, finished=finished,
                                           include_evidence=include_evidence))
        else:
            stopped = True
    if sum(prior_limits.values()) > report["max_allowed_attempts"]:
        raise ValueError("recorded source bounds exceed round limit")
    if (mapped or (report["status"] == "PASS" and (stopped or not all(used.values())
                     or used != prior_limits or len(attempts) != report["max_allowed_attempts"]))
            or (report["status"] == "PARTIAL_OR_BLOCKED" and not stopped)):
        raise ValueError("inconsistent receipt completion")
    return {
        "schema_version": 1, "mode": "offline_receipt_verification",
        "status": "RECEIPT_PASS" if not stopped else "RECEIPT_PARTIAL",
        "round_status": report["status"], "reserved_attempts": len(attempts),
        "verified_successful_captures": len(checked), "captures": checked,
        "ledger_chronology_verified": True,
        "network_requests": 0, "live_transport_attested": False,
        "source_homologated": False, "ranking_authorized": False,
        "actual_audience_market": None,
    }
