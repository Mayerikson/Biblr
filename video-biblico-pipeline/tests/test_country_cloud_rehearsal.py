import contextlib
from datetime import date, datetime, timedelta, timezone
import io
import json
import multiprocessing
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from vbp import cli, country_cloud_rehearsal as rehearsal, wikimedia_country_discovery as geo
from vbp.state import State
from vbp.source_pilot_quota import PilotQuota, QuotaDenied, SourceGrant
from vbp.source_pilot import WIKI, CROSSREF


AS_OF = date(2026, 12, 20)


# Synthetic identifiers only: these cannot bind to the operational HTTP plan.
_RACE_PLAN = {WIKI: ("1" * 64,), CROSSREF: ("2" * 64,)}
_RACE_REVIEW = "3" * 64
_RACE_NOW = datetime(2026, 12, 20, tzinfo=timezone.utc)


def _race_worker(path, source, barrier, results):
    """Spawn-compatible worker using its own connection, no transport."""
    try:
        quota = PilotQuota(State(Path(path)), _RACE_PLAN)
        grant = SourceGrant(source, _RACE_REVIEW, _RACE_NOW,
                            _RACE_NOW + timedelta(hours=1), 1, 15, 0, True)
        barrier.wait(timeout=15)
        number = quota.reserve(source, _RACE_PLAN[source][0], grant, now=_RACE_NOW)
        # Exit without settlement, simulating loss immediately after reservation.
        results.put(("RESERVED", number))
    except QuotaDenied as exc:
        results.put(("DENIED", str(exc)))
    except Exception as exc:
        results.put(("ERROR", type(exc).__name__))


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

    def test_independent_processes_share_one_reservation_and_preserve_it_on_exit(self):
        ctx = multiprocessing.get_context("spawn")
        for sources in ((WIKI, WIKI), (WIKI, CROSSREF)):
            with self.subTest(sources=sources), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "synthetic-process-race.sqlite3"
                quota = PilotQuota(State(path), _RACE_PLAN)
                quota.begin_reviewed_round(_RACE_REVIEW, now=_RACE_NOW)
                results = ctx.Queue()
                barrier = ctx.Barrier(2)
                workers = [ctx.Process(target=_race_worker, args=(str(path), source, barrier, results))
                           for source in sources]
                started = []
                try:
                    for worker in workers:
                        worker.start()
                        started.append(worker)
                    observed = [results.get(timeout=25) for _ in workers]
                    for worker in workers:
                        worker.join(timeout=10)
                        self.assertEqual(worker.exitcode, 0)
                    self.assertCountEqual(observed, [
                        ("RESERVED", 1),
                        ("DENIED", "unsettled attempt; no automatic restart"),
                    ])
                finally:
                    for worker in started:
                        if worker.is_alive():
                            worker.terminate()
                        worker.join(timeout=5)
                        worker.close()
                    results.close()
                    results.join_thread()
                # Independent fresh reader sees exactly one committed pending reservation.
                fingerprint = rehearsal.ledger_fingerprint(path)
                self.assertEqual((fingerprint["rounds"], fingerprint["attempts"],
                                  fingerprint["unsettled"]), (1, 1, 1))
                restored = PilotQuota(State(path), _RACE_PLAN)
                later = _RACE_NOW + timedelta(seconds=30)
                for source, keys in _RACE_PLAN.items():
                    grant = SourceGrant(source, _RACE_REVIEW, _RACE_NOW,
                                        _RACE_NOW + timedelta(hours=1), 1, 15, 0, True)
                    with self.assertRaisesRegex(QuotaDenied, "unsettled"):
                        restored.reserve(source, keys[0], grant, now=later)
                with self.assertRaisesRegex(QuotaDenied, "already started"):
                    restored.begin_reviewed_round(_RACE_REVIEW, now=later)
                rehearsal.verify_ledger_fingerprint(path, fingerprint["sha256"])

    def test_earlier_pilot_cli_failure_paths_are_safe(self):
        # Protect the existing CLI exception handlers from imports scoped in main().
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(cli, "load_config", side_effect=AssertionError("no config")), \
                patch.object(cli, "_state", side_effect=AssertionError("no State")), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            for action in ("pilot-doctor", "pilot-receipt"):
                self.assertEqual(cli.main(["sources", action, "--as-of", "invalid"]), 2)
            self.assertEqual(cli.main(["sources", "pilot-run", "--as-of", AS_OF.isoformat(),
                                       "--review", str(Path(temp) / "missing-review.json"),
                                       "--review-sha256", "0" * 64]), 2)
        self.assertIn("blocked", err.getvalue())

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
