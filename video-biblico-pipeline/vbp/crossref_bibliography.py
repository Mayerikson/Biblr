"""Bounded Crossref public-pool metadata; never a market observation."""
from __future__ import annotations

import hashlib
import json
import re
from urllib.parse import urlencode

from .registry_reporting import _pairs, _reject_constant

SOURCE_ID = "crossref.works"
MAX_ROWS = 3
MAX_BYTES = 256 * 1024
FIELDS = ("DOI", "title", "type")
DOI = re.compile(r"10\.\d{4,9}/[!-~]{1,240}", re.IGNORECASE | re.ASCII)
WORK_TYPE = re.compile(r"[a-z][a-z0-9-]{0,63}", re.ASCII)


def build_url(term: str) -> str:
    if (not isinstance(term, str) or not 1 <= len(term) <= 200
            or not term.strip() or not term.isprintable()):
        raise ValueError("invalid bibliographic query")
    # Public pool: no mailto, token, cursor, filter or full text.
    return "https://api.crossref.org/works?" + urlencode({
        "query.bibliographic": term,
        "rows": MAX_ROWS,
        "select": ",".join(FIELDS),
    })


def convert(payload: bytes) -> tuple[list[dict], dict]:
    """Return bounded candidate references and technical audit, not demand data.

    A missing title is allowed (DOI may still be useful for discovery).
    Unexpected fields are rejected; abstracts and full texts are never retained.
    """
    if not isinstance(payload, bytes) or not 0 < len(payload) <= MAX_BYTES:
        raise ValueError("invalid or oversized Crossref payload")
    try:
        doc = json.loads(payload.decode("utf-8"), object_pairs_hook=_pairs,
                         parse_constant=_reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid Crossref JSON") from exc
    if (not isinstance(doc, dict) or doc.get("status") != "ok"
            or doc.get("message-type") != "work-list"
            or not isinstance(doc.get("message"), dict)):
        raise ValueError("unexpected Crossref response envelope")
    items = doc["message"].get("items")
    if not isinstance(items, list) or len(items) > MAX_ROWS:
        raise ValueError("invalid bounded Crossref items")
    works = []
    seen = set()
    for item in items:
        if not isinstance(item, dict) or not set(item) <= set(FIELDS):
            raise ValueError("unexpected bibliographic fields")
        doi = item.get("DOI")
        work_type = item.get("type")
        titles = item.get("title", [])
        if (not isinstance(doi, str) or not DOI.fullmatch(doi)
                or doi.casefold() in seen
                or not isinstance(work_type, str) or not WORK_TYPE.fullmatch(work_type)
                or not isinstance(titles, list) or len(titles) > 3
                or any(not isinstance(t, str) or not 1 <= len(t) <= 1000
                       or not t.isprintable() for t in titles)):
            raise ValueError("invalid bibliographic record")
        seen.add(doi.casefold())
        works.append({"doi": doi, "title": titles[0] if titles else None,
                      "type": work_type})
    return works, {
        "payload_sha256": hashlib.sha256(payload).hexdigest(),
        "bibliographic_records": len(works),
        "market": "UNAVAILABLE",
        "signal_kind": "bibliographic_candidates",
        "source_homologated": False,
        "ranking_authorized": False,
    }
