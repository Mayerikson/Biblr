"""Synthetic, offline recovery rehearsal; never access the operational State.

An externally retained fingerprint detects rollback of the exercised ledger
or fixture set, not rollback of the external fingerprint itself. This is not
a distributed reservation protocol, runtime attestation or authorization.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from . import backup, wikimedia_country_discovery as geo
from .source_pilot import CROSSREF, WIKI
from .source_pilot_diagnostics import _ledger, _read
from .source_pilot_quota import PilotQuota, QuotaDenied, SHA, SourceGrant
from .state import State


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode("ascii")).hexdigest()


def ledger_fingerprint(db_path: Path) -> dict:
    """Fingerprint the one-shot ledger, not the entire database or its validity."""
    rounds, attempts = _ledger(db_path)
    if len(rounds) != 1 or rounds[0]["singleton"] != 1:
        raise ValueError("expected an existing consumed round")
    return {
        "sha256": _digest({"schema_version": 1, "kind": "pilot-ledger",
                           "rounds": rounds, "attempts": attempts}),
        "rounds": len(rounds),
        "attempts": len(attempts),
        "unsettled": sum(row["result"] is None for row in attempts),
    }


def _check_fingerprint(expected: str, actual: str) -> None:
    if not isinstance(expected, str) or not SHA.fullmatch(expected) or expected != actual:
        raise ValueError("missing or mismatched independent recovery fingerprint")


def verify_ledger_fingerprint(db_path: Path, expected: str) -> dict:
    """Compare against a trusted latest fingerprint kept outside this backup."""
    report = ledger_fingerprint(db_path)
    _check_fingerprint(expected, report["sha256"])
    return report


def fixture_fingerprint(as_of: date, countries, directory: Path) -> str:
    """Hash only the bounded expected country files, binding them to the plan."""
    packet = geo.plan(as_of, countries)
    entries = []
    for request in packet["requests"]:
        payload = _read(directory / request["fixture"], geo.MAX_BYTES)
        entries.append({"request_sha256": request["request_sha256"], "bytes": len(payload),
                        "sha256": hashlib.sha256(payload).hexdigest()})
    return _digest({"schema_version": 1, "kind": "country-fixtures",
                    "plan_sha256": packet["plan_sha256"], "entries": entries})


def verify_fixture_fingerprint(as_of: date, countries, directory: Path, expected: str) -> None:
    _check_fingerprint(expected, fixture_fingerprint(as_of, countries, directory))


def _must_reject(operation, expected_exception) -> None:
    try:
        operation()
    except expected_exception:
        return
    raise ValueError("unsafe recovery operation unexpectedly succeeded")


def _ledger_rehearsal(root: Path, stamp: datetime) -> dict:
    # These hashes have a synthetic namespace and never refer to transport plans.
    wiki = _digest("synthetic-wiki-one")
    crossref = _digest("synthetic-crossref-one")
    extra = _digest("synthetic-crossref-two")
    request_plan = {WIKI: (wiki,), CROSSREF: (crossref, extra)}
    review = _digest("synthetic-review")
    grants = {source: SourceGrant(source, review, stamp, stamp + timedelta(hours=1),
                                 len(items), 15, 0, True)
              for source, items in request_plan.items()}
    source = root / "synthetic.sqlite3"
    quota = PilotQuota(State(source), request_plan)
    quota.begin_reviewed_round(review, now=stamp)
    stale = backup.create_backup(source, root / "backups")
    first = quota.reserve(WIKI, wiki, grants[WIKI], now=stamp)
    quota.record_outcome(first, "ok", now=stamp + timedelta(seconds=1))
    quota.reserve(CROSSREF, crossref, grants[CROSSREF], now=stamp + timedelta(seconds=16))
    # Simulate interruption after the second reservation, before settlement.
    anchor = ledger_fingerprint(source)
    latest = backup.create_backup(source, root / "backups")
    old_path, new_path = root / "stale.sqlite3", root / "restored.sqlite3"
    backup.restore_backup(root / "backups", stale["backup_id"], old_path)
    _must_reject(lambda: verify_ledger_fingerprint(old_path, anchor["sha256"]), ValueError)
    backup.restore_backup(root / "backups", latest["backup_id"], new_path)
    report = verify_ledger_fingerprint(new_path, anchor["sha256"])
    if (report["rounds"], report["attempts"], report["unsettled"]) != (1, 2, 1):
        raise ValueError("unexpected restored synthetic history")
    restored = PilotQuota(State(new_path), request_plan)
    later = stamp + timedelta(minutes=1)
    _must_reject(lambda: restored.begin_reviewed_round(review, now=later), QuotaDenied)
    _must_reject(lambda: restored.reserve(WIKI, wiki, grants[WIKI], now=later), QuotaDenied)
    _must_reject(lambda: restored.reserve(CROSSREF, extra, grants[CROSSREF], now=later), QuotaDenied)
    verify_ledger_fingerprint(new_path, anchor["sha256"])
    # A corrupted backup must fail even before its ledger is compared.
    with (root / "backups" / latest["database_file"]).open("ab") as stream:
        stream.write(b"synthetic corruption")
    _must_reject(lambda: backup.restore_backup(root / "backups", latest["backup_id"],
                                                root / "invalid.sqlite3"), backup.BackupError)
    return {
        "synthetic_rounds_restored": report["rounds"],
        "synthetic_attempts_restored": report["attempts"],
        "synthetic_unsettled_attempts": report["unsettled"],
        "stale_consistent_backup_rejected": True,
        "corrupted_backup_rejected": True,
        "duplicate_round_rejected": True,
        "duplicate_reservation_rejected": True,
        "new_reservation_after_interruption_rejected": True,
        "ledger_unchanged_after_denials": True,
    }


def _fixture_rehearsal(root: Path, as_of: date, countries, stamp: datetime) -> dict:
    packet = geo.plan(as_of, countries)
    source, restored = root / "fixtures", root / "restored-fixtures"
    source.mkdir()
    day = date.fromisoformat(packet["day"])
    for request in packet["requests"]:
        doc = {"items": [{"country": request["country"], "access": geo.ACCESS,
                          "year": f"{day:%Y}", "month": f"{day:%m}", "day": f"{day:%d}",
                          "articles": [{"project": "en.wikipedia", "article": "Synthetic_page",
                                        "rank": 1, "views_ceil": 2000}]}]}
        (source / request["fixture"]).write_text(json.dumps(doc), encoding="utf-8")
    anchor = fixture_fingerprint(as_of, countries, source)
    initial = geo.replay(as_of, countries, source, captured_at=stamp, include_candidate_matrix=True)
    shutil.copytree(source, restored)
    verify_fixture_fingerprint(as_of, countries, restored, anchor)
    result = geo.replay(as_of, countries, restored, captured_at=stamp, include_candidate_matrix=True)
    if initial["status"] != "PASS" or result != initial:
        raise ValueError("synthetic replay not identical after restore")
    changed = restored / packet["requests"][0]["fixture"]
    changed.write_bytes(changed.read_bytes() + b" ")
    _must_reject(lambda: verify_fixture_fingerprint(as_of, countries, restored, anchor), ValueError)
    changed.unlink()
    _must_reject(lambda: verify_fixture_fingerprint(as_of, countries, restored, anchor), ValueError)
    return {"synthetic_country_files_restored": len(packet["requests"]),
            "identical_country_matrix_replayed": True, "modified_fixture_rejected": True,
            "missing_fixture_rejected": True}


def rehearse(as_of: date, countries=geo.DEFAULT_COUNTRIES) -> dict:
    """Exercise recovery entirely within an isolated temporary directory."""
    packet = geo.plan(as_of, countries)
    stamp = datetime.combine(as_of, datetime.min.time(), tzinfo=timezone.utc)
    with tempfile.TemporaryDirectory(prefix="biblr-synthetic-recovery-") as temp:
        root = Path(temp)
        ledger = _ledger_rehearsal(root, stamp)
        fixtures = _fixture_rehearsal(root, as_of, countries, stamp)
    return {
        "schema_version": 1, "mode": "offline_synthetic_cloud_recovery_rehearsal",
        "status": "PASS", "plan_sha256": packet["plan_sha256"],
        "ledger_recovery": ledger, "capture_recovery": fixtures,
        "external_trusted_fingerprint_required": True,
        "operational_state_accessed": False, "cloud_persistence_verified": False,
        "distributed_reservation_verified": False, "prior_live_round_reused": False,
        "network_requests": 0, "source_grants_issued": False, "live_authorized": False,
        "source_homologated": False, "ranking_authorized": False,
    }
