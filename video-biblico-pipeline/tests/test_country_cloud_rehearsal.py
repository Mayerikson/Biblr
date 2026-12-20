import contextlib
from datetime import date
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from vbp import cli, country_cloud_rehearsal as rehearsal, wikimedia_country_discovery as geo
from vbp.state import State


AS_OF = date(2026, 12, 20)


class CountryCloudRehearsalTests(unittest.TestCase):
    def test_isolated_recovery_and_fail_closed_results(self):
        for countries in (("BR",), ("BR", "US")):
            with self.subTest(countries=countries):
                report = rehearsal.rehearse(AS_OF, countries)
                self.assertEqual(report["status"], "PASS")
                self.assertEqual(report["plan_sha256"], geo.plan(AS_OF, countries)["plan_sha256"])
                ledger = report["ledger_recovery"]
                self.assertEqual(ledger["synthetic_rounds_restored"], 1)
                self.assertEqual(ledger["synthetic_attempts_restored"], 2)
                self.assertEqual(ledger["synthetic_unsettled_attempts"], 1)
                self.assertTrue(all(value is True for key, value in ledger.items()
                                    if not key.startswith("synthetic_")))
                fixtures = report["capture_recovery"]
                self.assertEqual(fixtures["synthetic_country_files_restored"], len(countries))
                self.assertTrue(all(value is True for key, value in fixtures.items()
                                    if key != "synthetic_country_files_restored"))
                self.assertEqual(report["network_requests"], 0)
                for field in ("operational_state_accessed", "cloud_persistence_verified",
                              "distributed_reservation_verified", "prior_live_round_reused",
                              "source_grants_issued", "live_authorized", "source_homologated",
                              "ranking_authorized"):
                    self.assertIs(report[field], False)
                self.assertIs(report["external_trusted_fingerprint_required"], True)
                self.assertNotIn("synthetic.sqlite3", json.dumps(report))

    def test_absent_or_unused_ledger_cannot_be_trusted(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "state.sqlite3"
            with self.assertRaises(ValueError):
                rehearsal.ledger_fingerprint(path)
            self.assertFalse(path.exists())
            State(path)
            with self.assertRaises(ValueError):
                rehearsal.ledger_fingerprint(path)
            with self.assertRaises(ValueError):
                rehearsal.verify_ledger_fingerprint(path, "0" * 64)

    def test_fixture_fingerprint_checks_exact_plan_and_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            req = geo.plan(AS_OF, ["BR"])["requests"][0]
            fixture = path / req["fixture"]
            with self.assertRaises(ValueError):
                rehearsal.fixture_fingerprint(AS_OF, ["BR"], path)
            fixture.write_bytes(b"synthetic")
            anchor = rehearsal.fixture_fingerprint(AS_OF, ["BR"], path)
            rehearsal.verify_fixture_fingerprint(AS_OF, ["BR"], path, anchor)
            for invalid in ("", "0" * 64, None):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    rehearsal.verify_fixture_fingerprint(AS_OF, ["BR"], path, invalid)
            fixture.write_bytes(b"x" * (geo.MAX_BYTES + 1))
            with self.assertRaises(ValueError):
                rehearsal.fixture_fingerprint(AS_OF, ["BR"], path)
            fixture.unlink()
            other = path / "other.json"
            other.write_bytes(b"synthetic")
            try:
                fixture.symlink_to(other)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
            with self.assertRaises(ValueError):
                rehearsal.fixture_fingerprint(AS_OF, ["BR"], path)

    def test_invalid_plan_fails_before_temporary_state(self):
        for countries in ([], ["BR", "BR"], ["ZZ"], ["BR", "US", "JP"]):
            with self.subTest(countries=countries), \
                    patch.object(rehearsal.tempfile, "TemporaryDirectory", side_effect=AssertionError), \
                    self.assertRaises(ValueError):
                rehearsal.rehearse(AS_OF, countries)

    def test_cli_never_loads_operational_config_or_fetches(self):
        args = ["sources", "country-cloud-rehearse", "--as-of", AS_OF.isoformat()]
        out = io.StringIO()
        with patch.object(cli, "load_config", side_effect=AssertionError("no operational config")), \
                patch.object(cli, "_state", side_effect=AssertionError("no operational database")), \
                patch("socket.create_connection", side_effect=AssertionError("no network")), \
                patch("vbp.research_discovery.SafeWebFetcher.fetch", side_effect=AssertionError("no fetch")), \
                contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(args), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "PASS")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            cli.main(args + ["--confirm-network"])
        self.assertEqual(error.exception.code, 2)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(args + ["--country", "ZZ"]), 2)
            with patch.object(rehearsal, "rehearse", side_effect=ValueError("private failure detail")):
                self.assertEqual(cli.main(args), 2)


if __name__ == "__main__":
    unittest.main()
