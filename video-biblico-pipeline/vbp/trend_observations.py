"""Convert local, operator-held Trends payloads to governed observations.

No network, database mutation, source approval or ranking. Export identity is
bound to the original bytes; distinct exports are never implicitly comparable.
"""
from __future__ import annotations

import argparse
from calendar import monthrange
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sys

from . import trend_intelligence as trends
from .intelligence_registry import LOCALES, Observation, normalize_alias
from .registry_reporting import MAX_BYTES, MAX_ROWS


def _timestamp(value):
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("timezone-aware collection timestamp required")
    return value.astimezone(timezone.utc)


def _window(period, header):
    if header in {"month", "mês"} and len(period) == 7:
        first = date.fromisoformat(period + "-01")
        return first, first.replace(day=monthrange(first.year, first.month)[1]), "month"
    if len(period) == 10 and header in {"day", "dia", "week", "semana"}:
        first = date.fromisoformat(period)
        if header in {"week", "semana"}:
            return first, first + timedelta(days=6), "week"
        return first, first, "day"
    raise ValueError("ambiguous or inconsistent CSV period granularity")


def convert(payload: bytes, *, kind: str, geo: str, locale: str, collected_at: datetime) -> tuple[dict, dict]:
    geo = trends.validate_geo(geo)
    timestamp = _timestamp(collected_at)
    if locale not in LOCALES:
        raise ValueError("unsupported locale")
    rows = []
    if kind == "csv":
        parsed = trends.parse_history_csv(payload, geo)
        digest = parsed["sha256"]
        if len(parsed["records"]) > MAX_ROWS:
            raise ValueError("observation bundle exceeds row limit")
        for (_, period), (term, number, _, qualifier) in sorted(parsed["records"].items()):
            start, end, granularity = _window(period, parsed["header"])
            rows.append(Observation(
                "trends.csv", term, geo, locale, "relative_search_interest",
                "index_0_100", start, end, timestamp, digest,
                number if qualifier == "exact" else None,
                "unknown", f"csv-export:{digest}", granularity,
            ))
        # Missing CSV cells are not fabricated as zeros. Absent and censored
        # counts remain visible on stderr via the CLI audit, not in schema v1.
        audit = {"missing_cells": parsed["missing"], "censored_below_one": sum(
            record[3] == "below_one" for record in parsed["records"].values())}
    elif kind == "rss":
        parsed = trends.parse_rss(payload, geo)
        digest = hashlib.sha256(payload).hexdigest()
        if len(parsed) > MAX_ROWS:
            raise ValueError("observation bundle exceeds row limit")
        observed = timestamp.date()
        seen = set()
        for item in parsed:
            term = item["title"]
            key = normalize_alias(term)
            if key in seen:
                raise ValueError("duplicate RSS title")
            seen.add(key)
            # Snapshot membership only; the original traffic label may be a
            # threshold, not an exact count. No links/news bodies are emitted.
            rows.append(Observation(
                "trends.rss", term, geo, locale, "snapshot_presence",
                "presence", observed, observed, timestamp, digest, 1,
                "unknown", f"rss-snapshot:{digest}", "snapshot_day",
            ))
        audit = {"missing_cells": 0, "censored_below_one": 0}
    else:
        raise ValueError("unsupported input kind")
    body = {"schema_version": 1, "observations": [
        {**asdict(row), "window_start": row.window_start.isoformat(),
         "window_end": row.window_end.isoformat(), "collected_at": row.collected_at.isoformat()}
        for row in rows]}
    # Match the existing manifest loader's exact UTF-8 size contract.
    if len(encode(body)) > MAX_BYTES:
        raise ValueError("observation bundle exceeds byte limit")
    return body, {"payload_sha256": digest, "observations": len(rows),
                  "source_homologated": False, "ranking_authorized": False, **audit}


def encode(body):
    return (json.dumps(body, ensure_ascii=True, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("csv", "rss"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--geo", required=True)
    parser.add_argument("--locale", required=True, choices=sorted(LOCALES))
    parser.add_argument("--collected-at", required=True, help="original ISO timestamp with explicit offset")
    args = parser.parse_args(argv)
    try:
        limit = trends.MAX_CSV_BYTES if args.kind == "csv" else trends.MAX_RSS_BYTES
        with args.file.open("rb") as stream:
            payload = stream.read(limit + 1)
        body, audit = convert(payload, kind=args.kind, geo=args.geo, locale=args.locale,
                              collected_at=datetime.fromisoformat(args.collected_at))
    except (ValueError, OSError, OverflowError):
        print("trend observations: invalid or unreadable local payload", file=sys.stderr)
        return 2
    print(encode(body).decode("ascii"), end="")
    print(json.dumps(audit, sort_keys=True), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
