import { DurableObject } from "cloudflare:workers";
import { AuthorityService, AuthorityError, CAPTURE_STREAM, CHARON_STREAM, parseJsonStrict, ttsEnabled } from "./authority-core.mjs";
import { generateDeveloperTts, probeDeveloperTts } from "./gemini-developer.mjs";

const SCHEMA = [
"CREATE TABLE IF NOT EXISTS streams (stream TEXT PRIMARY KEY, sequence INTEGER NOT NULL, head TEXT NOT NULL)",
"CREATE TABLE IF NOT EXISTS events (stream TEXT NOT NULL, sequence INTEGER NOT NULL, previous TEXT NOT NULL, kind TEXT NOT NULL, actor TEXT NOT NULL, payload_json TEXT NOT NULL, digest TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY(stream, sequence))",
"CREATE TABLE IF NOT EXISTS approvals (pin TEXT PRIMARY KEY, approval_json TEXT NOT NULL, evidence_sha256 TEXT NOT NULL, evidence_b64 TEXT NOT NULL, reviewer TEXT NOT NULL, registered_at TEXT NOT NULL)",
"CREATE TABLE IF NOT EXISTS tickets (token_hash TEXT PRIMARY KEY, operation_id TEXT NOT NULL, scope_sha256 TEXT NOT NULL, approval_digest TEXT NOT NULL, expires_at REAL NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL)",
"CREATE INDEX IF NOT EXISTS idx_tickets_operation ON tickets(operation_id, status)",
"CREATE TABLE IF NOT EXISTS operations (operation_id TEXT PRIMARY KEY, scope_sha256 TEXT NOT NULL, approval_digest TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL, completed_at TEXT, audio_sha256 TEXT, audio_bytes INTEGER, failure_code TEXT)"
].join(";\n") + ";";

function json(data, status = 200, headers = {}) {
  return new Response(JSON.stringify(data), {
    status, headers: { "Content-Type":"application/json; charset=utf-8", "Cache-Control":"no-store", ...headers },
  });
}

async function readJson(request, maxBytes = 3_000_000) {
  const bytes = new Uint8Array(await request.arrayBuffer());
  if (!bytes.length || bytes.length > maxBytes) throw new AuthorityError(413, "body_too_large", "corpo da requisição vazio ou acima do limite");
  try {
    const text = new TextDecoder("utf-8", {fatal:true}).decode(bytes);
    return parseJsonStrict(text);
  } catch {
    throw new AuthorityError(400, "invalid_json", "JSON inválido");
  }
}

function decodeBase64(value, maxBytes) {
  if (typeof value !== "string" || value.length > Math.ceil(maxBytes * 4 / 3) + 8) {
    throw new AuthorityError(413, "evidence_too_large", "evidência acima do limite");
  }
  try {
    const raw = atob(value);
    if (!raw.length || raw.length > maxBytes) throw new Error("size");
    const out = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
    return out;
  } catch {
    throw new AuthorityError(400, "invalid_base64", "evidência codificada inválida");
  }
}

class SqlAuthorityStore {
  constructor(storage) {
    this.storage = storage;
    this.sql = storage.sql;
  }
  transactionSync(fn) { return this.storage.transactionSync(fn); }
  snapshot(stream) {
    const state = this.sql.exec("SELECT sequence, head FROM streams WHERE stream = ?", stream).toArray()[0];
    const rows = this.sql.exec(
      "SELECT sequence, previous, kind, actor, payload_json, digest, created_at FROM events WHERE stream = ? ORDER BY sequence",
      stream,
    ).toArray();
    return {
      sequence: state ? state.sequence : 0,
      head: state ? state.head : "0".repeat(64),
      events: rows.map(row => ({
        sequence:row.sequence, previous:row.previous, kind:row.kind, actor:row.actor,
        payload:JSON.parse(row.payload_json), digest:row.digest, created_at:row.created_at,
      })),
    };
  }
  appendEvent(stream, event) {
    this.sql.exec(
      "INSERT INTO events(stream,sequence,previous,kind,actor,payload_json,digest,created_at) VALUES(?,?,?,?,?,?,?,?)",
      stream, event.sequence, event.previous, event.kind, event.actor,
      JSON.stringify(event.payload), event.digest, event.created_at,
    );
    this.sql.exec(
      "INSERT INTO streams(stream,sequence,head) VALUES(?,?,?) ON CONFLICT(stream) DO UPDATE SET sequence=excluded.sequence, head=excluded.head",
      stream, event.sequence, event.digest,
    );
  }
  getApproval(pin) {
    return this.sql.exec(
      "SELECT approval_json,evidence_sha256,evidence_b64,reviewer,registered_at FROM approvals WHERE pin = ?", pin,
    ).toArray()[0] || null;
  }
  putApproval(pin, approvalJson, evidenceHash, evidenceB64, reviewer, registeredAt) {
    this.sql.exec(
      "INSERT INTO approvals(pin,approval_json,evidence_sha256,evidence_b64,reviewer,registered_at) VALUES(?,?,?,?,?,?)",
      pin, approvalJson, evidenceHash, evidenceB64, reviewer, registeredAt,
    );
  }
  getTicket(tokenHash) {
    return this.sql.exec(
      "SELECT token_hash,operation_id,scope_sha256,approval_digest,expires_at,status,created_at FROM tickets WHERE token_hash = ?",
      tokenHash,
    ).toArray()[0] || null;
  }
  supersedePendingTickets(operationId) {
    this.sql.exec("UPDATE tickets SET status='SUPERSEDED' WHERE operation_id=? AND status='PENDING'", operationId);
  }
  putTicket(ticket) {
    this.sql.exec(
      "INSERT INTO tickets(token_hash,operation_id,scope_sha256,approval_digest,expires_at,status,created_at) VALUES(?,?,?,?,?,?,?)",
      ticket.token_hash, ticket.operation_id, ticket.scope_sha256, ticket.approval_digest,
      ticket.expires_at, ticket.status, ticket.created_at,
    );
  }
  consumeTicket(tokenHash) {
    this.sql.exec("UPDATE tickets SET status='CONSUMED' WHERE token_hash=? AND status='PENDING'", tokenHash);
  }
  getOperation(operationId) {
    return this.sql.exec(
      "SELECT operation_id,scope_sha256,approval_digest,provider,model,status,started_at,completed_at,audio_sha256,audio_bytes,failure_code FROM operations WHERE operation_id=?",
      operationId,
    ).toArray()[0] || null;
  }
  startOperation(op) {
    this.sql.exec(
      "INSERT INTO operations(operation_id,scope_sha256,approval_digest,provider,model,status,started_at) VALUES(?,?,?,?,?,?,?)",
      op.operation_id, op.scope_sha256, op.approval_digest, op.provider, op.model, op.status, op.started_at,
    );
  }
  markOperationUncertain(operationId, failureCode) {
    this.sql.exec(
      "UPDATE operations SET status='UNCERTAIN',failure_code=? WHERE operation_id=? AND status='STARTED'",
      failureCode, operationId,
    );
  }
  completeOperation(operationId, audioHash, audioBytes, completedAt) {
    this.sql.exec(
      "UPDATE operations SET status='COMPLETED',audio_sha256=?,audio_bytes=?,completed_at=? WHERE operation_id=? AND status='STARTED'",
      audioHash, audioBytes, completedAt, operationId,
    );
  }
}

function bytesToBase64(bytes) {
  let binary = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(binary);
}

function base64Url(bytes) {
  return bytesToBase64(bytes).replace(/=/g, "").replace(/\+/g, "-").replace(/\//g, "_");
}

function pemBytes(pem) {
  const body = pem.replace(/-----BEGIN PRIVATE KEY-----|-----END PRIVATE KEY-----|\s/g, "");
  const raw = atob(body);
  const out = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
  return out.buffer;
}

async function googleAccessToken(serviceAccount) {
  const now = Math.floor(Date.now() / 1000);
  const header = base64Url(new TextEncoder().encode(JSON.stringify({alg:"RS256",typ:"JWT"})));
  const claims = base64Url(new TextEncoder().encode(JSON.stringify({
    iss:serviceAccount.client_email,
    scope:"https://www.googleapis.com/auth/cloud-platform",
    aud:serviceAccount.token_uri || "https://oauth2.googleapis.com/token",
    iat:now, exp:now + 3600,
  })));
  const unsigned = header + "." + claims;
  const key = await crypto.subtle.importKey(
    "pkcs8", pemBytes(serviceAccount.private_key),
    {name:"RSASSA-PKCS1-v1_5",hash:"SHA-256"}, false, ["sign"],
  );
  const signature = new Uint8Array(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", key, new TextEncoder().encode(unsigned)));
  const assertion = unsigned + "." + base64Url(signature);
  const response = await fetch(serviceAccount.token_uri || "https://oauth2.googleapis.com/token", {
    method:"POST", headers:{"Content-Type":"application/x-www-form-urlencoded"},
    body:new URLSearchParams({
      grant_type:"urn:ietf:params:oauth:grant-type:jwt-bearer", assertion,
    }),
    signal:AbortSignal.timeout(20_000),
  });
  if (!response.ok) throw new Error("Google OAuth exchange failed");
  const data = await response.json();
  if (typeof data.access_token !== "string" || !data.access_token) throw new Error("Google OAuth token missing");
  return data.access_token;
}

async function generateGeminiTts(request, env) {
  if (!ttsEnabled(env)) throw new Error("TTS transport disabled");
  if (env.TTS_ROUTE === "developer-free") return generateDeveloperTts(request, env);
  let serviceAccount;
  try { serviceAccount = JSON.parse(env.GOOGLE_SERVICE_ACCOUNT_JSON); }
  catch { throw new Error("Google service account configuration invalid"); }
  if (!serviceAccount.client_email || !serviceAccount.private_key || !env.GCP_PROJECT_ID) {
    throw new Error("Google service account configuration incomplete");
  }
  const token = await googleAccessToken(serviceAccount);
  const model = encodeURIComponent(request.model);
  const project = encodeURIComponent(env.GCP_PROJECT_ID);
  const url = "https://aiplatform.googleapis.com/v1/projects/" + project
    + "/locations/global/publishers/google/models/" + model + ":generateContent";
  const response = await fetch(url, {
    method:"POST",
    headers:{"Authorization":"Bearer " + token, "Content-Type":"application/json"},
    body:JSON.stringify({
      contents:[{role:"user",parts:[{text:request.text,speechMetadata:{style:request.style}}]}],
      generationConfig:{
        responseModalities:["AUDIO"],
        responseFormat:[{audio:{mimeType:"AUDIO_WAV",sampleRate:48000}}],
        speechConfig:{voiceConfig:{voice:request.voice}},
      },
    }),
    signal:AbortSignal.timeout(90_000),
  });
  if (!response.ok) throw new Error("Gemini TTS provider request failed");
  const data = await response.json();
  const audioPart = data?.candidates?.[0]?.content?.parts?.find(part => part?.inlineData?.data);
  const encoded = audioPart?.inlineData?.data;
  if (typeof encoded !== "string" || (audioPart.inlineData.mimeType && audioPart.inlineData.mimeType !== "audio/wav")) {
    throw new Error("Gemini TTS response has no valid WAV audio");
  }
  const raw = atob(encoded);
  if (!raw.length || raw.length > 30_000_000) throw new Error("Gemini TTS audio size invalid");
  const audio = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) audio[i] = raw.charCodeAt(i);
  return {audio,mime:"audio/wav"};
}

export class VoiceAuthorityDO extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.ctx.storage.sql.exec(SCHEMA);
    const store = new SqlAuthorityStore(ctx.storage);
    this.service = new AuthorityService(store, env, request => generateGeminiTts(request, env));
  }

  async fetch(request) {
    const role = request.headers.get("x-authority-role");
    const actor = request.headers.get("x-authority-actor") || "";
    const url = new URL(request.url);
    const path = url.pathname;
    try {
      if (request.method === "GET" && path === "/v1/charon/developer-preflight") {
        if (role !== "app") return json({error:"forbidden"},403);
        return json(await probeDeveloperTts(this.service.env));
      }
      if (request.method === "GET" && path === "/v1/streams/capture/snapshot") {
        return json(await this.service.snapshot(CAPTURE_STREAM));
      }
      if (request.method === "GET" && path === "/v1/streams/charon/snapshot") {
        return json(await this.service.snapshot(CHARON_STREAM));
      }
      const streamMatch = path.match(/^\/v1\/streams\/(capture|charon)\/events$/);
      if (request.method === "POST" && streamMatch) {
        const body = await readJson(request, 100_000);
        const stream = streamMatch[1] === "capture" ? CAPTURE_STREAM : CHARON_STREAM;
        const event = await this.service.append(stream, body.expected_head, body.kind, body.payload, role, actor);
        return json(event, 201);
      }
      const approvalMatch = path.match(/^\/v1\/charon\/approvals\/([a-f0-9]{64})$/);
      if (request.method === "PUT" && approvalMatch) {
        const body = await readJson(request, 3_000_000);
        const result = await this.service.registerApproval(
          approvalMatch[1], decodeBase64(body.approval_b64,65_536),
          decodeBase64(body.evidence_b64,2_000_000), role, actor,
        );
        return json(result, 201);
      }
      if (request.method === "POST" && path === "/v1/charon/tickets") {
        const requestBody = await readJson(request, 100_000);
        return json(await this.service.issueTicket(requestBody, role), 201);
      }
      if (request.method === "POST" && path === "/v1/charon/dispatch") {
        const body = await readJson(request, 100_000);
        const result = await this.service.dispatch(body.ticket, body.request, role);
        return new Response(result.audio, {
          status:200,
          headers:{
            "Content-Type":result.mime,
            "Cache-Control":"no-store",
            "X-Charon-Operation-Id":body.request.operation_id,
            "X-Charon-Audio-SHA256":result.audio_sha256,
          },
        });
      }
      const operationMatch = path.match(/^\/v1\/charon\/operations\/([A-Za-z0-9._:-]{1,160})$/);
      if (request.method === "GET" && operationMatch) {
        return json(this.service.operationStatus(operationMatch[1], role));
      }
      return json({error:"not_found",message:"rota não encontrada"},404);
    } catch (error) {
      if (error instanceof AuthorityError) {
        return json({error:error.code,message:error.message,dispatch_state:error.dispatchState},error.status,
          error.dispatchState ? {"X-Charon-Dispatch-State":error.dispatchState} : {});
      }
      return json({error:"internal_error",message:"falha interna da autoridade externa"},500);
    }
  }
}

async function tokenMatches(token, expectedHash) {
  if (typeof token !== "string" || !token || typeof expectedHash !== "string" || !/^[a-f0-9]{64}$/.test(expectedHash)) return false;
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(token)));
  const actual = [...digest].map(x=>x.toString(16).padStart(2,"0")).join("");
  let diff = actual.length ^ expectedHash.length;
  for (let i=0;i<Math.max(actual.length,expectedHash.length);i++) {
    diff |= (actual.charCodeAt(i) || 0) ^ (expectedHash.charCodeAt(i) || 0);
  }
  return diff === 0;
}

async function authenticate(request, env) {
  const header = request.headers.get("Authorization") || "";
  if (!header.startsWith("Bearer ") || header.length <= 7) return null;
  const token = header.slice(7);
  if (env.REVIEWER_TOKEN_SHA256 && env.APP_TOKEN_SHA256 && env.REVIEWER_TOKEN_SHA256 === env.APP_TOKEN_SHA256) return null;
  if (await tokenMatches(token,env.REVIEWER_TOKEN_SHA256)) return "reviewer";
  if (await tokenMatches(token,env.APP_TOKEN_SHA256)) return "app";
  return null;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/healthz") {
      return json({status:"ok",service:"biblr-charon-authority",version:1,
        tts_enabled:ttsEnabled(env)});
    }
    const role = await authenticate(request,env);
    if (!role) return json({error:"unauthorized",message:"credencial inválida"},401);
    if (!env.AUTHORITY) return json({error:"not_configured",message:"namespace da autoridade não provisionado"},503);
    if (role === "reviewer" && !env.REVIEWER_ID) return json({error:"not_configured",message:"identidade do revisor não provisionada"},503);
    const id = env.AUTHORITY.idFromName("biblr-voice-authority-v1");
    const stub = env.AUTHORITY.get(id);
    const headers = new Headers(request.headers);
    headers.set("x-authority-role",role);
    headers.set("x-authority-actor",role === "reviewer" ? env.REVIEWER_ID : "biblr-service");
    return stub.fetch(new Request(request,{headers}));
  },
};
