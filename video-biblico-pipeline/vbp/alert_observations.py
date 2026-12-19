"""Convert a local curated RSS/Atom snapshot to unverified alert observations.

No fetch, DB writes, link dereferencing, feed URL or summary in the output.
The title is a local discovery clue, not a source-verified factual claim.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

from .alert_feed_parser import MAX_BYTES as FEED_MAX_BYTES, XML_TYPES, parse_feed
from .intelligence_registry import LOCALES, Observation, normalize_alias
from .registry_reporting import MAX_BYTES, MAX_ROWS, encode_observation_bundle as encode
from .trend_intelligence import validate_geo

# Relative links are checked for syntax only. This reserved base is never fetched
# or emitted; it avoids requiring a private feed URL for offline conversion.
_OFFLINE_BASE = "https://feed.invalid/"


def convert(payload: bytes, *, content_type: str, feed_alias: str, geo: str,
            locale: str, collected_at: datetime) -> tuple[dict, dict]:
    if not isinstance(feed_alias, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,63}", feed_alias):
        raise ValueError("non-secret local feed alias required")
    geo = validate_geo(geo)
    if locale not in LOCALES:
        raise ValueError("unsupported locale")
    if not isinstance(collected_at, datetime) or collected_at.utcoffset() is None:
        raise ValueError("timezone-aware collection timestamp required")
    stamp = collected_at.astimezone(timezone.utc)
    observed = stamp.date()
    entries = parse_feed(payload, _OFFLINE_BASE, content_type)
    digest = hashlib.sha256(payload).hexdigest()
    # Distinct feeds remain distinct; no private URL, raw keys, or aliases emitted.
    series = hashlib.sha256((feed_alias + ":" + digest).encode("utf-8")).hexdigest()
    identities = {}
    titles = {}
    for entry in entries:
        key = entry["key"]
        identity = (entry["title"], entry["url"])
        if key in identities and identities[key] != identity:
            raise ValueError("conflicting feed entry identity")
        identities[key] = identity
        # Same normalized title means a single presence signal rather than
        # multiple sightings. No assertion of independent articles.
        titles.setdefault(normalize_alias(entry["title"]), entry["title"])
    if len(titles) > MAX_ROWS:
        raise ValueError("observation bundle exceeds row limit")
    records = [
        Observation("alerts.rss", title, geo, locale, "alert_snapshot_presence",
                    "presence", observed, observed, stamp, digest, 1, "unknown",
                    f"alert-snapshot:{series}", "snapshot_day")
        for _, title in sorted(titles.items())
    ]
    doc = {"schema_version": 1, "observations": [
        {**asdict(row), "window_start": row.window_start.isoformat(),
         "window_end": row.window_end.isoformat(), "collected_at": row.collected_at.isoformat()}
        for row in records]}
    if len(encode(doc)) > MAX_BYTES:
        raise ValueError("observation bundle exceeds byte limit")
    return doc, {"payload_sha256": digest, "parsed_entries": len(entries),
                 "observations": len(records), "collapsed_titles": len(entries) - len(records),
                 "source_homologated": False, "ranking_authorized": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--content-type", required=True, choices=sorted(XML_TYPES))
    parser.add_argument("--feed-alias", required=True, help="non-secret local label, never a feed URL")
    parser.add_argument("--geo", required=True)
    parser.add_argument("--locale", required=True, choices=sorted(LOCALES))
    parser.add_argument("--collected-at", required=True)
    args = parser.parse_args(argv)
    try:
        with args.file.open("rb") as stream:
            payload = stream.read(FEED_MAX_BYTES + 1)
        doc, audit = convert(payload, content_type=args.content_type, feed_alias=args.feed_alias,
                             geo=args.geo, locale=args.locale,
                             collected_at=datetime.fromisoformat(args.collected_at))
    except (ValueError, OSError, OverflowError):
        print("alert observations: invalid or unreadable local payload", file=sys.stderr)
        return 2
    print(encode(doc).decode("ascii"), end="")
    print(json.dumps(audit, sort_keys=True), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
