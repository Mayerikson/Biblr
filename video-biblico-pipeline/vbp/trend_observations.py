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
from .registry_reporting import MAX_BYTES, MAX_ROWS, _pairs, _reject_constant, encode_observation_bundle as encode

MAX_CONTEXT_BYTES = 8192
CONTEXT_FIELDS = frozenset({
    "schema_version", "payload_sha256", "country", "locale", "collected_at",
    "query", "query_type", "search_property", "category", "window_start", "window_end",
})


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


def _check_export_context(context: bytes, parsed: dict, *, geo: str, locale: str,
                          collected_at: datetime) -> dict:
    """Check one daily, single-term export against its operator declaration.

    Byte/header/date checks are local integrity checks, not transport attestation.
    The search property, query type, locale and acquisition time remain declared.
    """
    if not isinstance(context, bytes) or len(context) > MAX_CONTEXT_BYTES:
        raise ValueError("invalid or oversized export context")
    try:
        doc = json.loads(context.decode("utf-8"), object_pairs_hook=_pairs,
                         parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid export context JSON") from exc
    if (not isinstance(doc, dict) or set(doc) != CONTEXT_FIELDS
            or type(doc["schema_version"]) is not int or doc["schema_version"] != 1
            or any(type(doc[key]) is not str for key in CONTEXT_FIELDS - {"schema_version"})):
        raise ValueError("invalid export context fields")
    if (doc["payload_sha256"] != parsed["sha256"] or doc["country"] != geo
            or doc["locale"] != locale or doc["query_type"] != "search_term"
            or doc["search_property"] != "web_search" or doc["category"] != "all_categories"
            or _timestamp(datetime.fromisoformat(doc["collected_at"])) != _timestamp(collected_at)):
        raise ValueError("export context does not match supported capture settings")
    if (parsed["terms"] != [doc["query"]] or parsed["header_markets"] != [geo]
            or parsed["header"] not in {"day", "dia"}):
        raise ValueError("daily single-query CSV must state its matching country in the header")
    first, end = (date.fromisoformat(doc[key]) for key in ("window_start", "window_end"))
    if (first.isoformat() != doc["window_start"] or end.isoformat() != doc["window_end"]
            or not 1 <= (end - first).days + 1 <= MAX_ROWS
            or end >= _timestamp(collected_at).date()
            or end >= datetime.fromisoformat(doc["collected_at"]).date()
            or end >= collected_at.date()):
        raise ValueError("export requires a bounded completed daily window")
    expected = [(first + timedelta(days=i)).isoformat() for i in range((end - first).days + 1)]
    if (parsed["periods"] != expected or parsed["duplicate_period_rows"]
            or parsed["missing"] or len(parsed["records"]) != len(expected)):
        raise ValueError("export dates or cells do not match the complete declared window")
    category = parsed["category_preamble"]
    if category and (len(category) != 1 or trends.normalize_term(category[0].strip('"')) not in {
            "category: all categories", "categoria: todas as categorias"}):
        raise ValueError("export category preamble conflicts with declared all categories")
    return {"export_context_status": "LOCAL_CONTEXT_MATCH",
            "export_context_sha256": hashlib.sha256(context).hexdigest(),
            "category_preamble": "MATCHED" if category else "NOT_PRESENT",
            "capture_settings_attested": False, "live_transport_attested": False}


def convert(payload: bytes, *, kind: str, geo: str, locale: str, collected_at: datetime,
            export_context: bytes | None = None) -> tuple[dict, dict]:
    geo = trends.validate_geo(geo)
    timestamp = _timestamp(collected_at)
    if locale not in LOCALES:
        raise ValueError("unsupported locale")
    if export_context is not None and kind != "csv":
        raise ValueError("export context is supported only for CSV")
    context_audit = {"export_context_status": "NOT_PROVIDED" if kind == "csv" else "NOT_APPLICABLE",
                     "capture_settings_attested": False, "live_transport_attested": False}
    rows = []
    if kind == "csv":
        parsed = trends.parse_history_csv(payload, geo)
        digest = parsed["sha256"]
        if len(parsed["records"]) > MAX_ROWS:
            raise ValueError("observation bundle exceeds row limit")
        if export_context is not None:
            context_audit = _check_export_context(export_context, parsed, geo=geo, locale=locale,
                                                  collected_at=collected_at)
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
    bundle = encode(body)
    if len(bundle) > MAX_BYTES:
        raise ValueError("observation bundle exceeds byte limit")
    return body, {"payload_sha256": digest, "observations": len(rows),
                  "observation_bundle_sha256": hashlib.sha256(bundle).hexdigest(),
                  "source_homologated": False, "ranking_authorized": False, **audit, **context_audit}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("csv", "rss"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--geo", required=True)
    parser.add_argument("--locale", required=True, choices=sorted(LOCALES))
    parser.add_argument("--collected-at", required=True, help="original ISO timestamp with explicit offset")
    parser.add_argument("--export-context", type=Path, help="optional local JSON for strict daily CSV validation")
    args = parser.parse_args(argv)
    try:
        limit = trends.MAX_CSV_BYTES if args.kind == "csv" else trends.MAX_RSS_BYTES
        with args.file.open("rb") as stream:
            payload = stream.read(limit + 1)
        context = None
        if args.export_context is not None:
            with args.export_context.open("rb") as stream:
                context = stream.read(MAX_CONTEXT_BYTES + 1)
        body, audit = convert(payload, kind=args.kind, geo=args.geo, locale=args.locale,
                              collected_at=datetime.fromisoformat(args.collected_at), export_context=context)
    except (ValueError, OSError, OverflowError):
        print("trend observations: invalid or unreadable local payload", file=sys.stderr)
        return 2
    # Write canonical bytes even on Windows (text stdout can translate LF to CRLF).
    sys.stdout.buffer.write(encode(body))
    print(json.dumps(audit, sort_keys=True), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
