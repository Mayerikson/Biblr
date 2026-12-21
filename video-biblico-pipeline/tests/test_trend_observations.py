import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from vbp.registry_reporting import load_observations
from vbp.trend_observations import convert, encode

STAMP = datetime(2026, 12, 19, 4, tzinfo=timezone.utc)
CSV = b"Month,Ruth and Naomi: (BR)\n2026-09,50\n2026-10,<1\n2026-11,\n"
RSS = b"<rss><channel><item><title>Ruth and Naomi</title><approx_traffic>100+</approx_traffic></item></channel></rss>"
DAILY = (b"Category: All categories\n\nDay,Example subject: (Brazil)\n"
         b"2026-12-16,0\n2026-12-17,<1\n2026-12-18,50\n")


def context(payload=DAILY, **overrides):
    doc = {"schema_version": 1, "payload_sha256": hashlib.sha256(payload).hexdigest(),
           "country": "BR", "locale": "en", "collected_at": STAMP.isoformat(),
           "query": "Example subject", "query_type": "search_term", "search_property": "web_search",
           "category": "all_categories", "window_start": "2026-12-16", "window_end": "2026-12-18"}
    doc.update(overrides)
    return json.dumps(doc).encode()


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

    def strict(self, payload=DAILY, settings=None):
        return convert(payload, kind="csv", geo="BR", locale="en", collected_at=STAMP,
                       export_context=context(payload) if settings is None else settings)

    def test_context_binds_raw_bytes_scope_and_bundle_without_promoting_source(self):
        settings = context()
        doc, audit = self.strict(settings=settings)
        self.assertEqual(doc, self.convert(DAILY)[0])
        self.assertEqual([row["value"] for row in doc["observations"]], [0.0, None, 50.0])
        self.assertEqual(audit["export_context_status"], "LOCAL_CONTEXT_MATCH")
        self.assertEqual(audit["export_context_sha256"], hashlib.sha256(settings).hexdigest())
        self.assertEqual(audit["observation_bundle_sha256"], hashlib.sha256(encode(doc)).hexdigest())
        self.assertEqual(audit["category_preamble"], "MATCHED")
        self.assertFalse(audit["capture_settings_attested"])
        self.assertFalse(audit["live_transport_attested"])
        self.assertFalse(audit["ranking_authorized"])
        self.assertFalse(audit["source_homologated"])
        self.assertNotIn("Example subject", json.dumps(audit))
        self.assertEqual(self.convert(DAILY)[1]["export_context_status"], "NOT_PROVIDED")

    def test_context_rejects_modified_bytes_and_conflicting_settings(self):
        with self.assertRaises(ValueError):
            self.strict(DAILY.replace(b",50", b",51"), context())
        for fields in ({"query": "Different"}, {"country": "US"}, {"locale": "pt-BR"},
                       {"query_type": "topic"}, {"search_property": "youtube_search"},
                       {"category": "science"}, {"collected_at": "2026-12-19T05:00:00+00:00"},
                       {"collected_at": "2026-12-19T04:00:00"}, {"schema_version": True},
                       {"window_start": "2026-12-15"}, {"window_end": "2026-12-19"},
                       {"unexpected": "field"}):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.strict(settings=context(**fields))

    def test_context_rejects_missing_unrecognized_or_mismatched_header_market(self):
        for header in (b"Example subject", b"Example subject: (Worldwide)",
                       b"Example subject: (United States)", b"Example subject: (unrecognized)"):
            with self.subTest(header=header), self.assertRaises(ValueError):
                self.strict(DAILY.replace(b"Example subject: (Brazil)", header))
        with self.assertRaises(ValueError):
            self.strict(DAILY.replace(b"Day,", b"Date,"))
        with self.assertRaises(ValueError):
            self.strict(DAILY.replace(b"Day,", b"Week,"))

    def test_context_rejects_gaps_duplicate_rows_missing_cells_and_category_conflict(self):
        for raw in (DAILY.replace(b"2026-12-17,<1\n", b""),
                    DAILY + b"2026-12-18,50\n", DAILY.replace(b"2026-12-17,<1", b"2026-12-17,"),
                    DAILY + b"2026-12-19,10\n", DAILY.replace(b"All categories", b"Science"),
                    b"Category: All categories\n" + DAILY):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.strict(raw)
        without_category = DAILY.split(b"\n\n", 1)[1]
        self.assertEqual(self.strict(without_category)[1]["category_preamble"], "NOT_PRESENT")

    def test_context_accepts_localized_country_header_and_separate_market(self):
        for geo, locale, raw, query in (
            ("BR", "pt-BR", DAILY.replace(b"Category: All categories", b"Categoria: Todas as categorias")
             .replace(b"Day,Example subject: (Brazil)", b"Dia,Exemplo: (Brasil)"), "Exemplo"),
            ("US", "en", DAILY.replace(b"(Brazil)", b"(United States)"), "Example subject"),
        ):
            with self.subTest(geo=geo):
                doc, audit = convert(raw, kind="csv", geo=geo, locale=locale, collected_at=STAMP,
                                     export_context=context(raw, country=geo, locale=locale, query=query))
                self.assertEqual(doc["observations"][0]["country"], geo)
                self.assertEqual(audit["export_context_status"], "LOCAL_CONTEXT_MATCH")

    def test_context_rejects_malformed_oversized_duplicate_json_and_rss(self):
        for settings in (b"{", b"x" * 8193, b"[]", context().replace(b'"schema_version": 1',
                                                                    b'"schema_version": 1, "schema_version": 1')):
            with self.subTest(size=len(settings)), self.assertRaises(ValueError):
                self.strict(settings=settings)
        with self.assertRaises(ValueError):
            convert(RSS, kind="rss", geo="BR", locale="en", collected_at=STAMP, export_context=context())

    def test_context_cli_has_no_partial_output_on_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            csv_path = Path(folder) / "sample.csv"
            context_path = Path(folder) / "context.json"
            csv_path.write_bytes(DAILY)
            cmd = [sys.executable, "-m", "vbp.trend_observations", "csv", str(csv_path),
                   "--geo", "BR", "--locale", "en", "--collected-at", STAMP.isoformat(),
                   "--export-context", str(context_path)]
            context_path.write_bytes(context())
            result = subprocess.run(cmd, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            audit = json.loads(result.stderr)
            self.assertEqual(audit["observation_bundle_sha256"], hashlib.sha256(result.stdout).hexdigest())
            context_path.write_bytes(context(query="Different"))
            failed = subprocess.run(cmd, capture_output=True)
            self.assertEqual(failed.returncode, 2)
            self.assertEqual(failed.stdout, b"")
            self.assertNotIn(b"Different", failed.stderr)
