import assert from "node:assert/strict";
import { test } from "node:test";
import { readFileSync } from "node:fs";
import { preflight, reconcile, verifyDisabledConfig } from "../tools/reconcile.mjs";
import { rehearse } from "../src/index.mjs";
import { localDb } from "./local-db.mjs";

const slot = "2026-12-21T12:00:00.000Z";
const disabledConfig = () => JSON.parse(readFileSync(new URL("../wrangler.disabled.example.json", import.meta.url), "utf8"));
const sql = readFileSync(new URL("../readback.sql", import.meta.url), "utf8");
const receipt = db => JSON.parse(db.prepare(sql).get().receipt_json);

test("preflight pins a disabled template with no real binding or triggers", async () => {
  const p = await preflight(slot, disabledConfig());
  assert.equal(p.status, "OFFLINE_PREFLIGHT_PASS");
  assert.equal(p.deployed, false);
  assert.equal(p.live_authorized, false);
  assert.equal(p.trigger_configured, false);
  assert.equal(p.real_database_bound, false);
  assert.match(p.manifest_sha256, /^[a-f0-9]{64}$/);
});

test("unsafe config variants fail closed", () => {
  const variants = [
    c => { c.workers_dev = true; },
    c => { delete c.preview_urls; },
    c => { c.preview_urls = true; },
    c => { c.routes = [{ pattern: "example.com/*" }]; },
    c => { c.triggers.crons = ["* * * * *"]; },
    c => { c.vars.REHEARSAL_ENABLED = "true"; },
    c => { c.d1_databases[0].database_id = "11111111-1111-1111-1111-111111111111"; },
    c => { c.d1_databases[0].remote = true; },
    c => { c.env = { other: {} }; },
    c => { c.name = "biblr-charon-authority"; },
    c => { c.main = "../authority-worker/src/index.js"; },
  ];
  for (const mutate of variants) {
    const c = disabledConfig();
    mutate(c);
    assert.throws(() => verifyDisabledConfig(c));
  }
});

test("empty result never authorizes retry", async () => {
  const { sql: db } = localDb();
  const p = await preflight(slot, disabledConfig());
  const r = await reconcile(slot, p.manifest_sha256, receipt(db));
  assert.equal(r.status, "NO_RESERVATION_OBSERVED");
  assert.equal(r.automatic_retry_authorized, false);
});

test("interruption leaves unresolved receipt without any retry", async () => {
  const { sql: db, db: binding } = localDb();
  const p = await preflight(slot, disabledConfig());
  binding.batch = async () => { throw new Error("interrupted"); };
  await assert.rejects(rehearse({ scheduledTime: Date.parse(slot) }, {
    REHEARSAL_ENABLED: "true", SYNTHETIC_SLOT_UTC: slot, SYNTHETIC_DB: binding,
  }, Date.parse(slot)));
  const r = await reconcile(slot, p.manifest_sha256, receipt(db));
  assert.equal(r.status, "RESERVATION_UNRESOLVED");
  assert.equal(r.automatic_retry_authorized, false);
});

async function complete() {
  const { sql: db, db: binding } = localDb();
  const p = await preflight(slot, disabledConfig());
  await rehearse({ scheduledTime: Date.parse(slot) }, {
    REHEARSAL_ENABLED: "true", SYNTHETIC_SLOT_UTC: slot, SYNTHETIC_DB: binding,
  }, Date.parse(slot));
  return { p, receipt: receipt(db) };
}

test("single SQL readback matches pinned plan, preserves synthetic and no ranking", async () => {
  const { p, receipt } = await complete();
  const r = await reconcile(slot, p.manifest_sha256, receipt);
  assert.equal(r.status, "SYNTHETIC_RECEIPT_PASS");
  assert.equal(r.hex_rows.length, 2);
  assert.equal(r.remote_runtime_verified, false);
  assert.equal(r.ranking_authorized, false);
  assert.equal(r.market_demand, "UNKNOWN");
});

test("reject pin, malformed, partial, duplicated, tampered or foreign receipt", async () => {
  const { p, receipt } = await complete();
  await assert.rejects(reconcile(slot, "0".repeat(64), receipt), /pin mismatch/);
  const mutations = [
    r => { r.reservations = []; },
    r => { r.reservations[0].scheduled_at = "2026-12-22T12:00:00.000Z"; },
    r => { r.captures.pop(); },
    r => { r.captures[1] = r.captures[0]; },
    r => { r.captures[0].payload_hex = "00"; },
    r => { r.captures[0].run_id = "foreign"; },
    r => { r.outcomes = []; },
    r => { r.outcomes[0].manifest_sha256 = "0".repeat(64); },
    r => { r.outcomes[0].extra = 1; },
    r => { r.extra = 1; },
  ];
  for (const mutate of mutations) {
    const candidate = structuredClone(receipt);
    mutate(candidate);
    await assert.rejects(reconcile(slot, p.manifest_sha256, candidate));
  }
});
