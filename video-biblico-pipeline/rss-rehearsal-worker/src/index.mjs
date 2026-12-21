// One isolated synthetic scheduled rehearsal. No HTTP handler, fetch,
// credential, source grant, operational State, or production configuration.
import { plan, runId, validSlot } from "./plan.mjs";

const RESERVE = "INSERT INTO synthetic_schedule_reservations VALUES (?, ?) ON CONFLICT(run_id) DO NOTHING";
const CAPTURE = "INSERT INTO synthetic_schedule_captures VALUES (?, ?, ?, ?, ?, ?, ?)";
const COMPLETE = "INSERT INTO synthetic_schedule_outcomes VALUES (?, ?, ?)";

function requireChanges(result, allowed) {
  if (result?.success !== true || !allowed.includes(result?.meta?.changes)) {
    throw new Error("Unconfirmed synthetic database mutation");
  }
  return result.meta.changes;
}

export async function rehearse(controller, env, now = Date.now()) {
  const slot = env?.SYNTHETIC_SLOT_UTC;
  if (env?.REHEARSAL_ENABLED !== "true" || !validSlot(slot)
      || controller?.scheduledTime !== Date.parse(slot)
      || !Number.isFinite(now) || now < Date.parse(slot)
      || now >= Date.parse(slot) + 15 * 60 * 1000) {
    return "BLOCKED_SLOT";
  }
  const db = env.SYNTHETIC_DB;
  // Compute the fixed synthetic manifest before any database mutation.
  const expected = await plan(slot);
  // Never retry an ambiguous response. A committed reservation consumes the
  // one-shot run even if the following process dies or the batch rolls back.
  const changes = requireChanges(await db.prepare(RESERVE).bind(runId, slot).run(), [0, 1]);
  if (changes === 0) return "ALREADY_RESERVED";

  const statements = expected.captures.map(({ entry, payload }) =>
    db.prepare(CAPTURE).bind(runId, entry.country, entry.collected_at_utc,
      entry.request_sha256, entry.payload_sha256, entry.bytes, payload.buffer));
  statements.push(db.prepare(COMPLETE).bind(runId, "SYNTHETIC_COMPLETE", expected.manifestSha256));
  // D1 batch is transactional; failed acknowledgement MUST NOT be retried.
  const results = await db.batch(statements);
  if (!Array.isArray(results) || results.length !== statements.length) {
    throw new Error("Unconfirmed synthetic completion");
  }
  for (const result of results) requireChanges(result, [1]);
  return "SYNTHETIC_COMPLETE";
}

export default {
  async scheduled(controller, env) {
    await rehearse(controller, env);
  },
};
