import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from vbp.registry_reporting import load_observations
from vbp.trend_observations import convert, encode

STAMP = datetime(2026, 12, 19, 4, tzinfo=timezone.utc)
CSV = b"Month,Ruth and Naomi: (BR)\n2026-09,50\n2026-10,<1\n2026-11,\n"
RSS = b"<rss><channel><item><title>Ruth and Naomi</title><approx_traffic>100+</approx_traffic></item></channel></rss>"


class TestTrendObservations(unittest.TestCase):
    def convert(self, payload, kind="csv", stamp=STAMP):
        return convert(payload, kind=kind, geo="BR", locale="en", collected_at=stamp)

    def test_monthly_csv_censoring_and_provenance(self):
        doc, audit = self.convert(CSV)
        rows = doc["observations"]
        self.assertEqual([(r["value"], r["window_end"]) for r in rows],
                         [(50.0, "2026-09-30"), (None, "2026-10-31")])
        self.assertEqual(audit["missing_cells"], 1)
        self.assertEqual(audit["censored_below_one"], 1)
        self.assertEqual(rows[0]["payload_sha256"], hashlib.sha256(CSV).hexdigest())
        self.assertEqual(rows[0]["coverage"], "unknown")
        self.assertFalse(audit["ranking_authorized"])

    def test_distinct_exports_have_distinct_series(self):
        a, _ = self.convert(CSV)
        b, _ = self.convert(CSV.replace(b"50", b"51"))
        self.assertNotEqual(a["observations"][0]["series_id"], b["observations"][0]["series_id"])

    def test_weekly_interval_and_ambiguous_header(self):
        doc, _ = self.convert(b"Week,Ruth\n2026-11-29,10\n")
        self.assertEqual(doc["observations"][0]["window_end"], "2026-12-05")
        with self.assertRaises(ValueError):
            self.convert(b"Date,Ruth\n2026-11-29,10\n")

    def test_rss_membership_not_traffic(self):
        doc, audit = self.convert(RSS, "rss")
        row = doc["observations"][0]
        self.assertEqual((row["metric"], row["value"]), ("snapshot_presence", 1))
        self.assertEqual(row["window_start"], "2026-12-19")
        self.assertFalse(audit["source_homologated"])
        self.assertNotIn("100+", json.dumps(doc))

    def test_roundtrip_existing_loader(self):
        for kind, payload in (("csv", CSV), ("rss", RSS)):
            doc, _ = self.convert(payload, kind)
            with tempfile.TemporaryDirectory() as folder:
                file = Path(folder) / "bundle.json"
                file.write_bytes(encode(doc))
                rows, digest = load_observations(file)
                self.assertEqual(len(rows), len(doc["observations"]))
                self.assertEqual(digest, hashlib.sha256(encode(doc)).hexdigest())

    def test_reject_invalid_timestamp_market_and_duplicate_rss(self):
        with self.assertRaises(ValueError):
            self.convert(CSV, stamp=STAMP.replace(tzinfo=None))
        with self.assertRaises(ValueError):
            self.convert(b"Month,Ruth: (US)\n2026-09,50\n")
        with self.assertRaises(ValueError):
            self.convert(RSS.replace(b"</channel>", b"<item><title>ruth and naomi</title></item></channel>"), "rss")

    def test_limit(self):
        payload = b"<rss><channel>" + b"".join(
            f"<item><title>Topic {i}</title></item>".encode() for i in range(501)) + b"</channel></rss>"
        with self.assertRaises(ValueError):
            self.convert(payload, "rss")
