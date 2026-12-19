import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from vbp.alert_feed_parser import AlertIntelligenceError, parse_feed
from vbp.alert_observations import convert
from vbp.registry_reporting import load_observations
from vbp.trend_observations import encode

STAMP = datetime(2026, 12, 19, 4, tzinfo=timezone.utc)
RSS = b"""<rss><channel><item><guid>private-key</guid><title>Ruth and Naomi</title>
<link>https://example.org/private-path?token=secret-value</link>
<description>private-body</description></item></channel></rss>"""
ATOM = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>urn:private-key</id>
<title>Ruth and Naomi</title><link href="/private-path"/><updated>2026-11-01T00:00:00Z</updated>
</entry></feed>"""


class TestAlertObservations(unittest.TestCase):
    def convert(self, payload=RSS, content_type="application/rss+xml", alias="local-feed", stamp=STAMP):
        return convert(payload, content_type=content_type, feed_alias=alias, geo="BR",
                       locale="en", collected_at=stamp)

    def test_rss_and_atom_no_private_metadata_and_roundtrip(self):
        for payload, content_type in ((RSS, "application/rss+xml"), (ATOM, "application/atom+xml")):
            doc, audit = self.convert(payload, content_type)
            row = doc["observations"][0]
            self.assertEqual(row["source_id"], "alerts.rss")
            self.assertEqual(row["metric"], "alert_snapshot_presence")
            self.assertEqual(row["value"], 1)
            self.assertEqual(row["coverage"], "unknown")
            self.assertEqual(row["window_start"], "2026-12-19")
            self.assertEqual(row["payload_sha256"], hashlib.sha256(payload).hexdigest())
            self.assertFalse(audit["ranking_authorized"])
            output = json.dumps([doc, audit])
            for token in ("private-key", "private-path", "secret-value", "private-body", "local-feed"):
                self.assertNotIn(token, output)
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "observations.json"
                path.write_bytes(encode(doc))
                observations, _ = load_observations(path)
                self.assertEqual(len(observations), 1)

    def test_distinct_feed_alias_and_payload_isolate_series(self):
        a, _ = self.convert()
        b, _ = self.convert(alias="other-feed")
        c, _ = self.convert(RSS.replace(b"private-body", b"other-body"))
        self.assertEqual(len({d["observations"][0]["series_id"] for d in (a,b,c)}), 3)

    def test_collapse_same_title_without_counting_articles(self):
        payload = RSS.replace(b"</channel>", b"<item><guid>another</guid><title>ruth and naomi</title><link>/other</link></item></channel>")
        doc, audit = self.convert(payload)
        self.assertEqual(len(doc["observations"]), 1)
        self.assertEqual(audit["collapsed_titles"], 1)

    def test_conflicting_entry_identity(self):
        payload = RSS.replace(b"</channel>", b"<item><guid>private-key</guid><title>Other</title><link>/other</link></item></channel>")
        with self.assertRaises(ValueError):
            self.convert(payload)

    def test_empty_feed_is_no_evidence(self):
        doc, audit = self.convert(b"<rss><channel/></rss>")
        self.assertEqual(doc["observations"], [])
        self.assertEqual(audit["observations"], 0)

    def test_forbid_dtd_at_any_offset_and_utf16(self):
        malicious = "<!--" + "x"*5000 + "--><!DOCTYPE rss [<!ENTITY a 'content'>]><rss><channel/></rss>"
        self.assertEqual(parse_feed("<rss><channel/></rss>".encode("utf-16"),
                                    "https://feed.invalid/", "application/rss+xml"), [])
        for encoding in ("utf-8", "utf-16"):
            with self.assertRaises(AlertIntelligenceError):
                parse_feed(malicious.encode(encoding), "https://feed.invalid/", "application/rss+xml")

    def test_limit_and_invalid_metadata(self):
        payload = b"<rss><channel>" + b"<item><title>T</title><link>/a</link></item>"*501 + b"</channel></rss>"
        with self.assertRaises(ValueError):
            self.convert(payload)
        with self.assertRaises(ValueError):
            self.convert(alias="https://private.example/feed")
        with self.assertRaises(ValueError):
            self.convert(stamp=STAMP.replace(tzinfo=None))
        with self.assertRaises(ValueError):
            self.convert(RSS.replace(b"https://example.org/private-path?token=secret-value", b"file:///secret"))
        with self.assertRaises(AlertIntelligenceError):
            self.convert(RSS.replace(b"https://example.org/private-path?token=secret-value", b"https://[invalid"))
