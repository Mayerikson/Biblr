// Bounded capture protocol shared by fixtures and the scheduled-only live entrypoint.
// No implicit network transport, source grant or operational State.
import { digest, requestDigest, requestUrl, validSlot } from "./plan.mjs";

export const MARKETS = Object.freeze(["BR", "US"]);
export const WINDOW_DAYS = 14;
export const MAX_BYTES = 256 * 1024;
export const SLOT_GRACE_MS = 15 * 60 * 1000;
const TIMEOUT_MS = 20_000;
const encoder = new TextEncoder();

export async function windowPlan(start) {
  const firstSlot = typeof start === "string" ? start + "T12:00:00.000Z" : "";
  if (!validSlot(firstSlot) || start.length !== 10 || start.startsWith("0000")) {
    throw new Error("Invalid window start");
  }
  const slots = Array.from({ length: WINDOW_DAYS }, (_, i) =>
    new Date(Date.parse(firstSlot) + i * 86_400_000).toISOString());
  if (!slots.every(validSlot)) throw new Error("Invalid capture window");
  const manifest = {
    schema_version: 1, kind: "trends.rss.window-plan",
    window_start_utc: start, window_end_utc: slots.at(-1).slice(0, 10),
    markets: MARKETS, scheduled_slots_utc: slots, max_attempts: WINDOW_DAYS * MARKETS.length,
    request_fingerprints: await Promise.all(MARKETS.map(async country => ({
      country, request_sha256: await requestDigest(country),
    }))), slot_grace_ms: SLOT_GRACE_MS, timeout_ms: TIMEOUT_MS,
    max_payload_bytes: MAX_BYTES, max_storage_raw_bytes: WINDOW_DAYS * MARKETS.length * MAX_BYTES,
    source: "trends.rss", automatic_retry: false,
  };
  return { manifest, sha256: await digest(encoder.encode(JSON.stringify(manifest))) };
}

function changes(result, allowed) {
  if (result?.success !== true || !allowed.includes(result?.meta?.changes)) {
    throw new Error("Unconfirmed window database mutation");
  }
  return result.meta.changes;
}

class CaptureFailure extends Error {}
function failure(reason) { throw new CaptureFailure(reason); }

export const FAILURE_REASONS = Object.freeze([
  "HTTP_STATUS", "UNEXPECTED_RESPONSE", "UNEXPECTED_CONTENT_TYPE", "OVERSIZED",
  "EMPTY_BODY", "TRANSPORT_ERROR", "LATE_RESPONSE",
]);

// This function takes a caller-supplied transport only. The live entrypoint
// wires the platform Fetch implementation; offline callers inject fixtures.
async function readBounded(country, transport) {
  const url = requestUrl(country);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  let response, reader;
  try {
    response = await transport(url, {
      method: "GET", redirect: "error", credentials: "omit", signal: controller.signal,
      headers: { "User-Agent": "Biblr-TrendIntelligence/1.0" },
    });
    if (!response || response.redirected || (response.url && response.url !== url)) {
      failure("UNEXPECTED_RESPONSE");
    }
    if (response.status !== 200) failure("HTTP_STATUS");
    const type = response.headers?.get("content-type")?.split(";")[0].trim().toLowerCase();
    if (!["application/rss+xml", "application/xml", "text/xml"].includes(type)) {
      failure("UNEXPECTED_CONTENT_TYPE");
    }
    const length = response.headers?.get("content-length");
    if (length !== null && length !== undefined && (!/^\d+$/.test(length) || Number(length) > MAX_BYTES)) {
      failure("OVERSIZED");
    }
    if (!response.body) failure("EMPTY_BODY");
    reader = response.body.getReader();
    const chunks = [];
    let total = 0;
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      if (!(value instanceof Uint8Array)) failure("UNEXPECTED_RESPONSE");
      total += value.length;
      if (total > MAX_BYTES) failure("OVERSIZED");
      chunks.push(value);
    }
    if (total === 0) failure("EMPTY_BODY");
    const payload = new Uint8Array(total);
    let at = 0;
    for (const chunk of chunks) { payload.set(chunk, at); at += chunk.length; }
    return payload;
  } catch (error) {
    // Only a bounded enumerated reason, never raw URL/body/error logging.
    if (error instanceof CaptureFailure) throw error;
    failure("TRANSPORT_ERROR");
  } finally {
    clearTimeout(timer);
    // Stop reading promptly on any rejection; no second request.
    // Do not let cleanup itself mask the original bounded outcome.
    try {
      if (reader) { void reader.cancel().catch(() => {}); reader.releaseLock(); }
      else if (response?.body) void response.body.cancel().catch(() => {});
    } catch { /* no retry */ }
  }
}

function inSlot(at, scheduledTime) {
  return Number.isFinite(at) && at >= scheduledTime && at < scheduledTime + SLOT_GRACE_MS;
}
function timestamp(at) {
  return new Date(at).toISOString().replace(/\.\d{3}Z$/, "+00:00");
}

export async function collectWindow(controller, env, { transport, clock = Date.now, phase = "fixture" } = {}) {
  // The default remains the existing fixture protocol. Live phase is explicit.
  if (!["fixture", "pilot", "window"].includes(phase)) return "BLOCKED_PHASE";
  if (env?.WINDOW_ENABLED !== "true" || typeof transport !== "function") return "BLOCKED_DISABLED";
  let expected;
  try { expected = await windowPlan(env.WINDOW_START_UTC); } catch { return "BLOCKED_PLAN"; }
  if (env.WINDOW_PLAN_SHA256 !== expected.sha256) return "BLOCKED_PLAN";
  const scheduledTime = controller?.scheduledTime;
  if (!Number.isFinite(scheduledTime) || !inSlot(clock(), scheduledTime)) return "BLOCKED_SLOT";
  const slot = new Date(scheduledTime).toISOString();
  const slotIndex = expected.manifest.scheduled_slots_utc.indexOf(slot);
  if (slotIndex < 0) return "BLOCKED_SLOT";
  if ((phase === "pilot" && slotIndex !== 0) || (phase === "window" && slotIndex === 0)) {
    return "BLOCKED_PHASE";
  }

  const db = env.WINDOW_DB;
  const start = expected.manifest.window_start_utc;
  const end = expected.manifest.window_end_utc;
  // A single sealed window per intact database, never reset by changed env.
  changes(await db.prepare("INSERT INTO rss_window_plan VALUES (1, ?, ?, ?) ON CONFLICT(id) DO NOTHING")
    .bind(expected.sha256, start, end).run(), [0, 1]);
  const sealed = await db.prepare("SELECT plan_sha256, start_utc, end_utc FROM rss_window_plan WHERE id=1").first();
  if (sealed?.plan_sha256 !== expected.sha256 || sealed.start_utc !== start || sealed.end_utc !== end) {
    return "BLOCKED_WINDOW_SEAL";
  }

  const day = slot.slice(0, 10);
  if (phase !== "fixture") {
    // A failed or ambiguous reservation stops the real window, including
    // concurrent delivery while a capture is in progress. Never fill gaps
    // by retrying; the owner must privately review the actual receipt.
    const unsettled = await db.prepare(
      "SELECT COUNT(*) AS blocked FROM rss_window_reservations r LEFT JOIN rss_window_outcomes o ON r.day_utc=o.day_utc AND r.country=o.country WHERE o.status IS NULL OR o.status <> 'CAPTURED_RAW'").first();
    if (unsettled?.blocked !== 0) return "BLOCKED_PRIOR_OUTCOME";
    const prior = await db.prepare(
      "SELECT COUNT(*) AS captures FROM rss_window_outcomes WHERE day_utc < ? AND status='CAPTURED_RAW'")
      .bind(day).first();
    if (prior?.captures !== slotIndex * MARKETS.length) return "BLOCKED_PRIOR_COVERAGE";
  }
  for (const country of MARKETS) {
    if (!inSlot(clock(), scheduledTime)) return "BLOCKED_SLOT";
    const reserved = changes(await db.prepare(
      "INSERT INTO rss_window_reservations VALUES (?, ?, ?, ?, ?) ON CONFLICT(day_utc,country) DO NOTHING")
      .bind(day, country, slot, await requestDigest(country), expected.sha256).run(), [0, 1]);
    if (reserved === 0) {
      // In live mode no invocation may skip ahead to the second market.
      // This also handles two invocations racing before the initial check.
      if (phase !== "fixture") return "BLOCKED_DUPLICATE";
      continue; // Unresolved or complete both consume the attempt.
    }
    let payload, reason, collectedAt;
    try {
      if (!inSlot(clock(), scheduledTime)) failure("LATE_RESPONSE");
      payload = await readBounded(country, transport);
      const returnedAt = clock();
      if (!inSlot(returnedAt, scheduledTime)) failure("LATE_RESPONSE");
      collectedAt = timestamp(returnedAt);
    } catch (error) {
      if (!(error instanceof CaptureFailure)) throw error;
      reason = error.message;
    }
    // Any unconfirmed database mutation aborts the invocation; do not retry.
    if (reason) {
      changes(await db.prepare("INSERT INTO rss_window_outcomes VALUES (?, ?, 'FAILED', ?, NULL, NULL, NULL, NULL)")
        .bind(day, country, reason).run(), [1]);
      if (phase !== "fixture") return "WINDOW_STOPPED_FAILURE";
    } else {
      changes(await db.prepare("INSERT INTO rss_window_outcomes VALUES (?, ?, 'CAPTURED_RAW', NULL, ?, ?, ?, ?)")
        .bind(day, country, collectedAt, await digest(payload), payload.length, payload.buffer).run(), [1]);
    }
  }
  return "WINDOW_SLOT_PROCESSED";
}
