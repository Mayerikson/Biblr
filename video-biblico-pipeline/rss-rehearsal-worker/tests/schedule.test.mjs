import assert from "node:assert/strict";
import { test } from "node:test";
import worker, { rehearse } from "../src/index.mjs";
import { plan } from "../src/plan.mjs";
import { localDb, readback } from "./local-db.mjs";

const slot = "2026-12-21T12:00:00.000Z";
const now = Date.parse(slot);
const event = { scheduledTime: now };
const count = (sql, table) => sql.prepare("SELECT count(*) AS n FROM " + table).get().n;
function setup() {
  const { sql, db } = localDb();
  return { sql, db, env: { REHEARSAL_ENABLED: "true", SYNTHETIC_SLOT_UTC: slot, SYNTHETIC_DB: db } };
}

test("only scheduled handler; no HTTP handler", () => {
  assert.deepEqual(Object.keys(worker), ["scheduled"]);
});

test("valid invocation captures two deterministic rows and pinned manifest", async () => {
  const { sql, env } = setup();
  const expected = await plan(slot);
  assert.equal(await rehearse(event, env, now), "SYNTHETIC_COMPLETE");
  assert.equal(count(sql, "synthetic_schedule_reservations"), 1);
  assert.equal(count(sql, "synthetic_schedule_outcomes"), 1);
  assert.equal(sql.prepare("SELECT manifest_sha256 FROM synthetic_schedule_outcomes").get().manifest_sha256, expected.manifestSha256);
  assert.deepEqual(readback(sql).map(row => ({ ...row })), expected.captures.map(({ entry, payload }) => ({
    ...entry, payload_hex: Buffer.from(payload).toString("hex").toUpperCase(),
  })));
});

test("concurrent invocations plus replay on another slot consume only one reservation", async () => {
  const { sql, env } = setup();
  const results = await Promise.all(Array.from({length: 8}, () => rehearse(event, env, now)));
  assert.equal(results.filter(r => r === "SYNTHETIC_COMPLETE").length, 1);
  assert.equal(results.filter(r => r === "ALREADY_RESERVED").length, 7);
  const nextSlot = "2026-12-22T12:00:00.000Z";
  const next = Date.parse(nextSlot);
  assert.equal(await rehearse({ scheduledTime: next }, { ...env, SYNTHETIC_SLOT_UTC: nextSlot }, next), "ALREADY_RESERVED");
  assert.equal(count(sql, "synthetic_schedule_reservations"), 1);
  assert.equal(count(sql, "synthetic_schedule_captures"), 2);
  assert.equal(count(sql, "synthetic_schedule_outcomes"), 1);
});

test("disabled, malformed, future, expired, wrong event and missing configuration do not access D1", async () => {
  const { env } = setup();
  const blocked = { ...env, SYNTHETIC_DB: { prepare() { throw new Error("D1 touched"); } } };
  const cases = [
    [event, { ...blocked, REHEARSAL_ENABLED: "false" }, now],
    [event, { ...blocked, SYNTHETIC_SLOT_UTC: "2026-02-30T12:00:00.000Z" }, now],
    [event, { ...blocked, SYNTHETIC_SLOT_UTC: "2026-12-21T12:00:00Z" }, now],
    [event, blocked, now - 1],
    [event, blocked, now + 15 * 60 * 1000],
    [{ scheduledTime: now + 60_000 }, blocked, now],
    [{}, blocked, now],
    [event, {}, now],
    [event, blocked, NaN],
  ];
  for (const args of cases) assert.equal(await rehearse(...args), "BLOCKED_SLOT");
});

test("interruption after reservation permanently consumes the slot", async () => {
  const { sql, db, env } = setup();
  const batch = db.batch;
  db.batch = async () => { throw new Error("interrupted"); };
  await assert.rejects(rehearse(event, env, now), /interrupted/);
  db.batch = batch;
  assert.equal(await rehearse(event, env, now), "ALREADY_RESERVED");
  assert.equal(count(sql, "synthetic_schedule_reservations"), 1);
  assert.equal(count(sql, "synthetic_schedule_captures"), 0);
  assert.equal(count(sql, "synthetic_schedule_outcomes"), 0);
});

test("database constraint failure rolls back both captures but not the reservation", async () => {
  const { sql, env } = setup();
  sql.exec("CREATE TRIGGER fail_us BEFORE INSERT ON synthetic_schedule_captures WHEN NEW.country = 'US' BEGIN SELECT RAISE(ABORT, 'test failure'); END;");
  await assert.rejects(rehearse(event, env, now), /test failure/);
  assert.equal(count(sql, "synthetic_schedule_reservations"), 1);
  assert.equal(count(sql, "synthetic_schedule_captures"), 0);
  assert.equal(count(sql, "synthetic_schedule_outcomes"), 0);
  assert.equal(await rehearse(event, env, now), "ALREADY_RESERVED");
});

test("ambiguous reservation acknowledgement fails closed", async () => {
  const { sql, db, env } = setup();
  const prepare = db.prepare;
  db.prepare = statement => ({ bind(...params) {
    const original = prepare(statement).bind(...params);
    return { async run() { await original.run(); return { success: true, meta: {} }; } };
  }});
  await assert.rejects(rehearse(event, env, now), /Unconfirmed/);
  db.prepare = prepare;
  assert.equal(await rehearse(event, env, now), "ALREADY_RESERVED");
  assert.equal(count(sql, "synthetic_schedule_captures"), 0);
});

test("lost completion acknowledgement does not produce duplicate records", async () => {
  const { sql, db, env } = setup();
  const batch = db.batch;
  db.batch = async statements => { await batch(statements); throw new Error("lost response"); };
  await assert.rejects(rehearse(event, env, now), /lost response/);
  db.batch = batch;
  assert.equal(await rehearse(event, env, now), "ALREADY_RESERVED");
  assert.equal(count(sql, "synthetic_schedule_captures"), 2);
  assert.equal(count(sql, "synthetic_schedule_outcomes"), 1);
});
