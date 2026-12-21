// Deterministic pre-write manifest matching Python rss_capture_review.
// The request digest is fixture metadata only; no request is performed.
export const runId = "rss-synthetic-schedule-v1";
const encoder = new TextEncoder();
const countries = ["BR", "US"];

export function validSlot(slot) {
  if (typeof slot !== "string" || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:00\.000Z$/.test(slot)) return false;
  const millis = Date.parse(slot);
  return Number.isFinite(millis) && new Date(millis).toISOString() === slot;
}

export async function digest(bytes) {
  const hash = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, "0")).join("");
}

export function requestUrl(country) {
  if (!countries.includes(country)) throw new Error("Unsupported RSS market");
  return "https://trends.google.com/trending/rss?geo=" + country;
}

export async function requestDigest(country) {
  return digest(encoder.encode(requestUrl(country)));
}

export async function plan(slot) {
  if (!validSlot(slot)) throw new Error("Invalid synthetic UTC slot");
  const captures = [];
  for (const country of countries) {
    const payload = encoder.encode("<rss><channel><item><title>Synthetic schedule " + country + "</title></item></channel></rss>");
    const entry = {
      country,
      collected_at_utc: slot.replace(".000Z", "+00:00"),
      request_sha256: await requestDigest(country),
      payload_sha256: await digest(payload),
      bytes: payload.byteLength,
    };
    captures.push({ entry, payload });
  }
  const manifest = JSON.stringify({
    schema_version: 1, kind: "trends.rss.capture-export",
    window_start_utc: slot.slice(0, 10), window_end_utc: slot.slice(0, 10),
    captures: captures.map(c => c.entry),
  });
  return { captures, manifest, manifestSha256: await digest(encoder.encode(manifest)) };
}
