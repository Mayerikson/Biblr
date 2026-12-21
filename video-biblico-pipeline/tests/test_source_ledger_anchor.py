"""Offline witnesses and file-only Git compare-and-swap integration test."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from vbp import backup
from vbp.country_cloud_rehearsal import ledger_fingerprint
from vbp.source_ledger_anchor import LedgerAnchor, advance_anchor, pin_snapshot, verify_snapshot
from vbp.source_pilot import CROSSREF, WIKI
from vbp.source_pilot_quota import PilotQuota, SourceGrant, QuotaDenied
from vbp.state import State


NOW = datetime(2026, 12, 20, tzinfo=timezone.utc)
REVIEW = "a" * 64
PLAN = {WIKI: ("b" * 64,), CROSSREF: ("c" * 64,)}


class LedgerAnchorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="biblr-anchor-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.initial = self.root / "synthetic-start.sqlite3"
        PilotQuota(State(self.initial), PLAN).begin_reviewed_round(REVIEW, now=NOW)
        self.anchor = pin_snapshot(self.initial, trusted_ledger_sha256=ledger_fingerprint(self.initial)["sha256"])

    def copy(self, source, name):
        folder = self.root / "backups"
        manifest = backup.create_backup(source, folder)
        dest = self.root / name
        backup.restore_backup(folder, manifest["backup_id"], dest)
        return dest

    def grant(self, source):
        return SourceGrant(source, REVIEW, NOW, NOW + timedelta(hours=1), 1, 15, 0, True)

    def reserve(self, source, name):
        dest = self.copy(self.initial, name)
        PilotQuota(State(dest), PLAN).reserve(source, PLAN[source][0], self.grant(source), now=NOW)
        return dest

    def test_canonical_encoding_and_independent_pin(self):
        encoded = self.anchor.encode()
        self.assertEqual(LedgerAnchor.decode(encoded), self.anchor)
        self.assertEqual(self.anchor.revision, 0)
        self.assertEqual(verify_snapshot(self.anchor, self.initial)["rounds"], 1)
        for bad in (None, b"", b"{}", encoded + b" ", b"x" * 513,
                    encoded.replace(b'"revision":0', b'"revision":0,"revision":0'),
                    encoded.replace(b'"revision":0', b'"revision":true')):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                LedgerAnchor.decode(bad)
        for invalid in (None, "0" * 64, "bad"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                pin_snapshot(self.initial, trusted_ledger_sha256=invalid)
        for bad_args in ((True, "0" * 64, None), (0, "0" * 64, "1" * 64),
                         (1, "0" * 64, None), (9, "0" * 64, "1" * 64)):
            with self.subTest(bad_args=bad_args), self.assertRaises(ValueError):
                LedgerAnchor(*bad_args)

    def test_reserve_settle_and_detect_old_or_changed_history(self):
        pending = self.reserve(WIKI, "pending.sqlite3")
        first = advance_anchor(self.anchor, self.initial, pending)
        self.assertEqual(first.revision, 1)
        self.assertEqual(first.previous_anchor_sha256, self.anchor.sha256)
        self.assertEqual(verify_snapshot(first, pending)["unsettled"], 1)
        settled = self.copy(pending, "settled.sqlite3")
        PilotQuota(State(settled), PLAN).record_outcome(1, "ok", now=NOW + timedelta(seconds=1))
        second = advance_anchor(first, pending, settled)
        self.assertEqual(second.revision, 2)
        self.assertEqual(second.previous_anchor_sha256, first.sha256)
        self.assertEqual(verify_snapshot(second, settled)["unsettled"], 0)
        for old in (self.initial, pending):
            with self.subTest(old=old.name), self.assertRaises(ValueError):
                verify_snapshot(second, old)
        # Reject replay, rollback, skipped transitions, and a different competing reservation.
        rival = self.reserve(CROSSREF, "rival.sqlite3")
        for prior, before, after in ((first, pending, pending), (second, settled, pending),
                                     (self.anchor, self.initial, settled),
                                     (first, pending, rival), (first, self.initial, pending)):
            with self.subTest(prior=prior.revision, before=before.name, after=after.name), self.assertRaises(ValueError):
                advance_anchor(prior, before, after)
        with self.assertRaises(QuotaDenied):
            PilotQuota(State(pending), PLAN).reserve(CROSSREF, PLAN[CROSSREF][0],
                                                     self.grant(CROSSREF), now=NOW)

    def test_no_implicit_bootstrap_or_round_replacement(self):
        missing = self.root / "missing.sqlite3"
        with self.assertRaises(ValueError):
            pin_snapshot(missing, trusted_ledger_sha256=self.anchor.ledger_sha256)
        self.assertFalse(missing.exists())
        unused = self.root / "unused.sqlite3"
        State(unused)
        with self.assertRaises(ValueError):
            pin_snapshot(unused, trusted_ledger_sha256=self.anchor.ledger_sha256)
        another = self.root / "other-round.sqlite3"
        PilotQuota(State(another), PLAN).begin_reviewed_round("d" * 64, now=NOW)
        with self.assertRaisesRegex(ValueError, "round identity changed"):
            advance_anchor(self.anchor, self.initial, another)

    def test_failed_settlement_is_preserved_not_rewritten(self):
        pending = self.reserve(WIKI, "pending.sqlite3")
        first = advance_anchor(self.anchor, self.initial, pending)
        failed, success = self.copy(pending, "failed.sqlite3"), self.copy(pending, "success.sqlite3")
        for path, outcome in ((failed, "unknown"), (success, "ok")):
            PilotQuota(State(path), PLAN).record_outcome(1, outcome, now=NOW + timedelta(seconds=1))
        terminal = advance_anchor(first, pending, failed)
        self.assertEqual(verify_snapshot(terminal, failed)["unsettled"], 0)
        with self.assertRaises(ValueError):
            advance_anchor(terminal, failed, success)
        with self.assertRaises(QuotaDenied):
            PilotQuota(State(failed), PLAN).reserve(CROSSREF, PLAN[CROSSREF][0],
                                                    self.grant(CROSSREF), now=NOW)

    @unittest.skipUnless(shutil.which("git"), "Git unavailable")
    def test_two_independent_git_clones_cannot_publish_competing_successors(self):
        # Git is an integration-test candidate for an independent hash-only
        # witness. Never pass an external URL or production path to these calls.
        git = shutil.which("git")
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="file")
        hooks = self.root / "empty-hooks"
        hooks.mkdir()

        def run(cwd, *args, check=True):
            return subprocess.run([git, "-c", "user.name=Synthetic Test",
                                   "-c", "user.email=synthetic@example.invalid",
                                   "-c", "commit.gpgsign=false",
                                   "-c", f"core.hooksPath={hooks}", *args],
                                  cwd=cwd, env=env, check=check, timeout=20,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        remote = self.root / "anchor.git"
        run(self.root, "init", "--bare", "--template=", str(remote))
        run(remote, "config", "receive.denyNonFastForwards", "true")
        run(remote, "config", "receive.denyDeletes", "true")
        origin = self.root / "origin"
        run(self.root, "init", "--template=", "-b", "anchor", str(origin))

        def commit(folder, anchor):
            (folder / "anchor.json").write_bytes(anchor.encode())
            run(folder, "add", "--", "anchor.json")
            run(folder, "commit", "-m", "Synthetic continuity witness")

        commit(origin, self.anchor)
        run(origin, "push", str(remote), "HEAD:refs/heads/anchor")
        contenders = [self.root / "writer-a", self.root / "writer-b"]
        for folder in contenders:
            run(self.root, "clone", "--no-local", "--template=", "-b", "anchor", str(remote), str(folder))
        snapshots = [self.reserve(WIKI, "first.sqlite3"), self.reserve(CROSSREF, "second.sqlite3")]
        successors = [advance_anchor(self.anchor, self.initial, path) for path in snapshots]
        for folder, anchor in zip(contenders, successors):
            commit(folder, anchor)
        # Two clients start from the same predecessor and compete with non-force pushes.
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda folder: run(folder, "push", "origin",
                                                        "HEAD:refs/heads/anchor", check=False),
                                    contenders))
        codes = [result.returncode for result in results]
        self.assertEqual(codes.count(0), 1)
        winner = codes.index(0)
        loser = 1 - winner
        fresh = self.root / "fresh-reader"
        run(self.root, "clone", "--no-local", "--template=", "-b", "anchor", str(remote), str(fresh))
        latest = LedgerAnchor.decode((fresh / "anchor.json").read_bytes())
        self.assertEqual(latest, successors[winner])
        self.assertEqual(verify_snapshot(latest, snapshots[winner])["unsettled"], 1)
        for stale in (self.initial, snapshots[loser]):
            with self.assertRaises(ValueError):
                verify_snapshot(latest, stale)
        # A protected synthetic server refuses rewrite and deletion too.
        self.assertNotEqual(run(contenders[loser], "push", "--force", "origin",
                                "HEAD:refs/heads/anchor", check=False).returncode, 0)
        self.assertNotEqual(run(origin, "push", str(remote), ":refs/heads/anchor",
                                check=False).returncode, 0)
        self.assertEqual(run(fresh, "ls-tree", "--name-only", "HEAD").stdout.strip(), b"anchor.json")
        self.assertEqual(run(fresh, "rev-list", "--count", "HEAD").stdout.strip(), b"2")
        # A second fresh client observes the same head after denied operations.
        observed = run(fresh, "ls-remote", "origin", "refs/heads/anchor").stdout.split()[0]
        self.assertEqual(observed, run(fresh, "rev-parse", "HEAD").stdout.strip())


if __name__ == "__main__":
    unittest.main()
