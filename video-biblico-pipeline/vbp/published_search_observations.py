"""Experimental offline conversion of a published fixed-vocabulary snapshot.

No Google Ads client, live request, provider activation, State mutation, source
approval or ranking. Publisher claims are metadata, not Google attestation.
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

from .intelligence_registry import Observation
from .registry_reporting import MAX_BYTES, _pairs, _reject_constant, encode_observation_bundle

MAX_SNAPSHOT_BYTES = 1024 * 1024
SOURCE_ID = "cleanor.search_index"
METRIC = "published_monthly_search_estimate"
UNIT = "estimated_searches"
COUNTRIES = {"BR": ("Brazil", 2076), "US": ("United States", 2840)}
SOURCE_LABEL = "Google Ads Keyword Planner (generateKeywordHistoricalMetrics)"
FIELDS = {"category", "label", "unit", "snapshot", "generatedAt", "source",
          "language", "brands", "countries", "data"}


def _month(value):
    if type(value) is not str or len(value) != 7:
        raise ValueError("invalid month")
    parsed = date.fromisoformat(value + "-01")
    if parsed.isoformat()[:7] != value:
        raise ValueError("invalid month")
    return parsed


def convert(payload: bytes, *, expected_sha256: str, query: str) -> tuple[dict, dict]:
    """Review exactly one English-targeted file-format term, BR and US only."""
    if not isinstance(payload, bytes) or len(payload) > MAX_SNAPSHOT_BYTES:
        raise ValueError("invalid or oversized published snapshot")
    digest = hashlib.sha256(payload).hexdigest()
    if digest != expected_sha256:
        raise ValueError("published snapshot digest mismatch")
    if type(query) is not str or not query.strip() or len(query) > 100:
        raise ValueError("invalid query")
    try:
        doc = json.loads(payload.decode("utf-8"), object_pairs_hook=_pairs,
                         parse_constant=_reject_constant)
        if (not isinstance(doc, dict) or set(doc) != FIELDS
                or doc["category"] != "formats" or doc["unit"] != "file format"
                or doc["source"] != SOURCE_LABEL or doc["language"] != "languageConstants/1000"):
            raise ValueError("unsupported published snapshot scope")
        snapshot = _month(doc["snapshot"])
        generated = datetime.fromisoformat(doc["generatedAt"])
        if generated.utcoffset() is None:
            raise ValueError("publisher timestamp requires offset")
        generated = generated.astimezone(timezone.utc)
        if generated.date() < snapshot:
            raise ValueError("publisher generation precedes snapshot")
        if not isinstance(doc["brands"], list) or not 1 <= len(doc["brands"]) <= 100:
            raise ValueError("invalid item vocabulary")
        names = [b["name"] for b in doc["brands"]]
        if (any(type(n) is not str or not n.strip() for n in names)
                or len(set(names)) != len(names) or query not in names):
            raise ValueError("query not uniquely present in publisher vocabulary")
        expected = []
        first = snapshot
        for _ in range(12):
            first = (first - timedelta(days=1)).replace(day=1)
            expected.append(first)
        expected.reverse()
        rows = []
        for country, (name, geo_id) in COUNTRIES.items():
            market = doc["data"][country]
            meta = doc["countries"][country]
            if any(record.get("name") != name or type(record.get("geoId")) is not int
                   or record["geoId"] != geo_id for record in (market, meta)):
                raise ValueError("publisher country metadata mismatch")
            points = market["brands"][query]["monthly"]
            if not isinstance(points, list) or len(points) != len(expected):
                raise ValueError("incomplete monthly window")
            by_month = {}
            for point in points:
                if not isinstance(point, dict) or set(point) != {"ym", "v"}:
                    raise ValueError("invalid monthly point")
                start = _month(point["ym"])
                value = point["v"]
                if start in by_month or type(value) is not int or not 0 <= value <= (2**63 - 1):
                    raise ValueError("duplicate or invalid monthly estimate")
                by_month[start] = value
            if sorted(by_month) != expected:
                raise ValueError("monthly window differs from publisher snapshot")
            for start in expected:
                end = start.replace(day=monthrange(start.year, start.month)[1])
                rows.append(Observation(SOURCE_ID, query, country, "en", METRIC, UNIT,
                                        start, end, generated, digest, by_month[start],
                                        "unknown",
                                        f"published-snapshot:{digest}", "month"))
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as exc:
        raise ValueError("invalid or unsupported published snapshot") from exc
    body = {"schema_version": 1, "observations": [
        {**asdict(row), "window_start": row.window_start.isoformat(),
         "window_end": row.window_end.isoformat(),
         "collected_at": row.collected_at.isoformat()} for row in rows]}
    encoded = encode_observation_bundle(body)
    if len(encoded) > MAX_BYTES:
        raise ValueError("observation bundle exceeds byte limit")
    return body, {"status": "PUBLISHED_SNAPSHOT_STRUCTURE_MATCH",
                  "payload_sha256": digest,
                  "observation_bundle_sha256": hashlib.sha256(encoded).hexdigest(),
                  "observations": len(rows), "market_count": len(COUNTRIES),
                  "locale": "en", "publisher_generated_at": generated.isoformat(),
                  "acquisition_attested": False, "source_homologated": False,
                  "source_rights_verified": False, "ranking_authorized": False,
                  "network_requests": 0}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--query", required=True)
    args = parser.parse_args(argv)
    try:
        with args.file.open("rb") as stream:
            payload = stream.read(MAX_SNAPSHOT_BYTES + 1)
        body, audit = convert(payload, expected_sha256=args.expected_sha256, query=args.query)
    except (ValueError, OSError):
        print("published search observations: invalid local snapshot", file=sys.stderr)
        return 2
    sys.stdout.buffer.write(encode_observation_bundle(body))
    print(json.dumps(audit, sort_keys=True), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
