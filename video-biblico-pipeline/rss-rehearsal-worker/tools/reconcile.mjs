// Offline qualification only. Never creates resources or contacts a provider.
import { readFileSync, statSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { plan, runId } from "../src/plan.mjs";

const configURL = new URL("../wrangler.disabled.example.json", import.meta.url);
const MAX_RECEIPT_BYTES = 16 * 1024;

function exactObject(value, keys) {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    && Object.keys(value).sort().join(",") === [...keys].sort().join(",");
}
function check(condition, message) {
  if (!condition) throw new Error(message);
}
function sameFields(actual, expected) {
  return exactObject(actual, Object.keys(expected))
    && Object.keys(expected).every(key => actual[key] === expected[key]);
}
export function verifyDisabledConfig(config) {
  check(exactObject(config, ["name", "main", "compatibility_date", "workers_dev", "preview_urls",
    "routes", "triggers", "vars", "d1_databases"]), "Unexpected configuration field");
  check(config.name === "biblr-rss-synthetic-scheduler" && config.main === "src/index.mjs",
    "Unexpected Worker identity or entrypoint");
  check(config.workers_dev === false && config.preview_urls === false, "Public URLs must be disabled");
  check(Array.isArray(config.routes) && config.routes.length === 0, "No routes permitted");
  check(exactObject(config.triggers, ["crons"]) && Array.isArray(config.triggers.crons)
    && config.triggers.crons.length === 0, "No triggers permitted");
  check(sameFields(config.vars, { REHEARSAL_ENABLED: "false", SYNTHETIC_SLOT_UTC: "" }),
    "Rehearsal must remain disabled");
  check(config.compatibility_date === "2026-12-01", "Unexpected compatibility date");
  check(Array.isArray(config.d1_databases) && config.d1_databases.length === 1
    && sameFields(config.d1_databases[0], {
      binding: "SYNTHETIC_DB", database_name: "biblr-rss-rehearsal",
      database_id: "00000000-0000-0000-0000-000000000000", remote: false,
    }), "Only dummy, local isolated D1 binding permitted");
  return true;
}
export async function preflight(slot, config) {
  verifyDisabledConfig(config);
  const expected = await plan(slot);
  return {
    status: "OFFLINE_PREFLIGHT_PASS", synthetic_only: true, run_id: runId,
    slot_utc: slot, manifest: expected.manifest, manifest_sha256: expected.manifestSha256,
    public_routes_configured: false, trigger_configured: false, real_database_bound: false,
    network_requests: 0, deployed: false, live_authorized: false, ranking_authorized: false,
  };
}
export async function reconcile(slot, pinnedSha, receipt) {
  const expected = await plan(slot);
  check(pinnedSha === expected.manifestSha256, "Pre-write manifest pin mismatch");
  check(exactObject(receipt, ["schema_version", "reservations", "captures", "outcomes"])
    && receipt.schema_version === 1, "Invalid receipt envelope");
  const { reservations, captures, outcomes } = receipt;
  check(Array.isArray(reservations) && Array.isArray(captures) && Array.isArray(outcomes)
    && reservations.length <= 1 && captures.length <= 2 && outcomes.length <= 1,
    "Invalid receipt cardinality");
  const report = {
    synthetic_only: true, run_id: runId, slot_utc: slot, manifest_sha256: pinnedSha,
    reservation_count: reservations.length, capture_count: captures.length, outcome_count: outcomes.length,
    remote_runtime_verified: false, provider_transport_attested: false, live_authorized: false,
    source_homologated: false, ranking_authorized: false, network_requests: 0, market_demand: "UNKNOWN",
  };
  if (reservations.length === 0) {
    check(captures.length === 0 && outcomes.length === 0, "Orphan records");
    return { ...report, status: "NO_RESERVATION_OBSERVED", automatic_retry_authorized: false };
  }
  check(sameFields(reservations[0], { run_id: runId, scheduled_at: slot }), "Reservation mismatch");
  if (captures.length === 0 && outcomes.length === 0) {
    return { ...report, status: "RESERVATION_UNRESOLVED", automatic_retry_authorized: false };
  }
  check(captures.length === 2 && outcomes.length === 1, "Partial or inconsistent committed batch");
  check(sameFields(outcomes[0], { run_id: runId, status: "SYNTHETIC_COMPLETE",
    manifest_sha256: pinnedSha }), "Outcome mismatch");
  const matched = expected.captures.map(({ entry, payload }) => {
    const matching = captures.filter(row => row?.country === entry.country);
    const row = { run_id: runId, ...entry, payload_hex: Buffer.from(payload).toString("hex").toUpperCase() };
    check(matching.length === 1 && sameFields(matching[0], row), "Capture mismatch");
    const { run_id, ...hexRow } = row;
    return hexRow;
  });
  return { ...report, status: "SYNTHETIC_RECEIPT_PASS", automatic_retry_authorized: false,
    hex_rows: matched };
}

function readBoundedJSON(path) {
  const stat = statSync(path);
  check(stat.isFile() && stat.size <= MAX_RECEIPT_BYTES, "Receipt too large or not a regular file");
  const bytes = readFileSync(path);
  check(bytes.length <= MAX_RECEIPT_BYTES, "Receipt too large");
  return JSON.parse(bytes.toString("utf8"));
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const [action, slot, pin, file, ...extra] = process.argv.slice(2);
    if (action === "prepare" && slot && pin === undefined) {
      console.log(JSON.stringify(await preflight(slot, JSON.parse(readFileSync(configURL, "utf8"))), null, 2));
    } else if (action === "reconcile" && slot && pin && file && extra.length === 0) {
      console.log(JSON.stringify(await reconcile(slot, pin, readBoundedJSON(file)), null, 2));
    } else {
      throw new Error("Usage: prepare SLOT | reconcile SLOT PIN RECEIPT_JSON");
    }
  } catch (error) {
    console.error(error instanceof Error ? error.message : "Offline qualification failed");
    process.exitCode = 1;
  }
}
