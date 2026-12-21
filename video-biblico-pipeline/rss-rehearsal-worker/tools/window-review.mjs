// Data-only verification of the bounded window ledger and export format.
// No provider client or live source interpretation. Python canonical parser
// must separately verify/replay the resulting manifest and raw bytes.
import { digest, requestDigest } from "../src/plan.mjs";
import { FAILURE_REASONS, MARKETS, MAX_BYTES, SLOT_GRACE_MS, windowPlan } from "../src/window.mjs";
const encoder = new TextEncoder();

function check(condition, message) { if (!condition) throw new Error(message); }
function fields(row, expected) {
  return row && typeof row === "object" && !Array.isArray(row)
    && Object.keys(row).length === expected.length && expected.every(k => Object.hasOwn(row, k));
}
function same(row, expected) {
  return fields(row, Object.keys(expected)) && Object.entries(expected).every(([k, v]) => row[k] === v);
}
const key = (day, country) => day + "/" + country;
const reservationFields = ["day_utc", "country", "slot_utc", "request_sha256", "plan_sha256"];
const outcomeFields = ["day_utc", "country", "status", "reason", "collected_at_utc", "payload_sha256", "bytes", "payload_hex"];

export async function reviewWindow(start, pin, ledger) {
  const expected = await windowPlan(start);
  check(pin === expected.sha256, "Plan pin mismatch");
  check(fields(ledger, ["plans", "reservations", "outcomes"]), "Invalid ledger envelope");
  const { plans, reservations, outcomes } = ledger;
  check(Array.isArray(plans) && plans.length <= 1 && Array.isArray(reservations)
    && reservations.length <= expected.manifest.max_attempts && Array.isArray(outcomes)
    && outcomes.length <= expected.manifest.max_attempts, "Invalid ledger cardinality");
  if (plans.length === 0) check(reservations.length === 0 && outcomes.length === 0, "Orphan window records");
  else check(same(plans[0], { id: 1, plan_sha256: pin, start_utc: start,
    end_utc: expected.manifest.window_end_utc }), "Window seal mismatch");

  const slots = new Map();
  for (const slot of expected.manifest.scheduled_slots_utc) for (const country of MARKETS) {
    const day = slot.slice(0, 10);
    slots.set(key(day, country), { day_utc: day, country, slot_utc: slot, status: "NOT_OBSERVED" });
  }
  for (const row of reservations) {
    check(fields(row, reservationFields), "Malformed reservation");
    const slot = slots.get(key(row.day_utc, row.country));
    check(slot?.status === "NOT_OBSERVED" && row.slot_utc === slot.slot_utc
      && row.plan_sha256 === pin && row.request_sha256 === await requestDigest(row.country),
      "Duplicate or unexpected reservation");
    slot.status = "RESERVATION_UNRESOLVED";
  }
  const hexRows = [];
  for (const row of outcomes) {
    check(fields(row, outcomeFields), "Malformed outcome");
    const slot = slots.get(key(row.day_utc, row.country));
    check(slot?.status === "RESERVATION_UNRESOLVED", "Orphan or duplicate outcome");
    if (row.status === "FAILED") {
      check(FAILURE_REASONS.includes(row.reason) && row.collected_at_utc === null
        && row.payload_sha256 === null && row.bytes === null && row.payload_hex === null, "Invalid failed record");
      slot.status = "FAILED"; slot.reason = row.reason;
      continue;
    }
    check(row.status === "CAPTURED_RAW" && row.reason === null
      && Number.isInteger(row.bytes) && row.bytes > 0 && row.bytes <= MAX_BYTES
      && typeof row.payload_hex === "string" && row.payload_hex.length === row.bytes * 2
      && /^[0-9A-F]+$/.test(row.payload_hex), "Invalid raw capture");
    const stamp = Date.parse(row.collected_at_utc);
    const scheduled = Date.parse(slot.slot_utc);
    check(typeof row.collected_at_utc === "string" && Number.isFinite(stamp) && stamp >= scheduled
      && stamp < scheduled + SLOT_GRACE_MS
      && new Date(stamp).toISOString().replace(/\.\d{3}Z$/, "+00:00") === row.collected_at_utc,
      "Invalid raw capture timestamp");
    const payload = Buffer.from(row.payload_hex, "hex");
    check(row.payload_sha256 === await digest(payload), "Raw payload hash mismatch");
    hexRows.push({ country: row.country, collected_at_utc: row.collected_at_utc,
      request_sha256: await requestDigest(row.country), payload_sha256: row.payload_sha256,
      bytes: row.bytes, payload_hex: row.payload_hex });
    slot.status = "CAPTURED_RAW";
  }
  hexRows.sort((a,b) => a.collected_at_utc.localeCompare(b.collected_at_utc) || a.country.localeCompare(b.country));
  // Pin derived only after capture readback; NOT pre-write payload or
  // authentic transport attestation. The pre-window pin covers plan alone.
  const manifest = hexRows.length ? JSON.stringify({
    schema_version: 1, kind: "trends.rss.capture-export",
    window_start_utc: start, window_end_utc: expected.manifest.window_end_utc,
    captures: hexRows.map(({ payload_hex, ...entry }) => entry),
  }) : null;
  const counts = {};
  for (const slot of slots.values()) counts[slot.status] = (counts[slot.status] || 0) + 1;
  return {
    status: hexRows.length ? "RAW_WINDOW_EXPORT_READY" : "NO_RAW_CAPTURE",
    plan_sha256: pin, manifest, manifest_sha256: manifest ? await digest(encoder.encode(manifest)) : null,
    hex_rows: hexRows, market_days: [...slots.values()], counts,
    raw_captures: hexRows.length, reserved_attempts: reservations.length,
    all_market_days_raw: hexRows.length === expected.manifest.max_attempts,
    canonical_replay_required: true, source_homologated: false, ranking_authorized: false,
    market_demand: "UNKNOWN", transport_attested: false, automatic_retry_authorized: false,
    network_requests: 0,
  };
}
