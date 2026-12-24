export const GENESIS = "0".repeat(64);
export const CAPTURE_STREAM = "voice:capture";
export const CHARON_STREAM = "voice:charon";
export const MAX_AUDIO_BYTES = 30_000_000;
const HASH = /^[a-f0-9]{64}$/;
const ID = /^[A-Za-z0-9._:-]{1,160}$/;
const CAPTURE_KINDS = new Set(["initialize", "adopt", "verify-restored", "restore-attempt", "capture"]);
const DECISION_KINDS = new Set(["approve", "revoke", "denied"]);

export class AuthorityError extends Error {
  constructor(status, code, message, dispatchState = null) {
    super(message);
    this.status = status;
    this.code = code;
    this.dispatchState = dispatchState;
  }
}

// Only fixed diagnostic codes, never upstream body, headers, or exception text.
export class DeveloperTtsFailure extends Error {
  constructor(code) {
    const safe = /^(developer_http_[345][0-9]{2}|developer_transport_error|developer_fetch_binding|developer_timeout|developer_invalid_json|developer_invalid_audio|developer_invalid_wav|developer_disabled)$/.test(code)
      ? code : "developer_transport_error";
    super(safe);
    this.code = safe;
  }
}

function plainObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    && (Object.getPrototypeOf(value) === Object.prototype || Object.getPrototypeOf(value) === null);
}

function canonical(value) {
  if (value === null || typeof value === "string" || typeof value === "boolean") return value;
  if (typeof value === "number") {
    if (!Number.isFinite(value)) throw new AuthorityError(400, "invalid_json_number", "número JSON inválido");
    return value;
  }
  if (Array.isArray(value)) return value.map(canonical);
  if (!plainObject(value)) throw new AuthorityError(400, "invalid_json", "objeto JSON inválido");
  const out = Object.create(null);
  for (const key of Object.keys(value).sort()) out[key] = canonical(value[key]);
  return out;
}

export function canonicalJson(value) {
  return JSON.stringify(canonical(value));
}

export async function sha256Hex(bytes) {
  const data = typeof bytes === "string" ? new TextEncoder().encode(bytes) : bytes;
  const digest = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(digest)].map(x => x.toString(16).padStart(2, "0")).join("");
}

export async function eventDigest(sequence, previous, kind, actor, payload) {
  const raw = JSON.stringify([sequence, previous, kind, actor, canonical(payload)]);
  return sha256Hex(raw);
}

// JSON.parse silently accepts duplicate object keys. Approval records are pinned
// byte-for-byte, so duplicate keys must be rejected rather than interpreted.
export function parseJsonStrict(source) {
  let i = 0;
  const ws = () => { while (i < source.length && /\s/.test(source[i])) i++; };
  function stringToken() {
    const start = i;
    if (source[i++] !== '"') throw new SyntaxError("string expected");
    while (i < source.length) {
      const ch = source[i++];
      if (ch === '"') return JSON.parse(source.slice(start, i));
      if (ch === "\\") {
        if (i >= source.length) throw new SyntaxError("incomplete escape");
        const esc = source[i++];
        if (esc === "u") {
          if (!/^[0-9a-fA-F]{4}$/.test(source.slice(i, i + 4))) throw new SyntaxError("invalid unicode escape");
          i += 4;
        } else if (!'"\\/bfnrt'.includes(esc)) throw new SyntaxError("invalid escape");
      } else if (ch.charCodeAt(0) < 0x20) throw new SyntaxError("control character in string");
    }
    throw new SyntaxError("unterminated string");
  }
  function value() {
    ws();
    const ch = source[i];
    if (ch === '"') return stringToken();
    if (ch === "{") {
      i++;
      ws();
      const out = Object.create(null);
      const keys = new Set();
      if (source[i] === "}") { i++; return out; }
      while (i < source.length) {
        ws();
        const key = stringToken();
        if (keys.has(key)) throw new SyntaxError("duplicate object key");
        keys.add(key);
        ws();
        if (source[i++] !== ":") throw new SyntaxError("colon expected");
        out[key] = value();
        ws();
        const sep = source[i++];
        if (sep === "}") return out;
        if (sep !== ",") throw new SyntaxError("object separator expected");
      }
      throw new SyntaxError("unterminated object");
    }
    if (ch === "[") {
      i++;
      ws();
      const out = [];
      if (source[i] === "]") { i++; return out; }
      while (i < source.length) {
        out.push(value());
        ws();
        const sep = source[i++];
        if (sep === "]") return out;
        if (sep !== ",") throw new SyntaxError("array separator expected");
      }
      throw new SyntaxError("unterminated array");
    }
    const start = i;
    while (i < source.length && !/[\s,\]}]/.test(source[i])) i++;
    if (start === i) throw new SyntaxError("value expected");
    return JSON.parse(source.slice(start, i));
  }
  const result = value();
  ws();
  if (i !== source.length) throw new SyntaxError("trailing JSON data");
  return result;
}

function requireHash(value, label) {
  if (typeof value !== "string" || !HASH.test(value)) {
    throw new AuthorityError(400, "invalid_" + label, label + " inválido");
  }
}

function requireRequest(request) {
  if (!plainObject(request)) throw new AuthorityError(400, "invalid_request", "requisição Charon inválida");
  for (const [key, max] of [["operation_id",160],["pin",64],["reviewer",120],["provider",32],
    ["voice",80],["model",100],["reference_sha256",64],["purpose",80],["text",20000],["style",1000]]) {
    if (typeof request[key] !== "string" || request[key].length === 0 || request[key].length > max) {
      throw new AuthorityError(400, "invalid_request", "campo Charon inválido: " + key);
    }
  }
  if (request.route !== undefined && !["agent-platform","developer-free"].includes(request.route)) {
    throw new AuthorityError(403, "route_denied", "rota Charon inválida", "denied");
  }
  if (!ID.test(request.operation_id)) throw new AuthorityError(400, "invalid_operation_id", "ID de operação inválido");
  requireHash(request.pin, "pin");
  requireHash(request.reference_sha256, "reference_sha256");
  if (request.provider !== "gemini" || request.voice !== "Charon" || request.model !== "gemini-3.8-flash-tts" || request.purpose !== "episode_narration") {
    throw new AuthorityError(403, "scope_denied", "escopo Charon não autorizado", "denied");
  }
}

function activeDecision(events, pin) {
  const decisions = events.filter(e => e.kind === "approve" || e.kind === "revoke")
    .filter(e => e.payload && e.payload.pin === pin);
  if (decisions.length !== 1 || decisions[0].kind !== "approve") return null;
  return decisions[0];
}

function assertApprovalCurrent(approval, now) {
  let record;
  try { record = parseJsonStrict(approval.approval_json); }
  catch { throw new AuthorityError(503, "approval_corrupt", "registro externo de aprovação corrompido"); }
  const issued = Date.parse(record.approved_at);
  const expires = Date.parse(record.expires_at);
  if (approval.reviewer !== record.reviewer || !Number.isFinite(issued) || !Number.isFinite(expires)
      || issued > now || expires <= now) {
    throw new AuthorityError(403, "approval_expired", "aprovação Charon expirada ou inconsistente antes do despacho", "denied");
  }
  return record;
}

function isGeminiWavMonoPcm(audio, requiredRate) {
  if (!(audio instanceof Uint8Array) || audio.length < 46
      || new TextDecoder().decode(audio.subarray(0,4)) !== "RIFF"
      || new TextDecoder().decode(audio.subarray(8,12)) !== "WAVE"
      || new DataView(audio.buffer,audio.byteOffset,audio.byteLength).getUint32(4,true)+8 !== audio.length) return false;
  const view = new DataView(audio.buffer,audio.byteOffset,audio.byteLength);
  let offset = 12, format = false, samples = false;
  while (offset < audio.length) {
    if (audio.length - offset < 8) return false;
    const name = new TextDecoder().decode(audio.subarray(offset,offset+4));
    const size = view.getUint32(offset+4,true);
    const start = offset + 8, end = start + size;
    if (end + (size & 1) > audio.length) return false;
    if (name === "fmt ") {
      if (format || size !== 16) return false;
      const codec = view.getUint16(start,true), channels = view.getUint16(start+2,true);
      const rate = view.getUint32(start+4,true), byteRate = view.getUint32(start+8,true);
      const align = view.getUint16(start+12,true), bits = view.getUint16(start+14,true);
      if (codec !== 1 || channels !== 1 || rate !== requiredRate || byteRate !== requiredRate*2 || align !== 2 || bits !== 16) return false;
      format = true;
    } else if (name === "data") {
      if (!format || samples || size === 0 || size % 2 !== 0) return false;
      samples = true;
    }
    offset = end + (size & 1);
  }
  return offset === audio.length && format && samples;
}

function assertRole(role, allowed) {
  if (!allowed.includes(role)) throw new AuthorityError(403, "forbidden", "operação não autorizada", "denied");
}

function bytesToBase64(bytes) {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  }
  return btoa(binary);
}

function base64ToBytes(value) {
  const raw = atob(value);
  const bytes = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
  return bytes;
}

export function ttsEnabled(env) {
  if (env?.TTS_ENABLED !== "true") return false;
  const route = env.TTS_ROUTE ?? "agent-platform";
  if (route === "developer-free") {
    return env.TTS_BILLING_ACKNOWLEDGED === "false"
      && env.TTS_FREE_PROJECT_ACKNOWLEDGED === "I_VERIFIED_UNBILLED_GEMINI_PROJECT"
      && typeof env.GEMINI_API_KEY === "string" && env.GEMINI_API_KEY.trim().length > 0;
  }
  if (route !== "agent-platform"
      || env.TTS_BILLING_ACKNOWLEDGED !== "I_ACKNOWLEDGE_BILLABLE_TTS"
      || typeof env?.GCP_PROJECT_ID !== "string" || !/^[a-z][a-z0-9-]{4,28}[a-z0-9]$/.test(env.GCP_PROJECT_ID)
      || typeof env?.GOOGLE_SERVICE_ACCOUNT_JSON !== "string" || !env.GOOGLE_SERVICE_ACCOUNT_JSON) return false;
  try {
    const account = JSON.parse(env.GOOGLE_SERVICE_ACCOUNT_JSON);
    return plainObject(account)
      && typeof account.client_email === "string" && /^[^\s@]+@[^\s@]+$/.test(account.client_email)
      && typeof account.private_key === "string"
      && account.private_key.includes("-----BEGIN PRIVATE KEY-----")
      && account.private_key.includes("-----END PRIVATE KEY-----")
      && (account.token_uri === undefined || account.token_uri === "https://oauth2.googleapis.com/token");
  } catch {
    return false;
  }
}

export class AuthorityService {
  constructor(store, env = {}, transport = null, clock = () => Date.now(), tokenFactory = () => crypto.randomUUID()) {
    this.store = store;
    this.env = env;
    this.transport = transport;
    this.clock = clock;
    this.tokenFactory = tokenFactory;
  }

  async snapshot(stream) {
    if (![CAPTURE_STREAM, CHARON_STREAM].includes(stream)) {
      throw new AuthorityError(404, "stream_not_found", "fluxo de autoridade desconhecido");
    }
    const snap = this.store.transactionSync(() => this.store.snapshot(stream));
    let previous = GENESIS;
    for (let i = 0; i < snap.events.length; i++) {
      const event = snap.events[i];
      if (event.sequence !== i + 1 || event.previous !== previous
          || typeof event.actor !== "string" || !event.actor.trim() || !plainObject(event.payload)) {
        throw new AuthorityError(503, "history_invalid", "histórico externo inconsistente");
      }
      const digest = await eventDigest(event.sequence, event.previous, event.kind, event.actor, event.payload);
      if (digest !== event.digest) throw new AuthorityError(503, "history_invalid", "integridade do histórico externo reprovada");
      previous = digest;
    }
    if (previous !== snap.head || snap.sequence !== snap.events.length) {
      throw new AuthorityError(503, "history_invalid", "head do histórico externo inconsistente");
    }
    return snap;
  }

  async append(stream, expectedHead, kind, payload, role, actor) {
    if (typeof actor !== "string" || !actor.trim() || !plainObject(payload)) {
      throw new AuthorityError(400, "invalid_event", "evento de autoridade inválido");
    }
    if (stream === CAPTURE_STREAM) {
      assertRole(role, ["app"]);
      if (!CAPTURE_KINDS.has(kind)) throw new AuthorityError(403, "event_kind_denied", "tipo de evento de captura não permitido");
    } else if (stream === CHARON_STREAM) {
      if (!DECISION_KINDS.has(kind)) throw new AuthorityError(403, "event_kind_denied", "tipo de evento Charon não permitido");
      if (kind === "approve" || kind === "revoke") assertRole(role, ["reviewer"]);
      else assertRole(role, ["app"]);
    } else {
      throw new AuthorityError(404, "stream_not_found", "fluxo de autoridade desconhecido");
    }
    if (typeof expectedHead !== "string" || !HASH.test(expectedHead)) {
      throw new AuthorityError(400, "invalid_head", "head esperado inválido");
    }
    if (stream === CHARON_STREAM) {
      requireHash(payload.pin, "pin");
      if ((kind === "approve" || kind === "revoke")
          && (typeof payload.reference !== "string" || !payload.reference.trim() || payload.reference.length > 500)) {
        throw new AuthorityError(400, "invalid_decision_reference", "referência documental da decisão inválida");
      }
      if (kind === "approve") {
        const approval = this.store.getApproval(payload.pin);
        if (!approval || approval.reviewer !== actor) {
          throw new AuthorityError(403, "approval_not_registered", "registro de aprovação não provisionado para este revisor");
        }
        let record;
        try { record = parseJsonStrict(approval.approval_json); }
        catch { throw new AuthorityError(503, "approval_corrupt", "registro externo de aprovação corrompido"); }
        const expires = Date.parse(record.expires_at);
        if (!Number.isFinite(expires) || expires <= this.clock()) {
          throw new AuthorityError(403, "approval_expired", "aprovação Charon expirada antes da decisão", "denied");
        }
        const current = this.store.snapshot(stream).events;
        if (current.some(e => e.payload?.pin === payload.pin && (e.kind === "approve" || e.kind === "revoke"))) {
          throw new AuthorityError(409, "decision_exists", "decisão Charon já registrada");
        }
      }
      if (kind === "revoke") {
        const decision = activeDecision(this.store.snapshot(stream).events, payload.pin);
        if (!decision || decision.actor !== actor) {
          throw new AuthorityError(409, "invalid_transition", "não existe aprovação ativa deste revisor para revogar");
        }
      }
    }
    const before = await this.snapshot(stream);
    if (before.head !== expectedHead) throw new AuthorityError(409, "cas_conflict", "head da autoridade mudou; releia antes de tentar novamente");
    const sequence = before.sequence + 1;
    const digest = await eventDigest(sequence, expectedHead, kind, actor, payload);
    return this.store.transactionSync(() => {
      const current = this.store.snapshot(stream);
      if (current.head !== expectedHead || current.sequence !== before.sequence) {
        throw new AuthorityError(409, "cas_conflict", "head da autoridade mudou; releia antes de tentar novamente");
      }
      const event = {sequence, previous: expectedHead, kind, actor, payload, digest, created_at: new Date(this.clock()).toISOString()};
      this.store.appendEvent(stream, event);
      return event;
    });
  }

  async registerApproval(pin, approvalBytes, evidenceBytes, role, actor) {
    assertRole(role, ["reviewer"]);
    requireHash(pin, "pin");
    if (!(approvalBytes instanceof Uint8Array) || approvalBytes.length === 0 || approvalBytes.length > 65_536
        || !(evidenceBytes instanceof Uint8Array) || evidenceBytes.length === 0 || evidenceBytes.length > 2_000_000) {
      throw new AuthorityError(400, "invalid_evidence", "registro ou evidência Charon inválidos");
    }
    const actualPin = await sha256Hex(approvalBytes);
    if (actualPin !== pin) throw new AuthorityError(409, "pin_mismatch", "SHA-256 do registro de aprovação diverge");
    let approval;
    try { approval = parseJsonStrict(new TextDecoder("utf-8", {fatal:true}).decode(approvalBytes)); }
    catch { throw new AuthorityError(400, "invalid_approval", "registro de aprovação Charon inválido"); }
    if (!plainObject(approval)) throw new AuthorityError(400, "invalid_approval", "registro de aprovação Charon inválido");
    const evidenceHash = await sha256Hex(evidenceBytes);
    if (approval.evidence_sha256 !== evidenceHash || approval.profile !== "m-documentario-charon"
        || approval.provider !== "gemini" || approval.voice !== "Charon"
        || (approval.route !== undefined && !["agent-platform","developer-free"].includes(approval.route))
        || approval.purpose !== "episode_narration" || approval.reviewer !== actor
        || typeof approval.evidence_reference !== "string" || !approval.evidence_reference.trim()
        || !Array.isArray(approval.text_sha256) || !approval.text_sha256.length
        || approval.text_sha256.some(x => typeof x !== "string" || !HASH.test(x))) {
      throw new AuthorityError(403, "approval_scope_invalid", "escopo, revisor ou evidência da aprovação Charon inválidos");
    }
    const hasTimezone = value => typeof value === "string" && /(?:Z|[+-][0-9]{2}:[0-9]{2})$/i.test(value);
    const issued = Date.parse(approval.approved_at);
    const expires = Date.parse(approval.expires_at);
    if (!hasTimezone(approval.approved_at) || !hasTimezone(approval.expires_at)
        || !Number.isFinite(issued) || !Number.isFinite(expires)
        || issued > this.clock() || expires <= this.clock() || expires <= issued) {
      throw new AuthorityError(403, "approval_expired", "aprovação Charon fora da vigência", "denied");
    }
    return this.store.transactionSync(() => {
      const existing = this.store.getApproval(pin);
      const raw = new TextDecoder().decode(approvalBytes);
      if (existing) {
        if (existing.evidence_sha256 !== evidenceHash || existing.approval_json !== raw) {
          throw new AuthorityError(409, "approval_conflict", "registro de aprovação já existe com conteúdo divergente");
        }
        return {pin, registered:true, idempotent:true};
      }
      this.store.putApproval(pin, raw, evidenceHash,
        bytesToBase64(evidenceBytes), actor, new Date(this.clock()).toISOString());
      return {pin, registered:true, idempotent:false};
    });
  }

  async _validateRequest(request) {
    requireRequest(request);
    const scope = {
      operation_id: request.operation_id, pin: request.pin, reviewer: request.reviewer,
      provider: request.provider, voice: request.voice, model: request.model,
      reference_sha256: request.reference_sha256, purpose: request.purpose,
      text: request.text, style: request.style,
    };
    if (request.route !== undefined) scope.route = request.route;
    if ((request.route ?? "agent-platform") !== (this.env.TTS_ROUTE ?? "agent-platform")) {
      throw new AuthorityError(403, "route_denied", "rota Charon diverge do gateway", "denied");
    }
    const scopeHash = await sha256Hex(canonicalJson(scope));
    const textHash = await sha256Hex(request.text);
    const approval = this.store.getApproval(request.pin);
    if (!approval) throw new AuthorityError(403, "approval_missing", "registro de aprovação Charon ausente", "denied");
    const approvalBytes = new TextEncoder().encode(approval.approval_json);
    if (await sha256Hex(approvalBytes) !== request.pin) {
      throw new AuthorityError(503, "approval_corrupt", "pin do registro externo de aprovação diverge");
    }
    let evidenceBytes;
    try { evidenceBytes = base64ToBytes(approval.evidence_b64); }
    catch { throw new AuthorityError(503, "evidence_corrupt", "evidência externa de aprovação corrompida"); }
    if (await sha256Hex(evidenceBytes) !== approval.evidence_sha256) {
      throw new AuthorityError(503, "evidence_corrupt", "hash da evidência externa diverge");
    }
    let record;
    try { record = parseJsonStrict(approval.approval_json); }
    catch { throw new AuthorityError(503, "approval_corrupt", "registro externo de aprovação corrompido"); }
    const events = (await this.snapshot(CHARON_STREAM)).events;
    const decision = activeDecision(events, request.pin);
    if (!decision || decision.actor !== request.reviewer || decision.payload.pin !== request.pin) {
      throw new AuthorityError(403, "approval_revoked", "aprovação Charon ausente, revogada ou incompatível", "denied");
    }
    const scopeFields = {
      profile: "m-documentario-charon", provider: request.provider, voice: request.voice,
      model: request.model, reference_sha256: request.reference_sha256,
      purpose: request.purpose, reviewer: request.reviewer,
    };
    if (approval.reviewer !== record.reviewer
        || (record.route ?? "agent-platform") !== (request.route ?? "agent-platform")
        || Object.entries(scopeFields).some(([key, expected]) => record[key] !== expected)
        || !record.text_sha256.includes(textHash)
        || Date.parse(record.approved_at) > this.clock() || Date.parse(record.expires_at) <= this.clock()
        || record.evidence_sha256 !== approval.evidence_sha256) {
      throw new AuthorityError(403, "approval_scope_denied", "escopo ou vigência da aprovação Charon inválidos", "denied");
    }
    return {scopeHash, decisionDigest:decision.digest, approval};
  }

  _requireProductionTransport() {
    if (!ttsEnabled(this.env) || typeof this.transport !== "function") {
      throw new AuthorityError(503, "tts_gateway_disabled", "gateway TTS Charon permanece bloqueado; transporte não autorizado", "denied");
    }
  }

  async issueTicket(request, role) {
    assertRole(role, ["app"]);
    this._requireProductionTransport();
    const validated = await this._validateRequest(request);
    const token = this.tokenFactory();
    const tokenHash = await sha256Hex(token);
    const expiresAt = this.clock() / 1000 + 30;
    return this.store.transactionSync(() => {
      if (this.store.getOperation(request.operation_id)) {
        throw new AuthorityError(409, "operation_already_started", "operação já iniciada; reconciliação obrigatória", "uncertain");
      }
      assertApprovalCurrent(validated.approval, this.clock());
      const latest = this.store.snapshot(CHARON_STREAM).events;
      const decision = activeDecision(latest, request.pin);
      if (!decision || decision.digest !== validated.decisionDigest) {
        throw new AuthorityError(403, "approval_changed", "aprovação mudou antes da emissão do ticket", "denied");
      }
      this.store.supersedePendingTickets(request.operation_id);
      this.store.putTicket({token_hash:tokenHash, operation_id:request.operation_id,
        scope_sha256:validated.scopeHash, approval_digest:validated.decisionDigest,
        expires_at:expiresAt, status:"PENDING", created_at:new Date(this.clock()).toISOString()});
      return {token, scope_sha256:validated.scopeHash, expires_at:expiresAt};
    });
  }

  async dispatch(ticket, request, role) {
    assertRole(role, ["app"]);
    this._requireProductionTransport();
    if (!plainObject(ticket) || typeof ticket.token !== "string" || !ticket.token) {
      throw new AuthorityError(403, "invalid_ticket", "ticket Charon inválido", "denied");
    }
    const validated = await this._validateRequest(request);
    const tokenHash = await sha256Hex(ticket.token);
    this.store.transactionSync(() => {
      if (this.store.getOperation(request.operation_id)) {
        throw new AuthorityError(409, "operation_already_started", "operação já iniciada; reconciliação obrigatória", "uncertain");
      }
      const stored = this.store.getTicket(tokenHash);
      const nowMs = this.clock();
      const now = nowMs / 1000;
      assertApprovalCurrent(validated.approval, nowMs);
      if (!stored || stored.status !== "PENDING" || stored.operation_id !== request.operation_id
          || stored.scope_sha256 !== validated.scopeHash || stored.approval_digest !== validated.decisionDigest
          || stored.expires_at <= now || ticket.scope_sha256 !== stored.scope_sha256
          || ticket.expires_at !== stored.expires_at) {
        throw new AuthorityError(403, "ticket_denied", "ticket expirado, consumido ou incompatível", "denied");
      }
      const latest = this.store.snapshot(CHARON_STREAM).events;
      const decision = activeDecision(latest, request.pin);
      if (!decision || decision.digest !== stored.approval_digest) {
        throw new AuthorityError(403, "approval_changed", "aprovação revogada antes do início atômico", "denied");
      }
      this.store.consumeTicket(tokenHash);
      this.store.startOperation({operation_id:request.operation_id, scope_sha256:validated.scopeHash,
        approval_digest:decision.digest, provider:request.provider, model:request.model,
        status:"STARTED", started_at:new Date(this.clock()).toISOString()});
    });
    let result;
    try {
      result = await this.transport(request);
      if (!result || result.audio.length > MAX_AUDIO_BYTES || result.mime !== "audio/wav"
          || !isGeminiWavMonoPcm(result.audio, request.route === "developer-free" ? 24_000 : 48_000)) {
        if (request.route === "developer-free") throw new DeveloperTtsFailure("developer_invalid_wav");
        throw new Error("invalid Gemini route-specific mono PCM WAV response");
      }
    } catch (error) {
      const code = request.route === "developer-free" && error instanceof DeveloperTtsFailure
        ? new DeveloperTtsFailure(error.code).code : "provider_or_response_uncertain";
      this.store.transactionSync(() => this.store.markOperationUncertain(request.operation_id, code));
      throw new AuthorityError(502, "dispatch_uncertain", "resultado TTS incerto; não repetir automaticamente", "uncertain");
    }
    const audioHash = await sha256Hex(result.audio);
    this.store.transactionSync(() => this.store.completeOperation(request.operation_id, audioHash, result.audio.length,
      new Date(this.clock()).toISOString()));
    return {audio:result.audio, mime:"audio/wav", audio_sha256:audioHash};
  }

  operationStatus(operationId, role) {
    assertRole(role, ["app"]);
    if (typeof operationId !== "string" || !ID.test(operationId)) {
      throw new AuthorityError(400, "invalid_operation_id", "ID de operação inválido");
    }
    const operation = this.store.getOperation(operationId);
    if (!operation) return {operation_id:operationId, status:"NOT_FOUND"};
    return operation;
  }
}
