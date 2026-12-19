"""Offline Wikimedia per-article daily Pageviews importer (not search demand).

The endpoint has no audience country field. ZZ is the Biblr non-market
sentinel, never an actual country or a market-ranking input.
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

from .intelligence_registry import Observation
from .registry_reporting import MAX_BYTES, MAX_ROWS, encode_observation_bundle, _pairs, _reject_constant

PROJECT_LOCALES = {"pt.wikipedia": "pt-BR", "en.wikipedia": "en", "es.wikipedia": "es",
                   "zh.wikipedia": "zh-CN", "ru.wikipedia": "ru"}
FIELDS = {"project", "article", "granularity", "timestamp", "access", "agent", "views"}


def _title(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 500:
        raise ValueError("invalid page title")
    return value.replace("_", " ")


def convert(payload: bytes, *, project: str, article: str, start: date, end: date,
            collected_at: datetime) -> tuple[dict, dict]:
    if project not in PROJECT_LOCALES:
        raise ValueError("unsupported Wikipedia edition")
    title = _title(article)
    if type(start) is not date or type(end) is not date or end < start:
        raise ValueError("invalid requested date range")
    expected = (end - start).days + 1
    if expected > MAX_ROWS:
        raise ValueError("requested window exceeds limit")
    if not isinstance(collected_at, datetime) or collected_at.utcoffset() is None:
        raise ValueError("timezone-aware collection timestamp required")
    stamp = collected_at.astimezone(timezone.utc)
    if end >= stamp.date():
        raise ValueError("request window must be completed before capture")
    if not isinstance(payload, bytes) or not 0 < len(payload) <= MAX_BYTES:
        raise ValueError("invalid or oversized JSON payload")
    try:
        doc = json.loads(payload.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid Pageviews JSON") from exc
    if not isinstance(doc, dict) or set(doc) != {"items"} or not isinstance(doc["items"], list):
        raise ValueError("invalid Pageviews response")
    if len(doc["items"]) > MAX_ROWS:
        raise ValueError("response exceeds row limit")
    digest = hashlib.sha256(payload).hexdigest()
    rows = {}
    for item in doc["items"]:
        if not isinstance(item, dict) or set(item) != FIELDS:
            raise ValueError("invalid pageview record")
        if (item["project"] not in (project, project + ".org") or _title(item["article"]) != title
                or item["access"] != "all-access" or item["agent"] != "user"
                or item["granularity"] != "daily"):
            raise ValueError("response does not match requested edition, page or metric")
        raw = item["timestamp"]
        if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{8}00", raw):
            raise ValueError("invalid daily timestamp")
        day = datetime.strptime(raw, "%Y%m%d%H").date()
        if not start <= day <= end or day in rows:
            raise ValueError("duplicate or out-of-window day")
        value = item["views"]
        if type(value) is not int or value < 0:
            raise ValueError("invalid pageview count")
        rows[day] = Observation("wikimedia.pageviews", title, "ZZ", PROJECT_LOCALES[project],
                                "pageviews_user_all_access", "views", day, day, stamp,
                                digest, value, "unknown", f"wiki-export:{digest}", "day")
    result = {"schema_version": 1, "observations": [
        {**asdict(row), "window_start": row.window_start.isoformat(),
         "window_end": row.window_end.isoformat(), "collected_at": row.collected_at.isoformat()}
        for _, row in sorted(rows.items())]}
    if len(encode_observation_bundle(result)) > MAX_BYTES:
        raise ValueError("observation bundle exceeds byte limit")
    return result, {"payload_sha256": digest, "edition": project, "expected_days": expected,
                    "observations": len(rows), "missing_days": expected - len(rows),
                    "market": "UNAVAILABLE", "source_homologated": False, "ranking_authorized": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--project", required=True, choices=sorted(PROJECT_LOCALES))
    parser.add_argument("--article", required=True)
    parser.add_argument("--start", required=True, type=date.fromisoformat)
    parser.add_argument("--end", required=True, type=date.fromisoformat)
    parser.add_argument("--collected-at", required=True)
    args = parser.parse_args(argv)
    try:
        with args.file.open("rb") as stream:
            payload = stream.read(MAX_BYTES + 1)
        doc, audit = convert(payload, project=args.project, article=args.article,
                             start=args.start, end=args.end,
                             collected_at=datetime.fromisoformat(args.collected_at))
    except (OSError, ValueError, OverflowError):
        print("Wikimedia observations: invalid or unreadable local payload", file=sys.stderr)
        return 2
    print(encode_observation_bundle(doc).decode("ascii"), end="")
    print(json.dumps(audit, sort_keys=True), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
