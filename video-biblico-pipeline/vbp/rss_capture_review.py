"""Offline verification and isolated replay of a bounded geographic RSS export.

No provider-specific loader, network transport, production State, or source
grant. A manifest hash pins declared evidence, not its transport authenticity.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import re
from pathlib import Path
import tempfile
from urllib.parse import urlencode

from . import market_opportunities, source_ingestion, trend_intelligence
from .registry_reporting import _pairs, _reject_constant
from .source_pilot_diagnostics import _check_fingerprint, _read
from .state import State

COUNTRIES = ("BR", "US")
MAX_DAYS = 14
MAX_CAPTURE_BYTES = 256 * 1024
MAX_MANIFEST_BYTES = 32 * 1024
MAX_HEX_ROWS_BYTES = 2 * MAX_CAPTURE_BYTES * MAX_DAYS * len(COUNTRIES) + 64 * 1024
ENTRY_FIELDS = {"country", "collected_at_utc", "request_sha256", "payload_sha256", "bytes"}


def _digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def request_sha256(country: str) -> str:
    if country not in COUNTRIES:
        raise ValueError("unsupported review market")
    url = f"{trend_intelligence.RSS_URL}?{urlencode({'geo': country})}"
    return _digest(url.encode("ascii"))


def _day(value: str) -> date:
    result = date.fromisoformat(value)
    if result.isoformat() != value:
        raise ValueError("require canonical date")
    return result


def _timestamp(value: str) -> datetime:
    result = datetime.fromisoformat(value)
    if (result.utcoffset() != timedelta(0)
            or result.isoformat(timespec="seconds") != value):
        raise ValueError("require canonical UTC timestamp with seconds")
    return result


def _read_hex_rows(path: Path, count: int) -> dict:
    """Read a bounded data-only SQL result, never execute exported SQL."""
    raw = _read(path, MAX_HEX_ROWS_BYTES)
    try:
        rows = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                          parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid hexadecimal result JSON") from exc
    if not isinstance(rows, list) or len(rows) != count:
        raise ValueError("hexadecimal result count differs from manifest")
    indexed = {}
    for row in rows:
        if (not isinstance(row, dict) or set(row) != ENTRY_FIELDS | {"payload_hex"}
                or row["country"] not in COUNTRIES
                or type(row["bytes"]) is not int
                or not 1 <= row["bytes"] <= MAX_CAPTURE_BYTES):
            raise ValueError("invalid hexadecimal result row")
        stamp = _timestamp(row["collected_at_utc"])
        key = (row["country"], stamp)
        data = row["payload_hex"]
        if (key in indexed or not isinstance(data, str)
                or len(data) != 2 * row["bytes"]
                or re.fullmatch(r"[0-9A-F]+", data) is None):
            raise ValueError("invalid or duplicate encoded capture")
        indexed[key] = ({k: row[k] for k in ENTRY_FIELDS}, bytes.fromhex(data))
    return indexed


def review(manifest: Path, expected_sha256: str, as_of: date, *,
           hex_rows: Path | None = None) -> dict:
    """Rebuild only an isolated temporary State, then use the canonical report.

    Each market/day is unique; absence remains unknown. Accept captures only
    inside the explicit window, never use import time as capture time.
    """
    if type(as_of) is not date:
        raise ValueError("require explicit report date")
    raw = _read(manifest, MAX_MANIFEST_BYTES)
    _check_fingerprint(expected_sha256, _digest(raw))
    try:
        doc = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                         parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid capture manifest") from exc
    if (not isinstance(doc, dict)
            or set(doc) != {"schema_version", "kind", "window_start_utc", "window_end_utc", "captures"}
            or type(doc["schema_version"]) is not int or doc["schema_version"] != 1
            or doc["kind"] != "trends.rss.capture-export"):
        raise ValueError("invalid capture manifest contract")
    start, end = _day(doc["window_start_utc"]), _day(doc["window_end_utc"])
    days = (end - start).days + 1
    if end != as_of or not 1 <= days <= MAX_DAYS:
        raise ValueError("capture window outside explicit review bounds")
    entries = doc["captures"]
    if not isinstance(entries, list) or not 1 <= len(entries) <= days * len(COUNTRIES):
        raise ValueError("invalid capture count")
    indexed = _read_hex_rows(hex_rows, len(entries)) if hex_rows is not None else None
    captures = []
    seen = set()
    for entry in entries:
        if (not isinstance(entry, dict)
                or set(entry) != ENTRY_FIELDS
                or entry["country"] not in COUNTRIES
                or type(entry["bytes"]) is not int
                or not 1 <= entry["bytes"] <= MAX_CAPTURE_BYTES):
            raise ValueError("invalid capture entry")
        country = entry["country"]
        stamp = _timestamp(entry["collected_at_utc"])
        day = stamp.date()
        if not start <= day <= end or (country, day) in seen:
            raise ValueError("duplicate or out-of-window market snapshot")
        seen.add((country, day))
        _check_fingerprint(entry["request_sha256"], request_sha256(country))
        if indexed is None:
            # Fixed name derived from validated market/date; no untrusted paths.
            payload = _read(manifest.parent / f"{day.isoformat()}-{country}.rss", MAX_CAPTURE_BYTES)
        else:
            captured = indexed.pop((country, stamp), None)
            if captured is None or captured[0] != entry:
                raise ValueError("hexadecimal result metadata differs from pinned manifest")
            payload = captured[1]
        if len(payload) != entry["bytes"]:
            raise ValueError("capture byte count mismatch")
        _check_fingerprint(entry["payload_sha256"], _digest(payload))
        captures.append((stamp, country, payload))
    if indexed:
        raise ValueError("unexpected hexadecimal results")
    # No source_ingestion.collect invocation or network grant. Reuse its
    # existing projection on a fresh State, with a bytes-only injected reader.
    with tempfile.TemporaryDirectory(prefix="biblr-rss-review-") as scratch:
        path = Path(scratch) / "estado.sqlite3"
        state = State(path)
        source_ingestion.initialize(state)
        for stamp, country, payload in sorted(captures, key=lambda row: (row[0], row[1])):
            def fetcher(geo):
                if geo != country:
                    raise ValueError("unexpected replay market")
                return payload
            result = source_ingestion._collect_trends(state, [country], stamp, trend_fetcher=fetcher)
            if result["status"] != "ok":
                raise ValueError("capture failed canonical projection")
        report = market_opportunities.review(end, list(COUNTRIES), db_path=path,
                                             lookback_days=days, include_historical=True)
        coverage = report["temporal_window"]["market_coverage"]
        for market in coverage:
            expected = sorted(day.isoformat() for country, day in seen if country == market["country"])
            if market["valid_snapshot_dates"] != expected or market["invalid_snapshot_dates"]:
                raise ValueError("replayed coverage differs from capture manifest")
    return {
        "schema_version": 1, "mode": "offline_rss_capture_review", "status": "REPLAY_PASS",
        "manifest_sha256": expected_sha256, "verified_captures": len(captures),
        "raw_payload_bytes": sum(len(row[2]) for row in captures),
        "expected_market_days": days * len(COUNTRIES),
        "all_market_days_present": len(captures) == days * len(COUNTRIES),
        "window_start_utc": start.isoformat(), "window_end_utc": end.isoformat(),
        "replay_input_format": "HEX_ROWS_JSON" if hex_rows is not None else "RSS_FILES",
        "raw_payload_integrity_verified": True,
        "capture_transport_attested": False, "remote_runtime_verified": False,
        "operational_state_accessed": False, "source_homologated": False,
        "ranking_authorized": False, "source_grants_issued": False,
        "live_authorized": False, "network_requests": 0,
        "opportunities": report,
    }
