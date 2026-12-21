"""Offline, synthetic evidence handoff from a prospective capture runtime."""
import contextlib
from datetime import date, timedelta
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from vbp import cli, rss_capture_review as review

END = date(2026, 12, 21)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class CaptureReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = self.root / "manifest.json"
        self.doc = {"schema_version": 1, "kind": "trends.rss.capture-export",
                    "window_start_utc": (END - timedelta(days=2)).isoformat(),
                    "window_end_utc": END.isoformat(), "captures": []}

    def capture(self, day, country, *terms, raw=None):
        if raw is None:
            raw = ("<rss><channel>" + "".join(f"<item><title>{t}</title></item>" for t in terms)
                   + "</channel></rss>").encode()
        file = self.root / f"{day.isoformat()}-{country}.rss"
        file.write_bytes(raw)
        self.doc["captures"].append({
            "country": country, "collected_at_utc": day.isoformat() + "T12:00:00+00:00",
            "request_sha256": review.request_sha256(country), "payload_sha256": digest(raw),
            "bytes": len(raw),
        })
        return file

    def write(self):
        raw = json.dumps(self.doc, ensure_ascii=False).encode("utf-8")
        self.manifest.write_bytes(raw)
        return digest(raw)

    def run_review(self):
        with patch("socket.create_connection", side_effect=AssertionError("no network")), \
                patch("vbp.trend_intelligence.fetch_rss", side_effect=AssertionError("no transport")):
            return review.review(self.manifest, self.write(), END)

    def test_replay_chronologically_and_keep_historical_only_and_gaps(self):
        self.capture(END, "BR", "New BR")
        self.capture(END - timedelta(days=2), "BR", "Old BR")
        self.capture(END - timedelta(days=1), "US", "US example")
        result = self.run_review()
        self.assertEqual(result["status"], "REPLAY_PASS")
        self.assertEqual(result["verified_captures"], 3)
        self.assertEqual(result["expected_market_days"], 6)
        self.assertFalse(result["all_market_days_present"])
        report = result["opportunities"]
        br, us = report["temporal_window"]["market_coverage"]
        self.assertEqual(br["valid_snapshot_dates"], ["2026-12-19", "2026-12-21"])
        self.assertEqual(us["valid_snapshot_dates"], ["2026-12-20"])
        self.assertEqual(br["missing_snapshot_dates"], ["2026-12-20"])
        self.assertEqual(report["discovery"]["historical_only_candidate_count"], 1)
        old = next(c for c in report["discovery"]["cards"] if c["label"] == "Old BR")
        self.assertEqual(old["trend_evidence"], [])
        self.assertEqual(old["historical_listing_evidence"][0]["collected_at"],
                         "2026-12-19T12:00:00+00:00")
        self.assertEqual(report["market_demand"], "UNKNOWN")
        self.assertFalse(result["capture_transport_attested"])
        self.assertFalse(result["remote_runtime_verified"])
        self.assertFalse(result["operational_state_accessed"])
        self.assertFalse(result["ranking_authorized"])
        self.assertEqual(result["network_requests"], 0)
        self.assertFalse((self.root / "estado.sqlite3").exists())

    def test_full_bounded_window_replays_maximum_synthetic_payload_bytes(self):
        start = END - timedelta(days=review.MAX_DAYS - 1)
        self.doc["window_start_utc"] = start.isoformat()
        xml = b"<rss><channel><item><title>Example</title></item></channel></rss>"
        raw = xml + b" " * (review.MAX_CAPTURE_BYTES - len(xml))
        for index in range(review.MAX_DAYS):
            for country in review.COUNTRIES:
                self.capture(start + timedelta(days=index), country, raw=raw)
        result = self.run_review()
        self.assertEqual(result["verified_captures"], 28)
        self.assertEqual(result["raw_payload_bytes"], 7 * 1024 * 1024)
        self.assertTrue(result["all_market_days_present"])
        self.assertFalse(result["remote_runtime_verified"])
        self.assertEqual(result["opportunities"]["market_demand"], "UNKNOWN")
        rows = self.hex_rows()
        recovered = self.review_hex(rows)
        self.assertEqual(recovered["verified_captures"], 28)
        self.assertEqual(recovered["raw_payload_bytes"], 7 * 1024 * 1024)
        self.assertEqual(recovered["opportunities"], result["opportunities"])

    def test_same_payload_on_distinct_days_remains_visible(self):
        self.capture(END - timedelta(days=2), "BR", "Recurring")
        self.capture(END, "BR", "Recurring")
        card, = self.run_review()["opportunities"]["discovery"]["cards"]
        self.assertEqual(card["temporal_presence"][0]["status"], "MULTIPLE_LISTING_DAYS_SAME_PAYLOAD")
        self.assertEqual(card["temporal_presence"][0]["distinct_listing_payloads"], 1)

    def test_manifest_and_payload_tamper_and_wrong_request_rejected(self):
        path = self.capture(END, "BR", "Example")
        expected = self.write()
        with self.assertRaises(ValueError):
            review.review(self.manifest, "0" * 64, END)
        self.manifest.write_bytes(self.manifest.read_bytes() + b" ")
        with self.assertRaises(ValueError):
            review.review(self.manifest, expected, END)
        path.write_bytes(path.read_bytes().replace(b"Example", b"Changed"))
        with self.assertRaises(ValueError):
            self.run_review()
        self.capture(END, "US", "US")
        self.doc["captures"] = [self.doc["captures"][-1]]
        self.doc["captures"][0]["request_sha256"] = review.request_sha256("BR")
        with self.assertRaises(ValueError):
            self.run_review()

    def test_duplicate_country_day_bad_timestamp_and_outside_window_rejected(self):
        self.capture(END, "BR", "Example")
        original = self.doc["captures"][0].copy()
        self.doc["captures"].append(original.copy())
        with self.assertRaises(ValueError):
            self.run_review()
        self.doc["captures"] = [original.copy()]
        self.doc["captures"][0]["collected_at_utc"] = "2026-12-21T12:00:00Z"
        with self.assertRaises(ValueError):
            self.run_review()
        self.doc["captures"] = []
        self.capture(END + timedelta(days=1), "BR", "Future")
        with self.assertRaises(ValueError):
            self.run_review()

    def test_invalid_rss_oversize_and_unknown_market_rejected(self):
        self.capture(END, "BR", raw=b"<rss />")
        with self.assertRaises(ValueError):
            self.run_review()
        self.doc["captures"] = []
        self.capture(END, "BR", raw=b"x" * (review.MAX_CAPTURE_BYTES + 1))
        with self.assertRaises(ValueError):
            self.run_review()
        self.doc["captures"][0]["country"] = "../"
        with self.assertRaises(ValueError):
            self.run_review()

    def test_duplicate_normalized_titles_rejected(self):
        self.capture(END, "BR", "Example", "example")
        with self.assertRaises(ValueError):
            self.run_review()

    def hex_rows(self):
        rows = []
        for capture in self.doc["captures"]:
            name = capture["collected_at_utc"][:10] + "-" + capture["country"] + ".rss"
            rows.append({**capture, "payload_hex": (self.root / name).read_bytes().hex().upper()})
        return rows

    def review_hex(self, rows, *, expected=None):
        path = self.root / "readback.json"
        path.write_text(json.dumps(rows), encoding="utf-8")
        fingerprint = self.write() if expected is None else expected
        with patch("socket.create_connection", side_effect=AssertionError("no network")), \
                patch("vbp.trend_intelligence.fetch_rss", side_effect=AssertionError("no transport")):
            return review.review(self.manifest, fingerprint, END, hex_rows=path)

    def test_hex_result_matches_pinned_manifest_without_raw_files(self):
        self.capture(END, "US", "Synthetic US")
        self.capture(END, "BR", "Synthetic BR")
        original = self.run_review()
        rows = self.hex_rows()
        fingerprint = self.write()
        for path in self.root.glob("*.rss"):
            path.unlink()
        recovered = self.review_hex(list(reversed(rows)), expected=fingerprint)
        self.assertEqual(recovered["replay_input_format"], "HEX_ROWS_JSON")
        self.assertEqual(recovered["opportunities"], original["opportunities"])
        self.assertTrue(recovered["raw_payload_integrity_verified"])
        self.assertFalse(recovered["remote_runtime_verified"])
        self.assertFalse(recovered["capture_transport_attested"])
        self.assertEqual(recovered["network_requests"], 0)

    def test_hex_result_rejects_tampered_bytes_and_metadata(self):
        self.capture(END, "BR", "Example")
        rows = self.hex_rows()
        changed = [dict(rows[0], payload_hex="00" + rows[0]["payload_hex"][2:])]
        with self.assertRaises(ValueError):
            self.review_hex(changed)
        changed = [dict(rows[0], payload_sha256="f" * 64)]
        with self.assertRaises(ValueError):
            self.review_hex(changed)
        changed = [dict(rows[0], collected_at_utc="2026-12-21T13:00:00+00:00")]
        with self.assertRaises(ValueError):
            self.review_hex(changed)
        changed = [dict(rows[0], payload_hex=rows[0]["payload_hex"].lower())]
        with self.assertRaises(ValueError):
            self.review_hex(changed)

    def test_hex_result_rejects_missing_duplicate_extra_and_nondata(self):
        self.capture(END, "BR", "BR")
        self.capture(END, "US", "US")
        rows = self.hex_rows()
        for invalid in ([], [rows[0]], [rows[0], rows[0]], rows + [rows[0]], {"rows": rows},
                        [dict(rows[0], bytes=True), rows[1]], [dict(rows[0], sql="SELECT 1"), rows[1]]):
            with self.subTest(invalid=type(invalid).__name__):
                with self.assertRaises(ValueError):
                    self.review_hex(invalid)

    def test_hex_cli_rejects_sql_file_and_accepts_exact_json(self):
        self.capture(END, "BR", "Example")
        rows = self.hex_rows()
        path = self.root / "readback.json"
        path.write_text(json.dumps(rows), encoding="utf-8")
        args = ["sources", "rss-capture-review", "--as-of", END.isoformat(), "--manifest",
                str(self.manifest), "--manifest-sha256", self.write(), "--hex-rows", str(path)]
        with patch.object(cli, "load_config", side_effect=AssertionError("no config")), \
                patch("vbp.trend_intelligence.fetch_rss", side_effect=AssertionError("no network")), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main(args), 0)
        self.assertEqual(json.loads(out.getvalue())["replay_input_format"], "HEX_ROWS_JSON")
        path.write_text("SELECT * FROM synthetic_rss_capture;", encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(args), 2)

    def test_cli_never_loads_operational_state(self):
        self.capture(END, "US", "Example")
        args = ["sources", "rss-capture-review", "--as-of", END.isoformat(),
                "--manifest", str(self.manifest), "--manifest-sha256", self.write()]
        with patch.object(cli, "load_config", side_effect=AssertionError("no config")), \
                patch("vbp.trend_intelligence.fetch_rss", side_effect=AssertionError("no network")), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main(args), 0)
        self.assertEqual(json.loads(out.getvalue())["verified_captures"], 1)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(args[:-1] + ["f" * 64]), 2)
