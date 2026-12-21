// Official local Cloudflare runtime integration; no deployed Worker/account.
// Run with a pinned Wrangler installation in a disposable directory and
// isolated loopback-only network namespace. The worker source is unchanged.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { resolve } from "node:path";
import { preflight, reconcile } from "../tools/reconcile.mjs";

if (process.argv.length !== 3) throw new Error("Usage: miniflare-smoke.mjs TEMP_WRANGLER_PREFIX");
const localRequire = createRequire(resolve(process.argv[2], "node_modules/wrangler/package.json"));
const { Miniflare, convertV4MiniflareOptions } = localRequire("miniflare");
assert.equal(typeof convertV4MiniflareOptions, "function");

const root = new URL("../", import.meta.url);
const config = JSON.parse(readFileSync(new URL("wrangler.disabled.example.json", root), "utf8"));
// Only repository-controlled simple SQL files (no trigger bodies/string
// literals containing semicolons). Remove standalone comments before split.
function readStatements(file) {
  return readFileSync(new URL(file, root), "utf8")
    .replace(/^\s*--[^\n]*$/gm, "")
    .split(";").map(statement => statement.trim()).filter(Boolean);
}
const schema = readStatements("schema.sql");
const exportSql = readFileSync(new URL("readback.sql", root), "utf8");

const slotMillis = Math.floor(Date.now() / 60000) * 60000;
const slot = new Date(slotMillis).toISOString();
const expected = await preflight(slot, config);

function setup(enabled, persistence) {
  // Wrangler itself uses this official adapter for Miniflare v5.
  return new Miniflare(convertV4MiniflareOptions({
    host: "127.0.0.1",
    port: 0,
    cf: false,
    // Declare the two exact source modules; v5 rejects v4 discovery rules.
    modules: ["index.mjs", "plan.mjs"].map(path => ({
      type: "ESModule", path, contents: readFileSync(new URL("src/" + path, root), "utf8"),
    })),
    compatibilityDate: config.compatibility_date,
    bindings: { REHEARSAL_ENABLED: enabled ? "true" : "false", SYNTHETIC_SLOT_UTC: slot },
    d1Databases: { SYNTHETIC_DB: config.d1_databases[0].database_id },
    // Unset for ephemeral databases; the current Miniflare API accepts
    // an explicit disposable resource path for restart testing.
    ...(persistence ? { resourcePersistencePath: persistence } : {}),
  }));
}

async function withLocalRuntime(enabled, fn, { persistence, initialize = true } = {}) {
  const mf = setup(enabled, persistence);
  try {
    const db = await mf.getD1Database("SYNTHETIC_DB");
    if (initialize) {
      const results = await db.batch(schema.map(sql => db.prepare(sql)));
      assert.equal(results.length, 3);
      assert.ok(results.every(result => result.success));
    }
    const worker = await mf.getWorker();
    const dispatch = (at = slotMillis) => worker.scheduled({
      scheduledTime: new Date(at), cron: "0 12 * * *",
    });
    const snapshot = async () => {
      const row = await db.prepare(exportSql).first();
      return reconcile(slot, expected.manifest_sha256, JSON.parse(row.receipt_json));
    };
    await fn({ db, dispatch, snapshot });
  } finally {
    await mf.dispose();
  }
}

async function ok(dispatch, at) {
  const result = await dispatch(at);
  assert.equal(result.outcome, "ok");
}

await withLocalRuntime(false, async ({ dispatch, snapshot }) => {
  await ok(dispatch);
  assert.equal((await snapshot()).status, "NO_RESERVATION_OBSERVED");
});
console.log("PASS: workerd disabled synthetic slot, no reservation");

const persistence = resolve(process.argv[2], "synthetic-d1-restart");
let completedReceipt;
await withLocalRuntime(true, async ({ dispatch, snapshot }) => {
  await ok(dispatch, slotMillis - 60_000);
  assert.equal((await snapshot()).status, "NO_RESERVATION_OBSERVED");
  await Promise.all(Array.from({ length: 4 }, () => ok(dispatch)));
  const receipt = await snapshot();
  assert.equal(receipt.status, "SYNTHETIC_RECEIPT_PASS");
  assert.equal(receipt.reservation_count, 1);
  assert.equal(receipt.capture_count, 2);
  assert.equal(receipt.outcome_count, 1);
  assert.equal(receipt.hex_rows.length, 2);
  await ok(dispatch);
  assert.deepEqual(await snapshot(), receipt);
  completedReceipt = receipt;
}, { persistence });
console.log("PASS: workerd scheduled delivery, concurrent reservation, D1 batch, pinned readback");

await withLocalRuntime(true, async ({ dispatch, snapshot }) => {
  assert.deepEqual(await snapshot(), completedReceipt);
  await ok(dispatch);
  assert.deepEqual(await snapshot(), completedReceipt);
}, { persistence, initialize: false });
console.log("PASS: workerd persisted reservation survives runtime restart");

await withLocalRuntime(true, async ({ db, dispatch, snapshot }) => {
  // Test-only constraint, not part of the Worker schema or production state.
  await db.prepare("CREATE TRIGGER reject_us BEFORE INSERT ON synthetic_schedule_captures WHEN NEW.country = 'US' BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END").run();
  let failed = false;
  try {
    const result = await dispatch();
    failed = result.outcome !== "ok";
  } catch {
    failed = true;
  }
  assert.equal(failed, true);
  const receipt = await snapshot();
  assert.equal(receipt.status, "RESERVATION_UNRESOLVED");
  assert.equal(receipt.reservation_count, 1);
  assert.equal(receipt.capture_count, 0);
  assert.equal(receipt.outcome_count, 0);
  await ok(dispatch);
  assert.deepEqual(await snapshot(), receipt);
});
console.log("PASS: workerd D1 batch rollback, no retry after committed reservation");
console.log("LOCAL_WORKER_RUNTIME_PASS (synthetic only; no cloud deployment or source calls)");

// A separate ephemeral D1 database for the 14-day candidate protocol.
// Time and reader are synthetic test inputs; this does not acquire market data.
const { windowPlan } = await import("../src/window.mjs");
const { reviewWindow } = await import("../tools/window-review.mjs");
const windowStart = "2026-12-21";
const window = await windowPlan(windowStart);
const windowModules = [
  { type: "ESModule", path: "test-entry.mjs", contents: `
    import { collectWindow } from "./window.mjs";
    export default {
      async scheduled(controller, env) {
        await collectWindow(controller, env, {
          clock: () => controller.scheduledTime + 2000,
          transport: async (url) => new Response(
            "<rss><channel><item><title>Runtime fixture " + url.slice(-2)
              + "</title></item></channel></rss>",
            { headers: { "content-type": "application/rss+xml" } }),
        });
      }
    };
  ` },
  ...["window.mjs", "plan.mjs"].map(path => ({
    type: "ESModule", path, contents: readFileSync(new URL("src/" + path, root), "utf8"),
  })),
];
const windowMf = new Miniflare(convertV4MiniflareOptions({
  host: "127.0.0.1", port: 0, cf: false, modules: windowModules,
  compatibilityDate: config.compatibility_date,
  bindings: { WINDOW_ENABLED: "true", WINDOW_START_UTC: windowStart,
    WINDOW_PLAN_SHA256: window.sha256 },
  d1Databases: { WINDOW_DB: config.d1_databases[0].database_id },
}));
try {
  const db = await windowMf.getD1Database("WINDOW_DB");
  const statements = readStatements("window-schema.sql");
  assert.equal(statements.length, 3);
  const created = await db.batch(statements.map(s => db.prepare(s)));
  assert.ok(created.every(result => result.success));
  const worker = await windowMf.getWorker();
  for (const scheduledSlot of window.manifest.scheduled_slots_utc) {
    const dispatch = () => worker.scheduled({scheduledTime: new Date(scheduledSlot), cron: "0 12 * * *"});
    for (const result of await Promise.all([dispatch(), dispatch()])) assert.equal(result.outcome, "ok");
  }
  const queries = readStatements("window-readback.sql");
  assert.equal(queries.length, 3);
  const [plans, reservations, outcomes] = await Promise.all(queries.map(async query =>
    (await db.prepare(query).all()).results));
  const checked = await reviewWindow(windowStart, window.sha256, { plans, reservations, outcomes });
  assert.equal(checked.raw_captures, 28);
  assert.equal(checked.reserved_attempts, 28);
  assert.equal(checked.all_market_days_raw, true);
  assert.equal(checked.ranking_authorized, false);
  assert.equal(checked.market_demand, "UNKNOWN");
} finally {
  await windowMf.dispose();
}
console.log("LOCAL_WINDOW_RUNTIME_PASS (28 fictional capture rows, 14 UTC days, no source transport)");
