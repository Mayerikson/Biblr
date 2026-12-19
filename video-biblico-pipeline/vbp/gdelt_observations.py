"""Offline GDELT DOC 2.0 TimelineVolRaw daily article coverage.

Bind raw bytes and explicit request context; counts describe monitored media,
not audience demand, factual truth or country-level interest. No HTTP calls.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlsplit

from .intelligence_registry import LOCALES, Observation
from .registry_reporting import MAX_BYTES, MAX_ROWS, encode_observation_bundle, _pairs, _reject_constant

ATTRIBUTION = "The GDELT Project — https://www.gdeltproject.org/"
_REQUIRED = {"query", "mode", "format", "startdatetime", "enddatetime"}


def _request(url: str):
    if not isinstance(url, str) or len(url) > 4096:
        raise ValueError("invalid request URL")
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.netloc != "api.gdeltproject.org"
            or parsed.path != "/api/v2/doc/doc" or parsed.fragment):
        raise ValueError("expected official GDELT DOC request")
    params = parse_qs(parsed.query, keep_blank_values=True, strict_parsing=True, max_num_fields=8)
    if not _REQUIRED <= set(params) or set(params) - (_REQUIRED | {"timelinesmooth"}):
        raise ValueError("explicit fixed request context required")
    if any(len(v) != 1 or not v[0].strip() for v in params.values()):
        raise ValueError("duplicate or empty request parameter")
    if params["mode"][0].lower() != "timelinevolraw" or params["format"][0].lower() != "json":
        raise ValueError("expected TimelineVolRaw JSON request")
    if params.get("timelinesmooth", ["0"]) != ["0"]:
        raise ValueError("smoothed series not accepted")
    query = params["query"][0]
    if len(query) > 500:
        raise ValueError("query too long")
    start_raw, end_raw = params["startdatetime"][0], params["enddatetime"][0]
    if not re.fullmatch(r"[0-9]{8}000000", start_raw) or not re.fullmatch(r"[0-9]{8}235959", end_raw):
        raise ValueError("whole UTC days required")
    start = datetime.strptime(start_raw, "%Y%m%d%H%M%S").date()
    end = datetime.strptime(end_raw, "%Y%m%d%H%M%S").date()
    days = (end - start).days + 1
    if not 8 <= days <= min(90, MAX_ROWS // 2):
        raise ValueError("only 8–90 whole days supported by this daily adapter")
    return query, start, end, days


def _day(raw):
    if not isinstance(raw, str):
        raise ValueError("invalid GDELT date")
    if re.fullmatch(r"[0-9]{8}T000000Z", raw):
        return datetime.strptime(raw, "%Y%m%dT%H%M%SZ").date()
    if re.fullmatch(r"[0-9]{8}", raw):
        return datetime.strptime(raw, "%Y%m%d").date()
    raise ValueError("expected UTC daily timestamp")


def _count(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected nonnegative integer article count")
    return value


def convert(payload: bytes, *, request_url: str, locale: str,
            collected_at: datetime) -> tuple[dict, dict]:
    query, start, end, expected = _request(request_url)
    if locale not in LOCALES:
        raise ValueError("unsupported query locale")
    if not isinstance(collected_at, datetime) or collected_at.utcoffset() is None:
        raise ValueError("timezone-aware capture timestamp required")
    stamp = collected_at.astimezone(timezone.utc)
    if end >= stamp.date():
        raise ValueError("window must be completed before capture")
    if not isinstance(payload, bytes) or not 0 < len(payload) <= MAX_BYTES:
        raise ValueError("invalid or oversized payload")
    try:
        doc = json.loads(payload.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid GDELT JSON") from exc
    if not isinstance(doc, dict) or "timeline" not in doc or set(doc) - {"timeline", "query_details"}:
        raise ValueError("invalid GDELT response")
    if "query_details" in doc and not isinstance(doc["query_details"], dict):
        raise ValueError("invalid query details")
    timeline = doc["timeline"]
    if not isinstance(timeline, list) or len(timeline) > 1:
        raise ValueError("expected a single raw article series")
    data = []
    if timeline:
        series = timeline[0]
        if not isinstance(series, dict) or set(series) != {"series", "data"} or series["series"] != "Article Count":
            raise ValueError("unexpected raw series")
        data = series["data"]
        if not isinstance(data, list) or len(data) > expected:
            raise ValueError("invalid or oversized daily data")
    digest = hashlib.sha256(payload).hexdigest()
    context_digest = hashlib.sha256(request_url.encode("utf-8")).hexdigest()
    series_id = "gdelt-export:" + hashlib.sha256((digest + ":" + context_digest).encode("ascii")).hexdigest()
    daily = {}
    for entry in data:
        if not isinstance(entry, dict) or set(entry) != {"date", "value", "norm"}:
            raise ValueError("invalid raw article count record")
        day = _day(entry["date"])
        if not start <= day <= end or day in daily:
            raise ValueError("duplicate or out-of-window day")
        matches, monitored = _count(entry["value"]), _count(entry["norm"])
        if matches > monitored:
            raise ValueError("matched articles cannot exceed monitored articles")
        daily[day] = (matches, monitored)
    rows = []
    for day, (matches, monitored) in sorted(daily.items()):
        for metric, value in (("matching_articles", matches), ("monitored_articles", monitored)):
            rows.append(Observation("gdelt.events", query, "ZZ", locale, metric,
                                    "articles", day, day, stamp, digest, value,
                                    "unknown", series_id, "day"))
    result = {"schema_version": 1, "observations": [
        {**asdict(row), "window_start": row.window_start.isoformat(),
         "window_end": row.window_end.isoformat(), "collected_at": row.collected_at.isoformat()}
        for row in rows]}
    if len(rows) > MAX_ROWS or len(encode_observation_bundle(result)) > MAX_BYTES:
        raise ValueError("observation bundle exceeds limits")
    return result, {"payload_sha256": digest, "request_context_sha256": context_digest,
                    "expected_days": expected, "observed_days": len(daily),
                    "missing_days": expected - len(daily), "observations": len(rows),
                    "zero_denominator_days": sum(norm == 0 for _, norm in daily.values()),
                    "market": "UNAVAILABLE", "source_homologated": False,
                    "ranking_authorized": False, "attribution": ATTRIBUTION}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--request-url", required=True, help="original request URL; never fetched")
    parser.add_argument("--locale", required=True, choices=sorted(LOCALES))
    parser.add_argument("--collected-at", required=True)
    args = parser.parse_args(argv)
    try:
        with args.file.open("rb") as stream:
            payload = stream.read(MAX_BYTES + 1)
        doc, audit = convert(payload, request_url=args.request_url, locale=args.locale,
                             collected_at=datetime.fromisoformat(args.collected_at))
    except (OSError, ValueError, OverflowError):
        print("GDELT observations: invalid or unreadable local payload/context", file=sys.stderr)
        return 2
    print(encode_observation_bundle(doc).decode("ascii"), end="")
    print(json.dumps(audit, sort_keys=True), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
