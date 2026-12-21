"""Synthetic scheduler contract and cross-language replay (no remote runtime)."""
from datetime import date
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from vbp import rss_capture_review


ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / "rss-rehearsal-worker"


class SyntheticScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.node = shutil.which("node")
        if not cls.node:
            raise unittest.SkipTest("Node with built-in SQLite unavailable")
        capability = subprocess.run(
            [cls.node, "--input-type=module", "-e", "import 'node:sqlite'"],
            capture_output=True, timeout=20,
        )
        if capability.returncode:
            raise unittest.SkipTest("Node with built-in SQLite unavailable")

    def test_node_scheduler_suite(self):
        result = subprocess.run(
            [self.node, "--test", str(WORKER / "tests/schedule.test.mjs"),
             str(WORKER / "tests/reconcile.test.mjs"),
             str(WORKER / "tests/window.test.mjs")],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_local_readback_reuses_pinned_python_capture_review(self):
        # Pin expected synthetic manifest before execution; compare exported
        # DB rows using the existing portable data-only review, not new parser.
        script = """
import { plan } from './rss-rehearsal-worker/src/plan.mjs';
import { rehearse } from './rss-rehearsal-worker/src/index.mjs';
import { localDb } from './rss-rehearsal-worker/tests/local-db.mjs';
import { reconcile } from './rss-rehearsal-worker/tools/reconcile.mjs';
import { readFileSync } from 'node:fs';
globalThis.fetch = () => { throw new Error('no outbound transport'); };
const slot = '2026-12-21T12:00:00.000Z';
const expected = await plan(slot);
const {sql, db} = localDb();
const status = await rehearse({scheduledTime: Date.parse(slot)}, {
  REHEARSAL_ENABLED: 'true', SYNTHETIC_SLOT_UTC: slot, SYNTHETIC_DB: db,
}, Date.parse(slot));
const query = readFileSync('./rss-rehearsal-worker/readback.sql', 'utf8');
const receipt = JSON.parse(sql.prepare(query).get().receipt_json);
const checked = await reconcile(slot, expected.manifestSha256, receipt);
console.log(JSON.stringify({status, manifest: expected.manifest,
  sha256: expected.manifestSha256, checked: checked.status, rows: checked.hex_rows}));
"""
        result = subprocess.run(
            [self.node, "--input-type=module", "-e", script],
            cwd=ROOT, capture_output=True, text=True, timeout=30, check=True,
        )
        export = json.loads(result.stdout)
        self.assertEqual(export["status"], "SYNTHETIC_COMPLETE")
        self.assertEqual(export["checked"], "SYNTHETIC_RECEIPT_PASS")
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "manifest.json"
            manifest.write_bytes(export["manifest"].encode("utf-8"))
            rows = Path(tmp) / "hex-rows.json"
            rows.write_text(json.dumps(export["rows"]), encoding="utf-8")
            self.assertEqual(hashlib.sha256(manifest.read_bytes()).hexdigest(), export["sha256"])
            with patch("vbp.trend_intelligence.fetch_rss", side_effect=AssertionError("no network")):
                report = rss_capture_review.review(manifest, export["sha256"], date(2026, 12, 21), hex_rows=rows)
            self.assertEqual(report["status"], "REPLAY_PASS")
            self.assertEqual(report["verified_captures"], 2)
            self.assertEqual(report["network_requests"], 0)
            self.assertFalse(report["remote_runtime_verified"])
            self.assertFalse(report["source_homologated"])
            self.assertFalse(report["ranking_authorized"])
            self.assertEqual(report["opportunities"]["market_demand"], "UNKNOWN")
            self.assertEqual(report["opportunities"]["discovery"]["total_cards"], 2)


    def test_bounded_window_reuses_canonical_replay(self):
        script = """
import { collectWindow, windowPlan } from './rss-rehearsal-worker/src/window.mjs';
import { reviewWindow } from './rss-rehearsal-worker/tools/window-review.mjs';
import { localDb } from './rss-rehearsal-worker/tests/local-db.mjs';
import { readFileSync } from 'node:fs';
globalThis.fetch = () => { throw new Error('no outbound transport'); };
const start = '2026-12-21';
const plan = await windowPlan(start);
const {sql, db} = localDb(new URL('./rss-rehearsal-worker/window-schema.sql', import.meta.url));
const env = {WINDOW_ENABLED:'true', WINDOW_START_UTC:start, WINDOW_PLAN_SHA256:plan.sha256, WINDOW_DB:db};
let calls = 0;
const transport = async (url) => {
  calls++;
  return new Response('<rss><channel><item><title>Fixture ' + url.slice(-2) +
    '</title></item></channel></rss>', {headers:{'content-type':'application/rss+xml'}});
};
for (const slot of plan.manifest.scheduled_slots_utc) {
  const time = Date.parse(slot);
  await collectWindow({scheduledTime:time},env,{transport,clock:()=>time+2000});
  await collectWindow({scheduledTime:time},env,{transport,clock:()=>time+2000});
}
const statements = readFileSync('./rss-rehearsal-worker/window-readback.sql','utf8')
  .split(';').map(s=>s.trim()).filter(Boolean);
const [plans,reservations,outcomes] = statements.map(query=>sql.prepare(query).all());
const reviewed = await reviewWindow(start, plan.sha256, {plans,reservations,outcomes});
console.log(JSON.stringify({calls,reviewed}));
"""
        result = subprocess.run(
            [self.node, "--input-type=module", "-e", script],
            cwd=ROOT, capture_output=True, text=True, timeout=30, check=True,
        )
        export = json.loads(result.stdout)
        self.assertEqual(export["calls"], 28)
        reviewed = export["reviewed"]
        self.assertEqual(reviewed["raw_captures"], 28)
        self.assertFalse(reviewed["ranking_authorized"])
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "manifest.json"
            manifest.write_bytes(reviewed["manifest"].encode("utf-8"))
            rows = Path(tmp) / "hex-rows.json"
            rows.write_text(json.dumps(reviewed["hex_rows"]), encoding="utf-8")
            with patch("vbp.trend_intelligence.fetch_rss", side_effect=AssertionError("no network")):
                report = rss_capture_review.review(manifest, reviewed["manifest_sha256"],
                                                   date(2027, 1, 3), hex_rows=rows)
            self.assertTrue(report["all_market_days_present"])
            self.assertEqual(report["verified_captures"], 28)
            self.assertEqual(report["expected_market_days"], 28)
            self.assertEqual(report["opportunities"]["market_demand"], "UNKNOWN")
            self.assertFalse(report["ranking_authorized"])
            self.assertEqual(report["network_requests"], 0)
