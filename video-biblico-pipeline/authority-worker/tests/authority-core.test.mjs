import test from "node:test";
import assert from "node:assert/strict";
import {
  AuthorityService, AuthorityError, GENESIS, CAPTURE_STREAM, CHARON_STREAM, sha256Hex, ttsEnabled,
} from "../src/authority-core.mjs";

const NOW = Date.parse("2026-12-16T21:00:00.000Z");

class MemoryStore {
  constructor() {
    this.state = {streams:{}, approvals:{}, tickets:{}, operations:{}};
  }
  transactionSync(fn) {
    const before = structuredClone(this.state);
    try { return fn(); }
    catch (error) { this.state = before; throw error; }
  }
  snapshot(stream) {
    const events = this.state.streams[stream] || [];
    return {
      sequence:events.length,
      head:events.length ? events[events.length - 1].digest : GENESIS,
      events:structuredClone(events),
    };
  }
  appendEvent(stream, event) {
    (this.state.streams[stream] ||= []).push(structuredClone(event));
  }
  getApproval(pin) { return this.state.approvals[pin] || null; }
  putApproval(pin, approval_json, evidence_sha256, evidence_b64, reviewer, registered_at) {
    this.state.approvals[pin] = {approval_json,evidence_sha256,evidence_b64,reviewer,registered_at};
  }
  getTicket(token_hash) { return this.state.tickets[token_hash] || null; }
  supersedePendingTickets(operation_id) {
    for (const ticket of Object.values(this.state.tickets)) {
      if (ticket.operation_id === operation_id && ticket.status === "PENDING") ticket.status = "SUPERSEDED";
    }
  }
  putTicket(ticket) { this.state.tickets[ticket.token_hash] = structuredClone(ticket); }
  consumeTicket(token_hash) { this.state.tickets[token_hash].status = "CONSUMED"; }
  getOperation(operation_id) { return this.state.operations[operation_id] || null; }
  startOperation(operation) { this.state.operations[operation.operation_id] = structuredClone(operation); }
  markOperationUncertain(operation_id, failure_code) {
    const row = this.state.operations[operation_id];
    if (row?.status === "STARTED") { row.status = "UNCERTAIN"; row.failure_code = failure_code; }
  }
  completeOperation(operation_id, audio_sha256, audio_bytes, completed_at) {
    const row = this.state.operations[operation_id];
    if (row?.status === "STARTED") {
      Object.assign(row,{status:"COMPLETED",audio_sha256,audio_bytes,completed_at});
    }
  }
}

function makeWav({sampleRate=48_000,channels=1,bits=16}={}) {
  const bytes = new Uint8Array(46);
  const view = new DataView(bytes.buffer);
  bytes.set(new TextEncoder().encode("RIFF"),0);
  view.setUint32(4,38,true);
  bytes.set(new TextEncoder().encode("WAVE"),8);
  bytes.set(new TextEncoder().encode("fmt "),12);
  view.setUint32(16,16,true);
  view.setUint16(20,1,true);
  view.setUint16(22,channels,true);
  view.setUint32(24,sampleRate,true);
  view.setUint32(28,sampleRate*channels*(bits/8),true);
  view.setUint16(32,channels*(bits/8),true);
  view.setUint16(34,bits,true);
  bytes.set(new TextEncoder().encode("data"),36);
  view.setUint32(40,2,true);
  view.setUint16(44,0,true);
  return bytes;
}

async function setup({transport = async () => ({audio:makeWav(),mime:"audio/wav"}), enabled = true, overrideEnv = null, approvalRoute = null, requestRoute = null, expiresAt = "2026-12-17T20:00:00.000Z"} = {}) {
  const store = new MemoryStore();
  let now = NOW;
  let sequence = 0;
  const env = enabled ? {
    TTS_ENABLED:"true", TTS_BILLING_ACKNOWLEDGED:"I_ACKNOWLEDGE_BILLABLE_TTS",
    GCP_PROJECT_ID:"synthetic-project", GOOGLE_SERVICE_ACCOUNT_JSON:JSON.stringify({client_email:"ci@example.iam.gserviceaccount.com",private_key:"-----BEGIN PRIVATE KEY-----\\nsynthetic\\n-----END PRIVATE KEY-----"}),
  } : {};
  const service = new AuthorityService(store,overrideEnv ?? env,transport,()=>now,()=>"ticket-" + (++sequence));
  const text = "Narração de teste aprovada.";
  const evidence = new TextEncoder().encode("evidência sintética de direitos");
  const approval = {
    profile:"m-documentario-charon", provider:"gemini", voice:"Charon",
    model:"gemini-3.8-flash-tts", purpose:"episode_narration",
    reference_sha256:"a".repeat(64), reviewer:"owner-reviewer",
    approved_at:"2026-12-16T20:00:00.000Z", expires_at:expiresAt,
    evidence_reference:"fixture://rights-record",
    evidence_sha256:await sha256Hex(evidence),
    text_sha256:[await sha256Hex(text)],
  };
  if (approvalRoute !== null) approval.route = approvalRoute;
  const approvalBytes = new TextEncoder().encode(JSON.stringify(approval));
  const pin = await sha256Hex(approvalBytes);
  await service.registerApproval(pin,approvalBytes,evidence,"reviewer","owner-reviewer");
  const snap = await service.snapshot(CHARON_STREAM);
  await service.append(CHARON_STREAM,snap.head,"approve",{pin,reference:"fixture://approval"},"reviewer","owner-reviewer");
  const request = {
    operation_id:"DSS001-scene-001",
    pin, reviewer:"owner-reviewer", provider:"gemini", voice:"Charon",
    model:"gemini-3.8-flash-tts", reference_sha256:"a".repeat(64),
    purpose:"episode_narration", text, style:"documentário, pausado",
  };
  if (requestRoute !== null) request.route = requestRoute;
  return {service,store,request,pin,setNow:value=>{now=value;}};
}

test("append-only event chain verifies and rejects stale compare-and-swap heads", async () => {
  const {service} = await setup({enabled:false});
  const first = await service.snapshot(CAPTURE_STREAM);
  const event = await service.append(CAPTURE_STREAM,first.head,"initialize",
    {history_sha256:"b".repeat(64)},"app","biblr-service");
  assert.equal(event.sequence,1);
  assert.equal((await service.snapshot(CAPTURE_STREAM)).head,event.digest);
  await assert.rejects(
    service.append(CAPTURE_STREAM,GENESIS,"adopt",{history_sha256:"c".repeat(64)},"app","biblr-service"),
    error => error instanceof AuthorityError && error.status === 409,
  );
});

test("capture stream cannot be written by reviewer and decision stream cannot be written by app", async () => {
  const {service,pin} = await setup({enabled:false});
  let snap = await service.snapshot(CAPTURE_STREAM);
  await assert.rejects(service.append(CAPTURE_STREAM,snap.head,"initialize",{},"reviewer","owner-reviewer"),
    error => error.status === 403);
  snap = await service.snapshot(CHARON_STREAM);
  await assert.rejects(service.append(CHARON_STREAM,snap.head,"approve",{pin,reference:"x"},"app","biblr-service"),
    error => error.status === 403);
});

test("approval upload rejects changed pin, duplicate JSON keys and changed evidence", async () => {
  const store = new MemoryStore();
  const service = new AuthorityService(store,{},null,()=>NOW);
  const evidence = new TextEncoder().encode("evidence");
  const raw = new TextEncoder().encode('{"profile":"x","profile":"y"}');
  const pin = await sha256Hex(raw);
  await assert.rejects(service.registerApproval(pin,raw,evidence,"reviewer","owner-reviewer"),
    error => error.status === 400);
  await assert.rejects(service.registerApproval("0".repeat(64),raw,evidence,"reviewer","owner-reviewer"),
    error => error.code === "pin_mismatch");
});

test("ticket issuance rechecks approval expiry inside the atomic transaction", async () => {
  const {service,store,request,setNow} = await setup({
    expiresAt:new Date(NOW + 1_000).toISOString(),
  });
  service.tokenFactory = () => {
    setNow(NOW + 2_000);
    return "ticket-issued-after-expiry";
  };
  await assert.rejects(service.issueTicket(request,"app"),
    error => error instanceof AuthorityError && error.code === "approval_expired");
  assert.equal(Object.keys(store.state.tickets).length,0);
});

test("dispatch rechecks approval expiry atomically even while the ticket remains valid", async () => {
  let transportCalls = 0;
  const {service,store,request} = await setup({
    expiresAt:new Date(NOW + 1_000).toISOString(),
    transport:async()=>{transportCalls++;return {audio:makeWav(),mime:"audio/wav"};},
  });
  const ticket = await service.issueTicket(request,"app");
  let clockCalls = 0;
  service.clock = () => (++clockCalls <= 2 ? NOW : NOW + 2_000);
  await assert.rejects(service.dispatch(ticket,request,"app"),
    error => error instanceof AuthorityError && error.code === "approval_expired");
  assert.equal(transportCalls,0);
  assert.equal(store.getOperation(request.operation_id),null);
});

test("approval and evidence bytes are re-hashed before a dispatch ticket is issued", async () => {
  const {service,store,request,pin} = await setup();
  store.state.approvals[pin].evidence_b64 = "ZmFrZS1ldmlkZW5jZQ==";
  await assert.rejects(service.issueTicket(request,"app"),
    error => error.status === 503 && error.code === "evidence_corrupt");
});

test("TTS remains blocked unless both explicit gates and Google credentials are configured", async () => {
  let calls = 0;
  const {service,store,request} = await setup({enabled:false,transport:async()=>{calls++;return {audio:makeWav(),mime:"audio/wav"};}});
  await assert.rejects(service.issueTicket(request,"app"),error=>error.status===503&&error.dispatchState==="denied");
  const wrongPhrase = new AuthorityService(store,{
    TTS_ENABLED:"true",TTS_BILLING_ACKNOWLEDGED:"true",
    GCP_PROJECT_ID:"synthetic-project",GOOGLE_SERVICE_ACCOUNT_JSON:"{}",
  },async()=>{calls++;return {audio:makeWav(),mime:"audio/wav"};},()=>NOW);
  await assert.rejects(wrongPhrase.issueTicket(request,"app"),error=>error.status===503&&error.dispatchState==="denied");
  const malformedCredentials = new AuthorityService(store,{
    TTS_ENABLED:"true",TTS_BILLING_ACKNOWLEDGED:"I_ACKNOWLEDGE_BILLABLE_TTS",
    GCP_PROJECT_ID:"synthetic-project",GOOGLE_SERVICE_ACCOUNT_JSON:"{}",
  },async()=>{calls++;return {audio:makeWav(),mime:"audio/wav"};},()=>NOW);
  await assert.rejects(malformedCredentials.issueTicket(request,"app"),
    error=>error.status===503&&error.dispatchState==="denied");
  assert.equal(calls,0);
});

test("Gemini service-account OAuth token URI is pinned to Google's endpoint", () => {
  const base = {
    TTS_ENABLED:"true",
    TTS_BILLING_ACKNOWLEDGED:"I_ACKNOWLEDGE_BILLABLE_TTS",
    GCP_PROJECT_ID:"synthetic-project",
    GOOGLE_SERVICE_ACCOUNT_JSON:JSON.stringify({
      client_email:"ci@example.iam.gserviceaccount.com",
      private_key:"-----BEGIN PRIVATE KEY-----\\nsynthetic\\n-----END PRIVATE KEY-----",
    }),
  };
  assert.equal(ttsEnabled(base),true);
  const redirected = {
    ...base,
    GOOGLE_SERVICE_ACCOUNT_JSON:JSON.stringify({
      client_email:"ci@example.iam.gserviceaccount.com",
      private_key:"-----BEGIN PRIVATE KEY-----\\nsynthetic\\n-----END PRIVATE KEY-----",
      token_uri:"https://attacker.example/token",
    }),
  };
  assert.equal(ttsEnabled(redirected),false);
});

test("Charon dispatch rejects any model outside the approved Gemini TTS model", async () => {
  let calls = 0;
  const {service,request} = await setup({
    transport:async()=>{calls++;return {audio:makeWav(),mime:"audio/wav"};},
  });
  await assert.rejects(
    service.issueTicket({...request,model:"gemini-3.8-flash-preview"},"app"),
    error=>error instanceof AuthorityError && error.code==="scope_denied",
  );
  assert.equal(calls,0);
});

test("dispatch rejects audio outside the exact 48 kHz mono PCM WAV contract", async () => {
  for (const invalid of [
    makeWav({sampleRate:24_000}),
    makeWav({channels:2}),
    makeWav({bits:8}),
  ]) {
    const {service,store,request} = await setup({
      transport:async()=>({audio:invalid,mime:"audio/wav"}),
    });
    const ticket = await service.issueTicket(request,"app");
    await assert.rejects(service.dispatch(ticket,request,"app"),
      error => error instanceof AuthorityError && error.dispatchState === "uncertain");
    assert.equal(store.getOperation(request.operation_id).status,"UNCERTAIN");
  }
});

test("dispatch is single-use and records a completed audio digest", async () => {
  const {service,request} = await setup();
  const ticket = await service.issueTicket(request,"app");
  const result = await service.dispatch(ticket,request,"app");
  assert.equal(result.mime,"audio/wav");
  assert.equal(result.audio.length,46);
  assert.equal(service.operationStatus(request.operation_id,"app").status,"COMPLETED");
  await assert.rejects(service.issueTicket(request,"app"),error=>error.dispatchState==="uncertain");
  await assert.rejects(service.dispatch(ticket,request,"app"),error=>error.dispatchState==="uncertain");
});

test("revocation confirmed before ticket consumption blocks dispatch", async () => {
  let calls = 0;
  const {service,request,pin} = await setup({transport:async()=>{calls++;return {audio:makeWav(),mime:"audio/wav"};}});
  const ticket = await service.issueTicket(request,"app");
  const snap = await service.snapshot(CHARON_STREAM);
  await service.append(CHARON_STREAM,snap.head,"revoke",{pin,reference:"fixture://revocation"},"reviewer","owner-reviewer");
  await assert.rejects(service.dispatch(ticket,request,"app"),error=>error.status===403);
  assert.equal(calls,0);
  assert.equal(service.operationStatus(request.operation_id,"app").status,"NOT_FOUND");
});

test("STARTED linearizes before a later revocation; the in-flight operation is not replayed", async () => {
  let enter;
  let release;
  const started = new Promise(resolve=>{enter=resolve;});
  const gate = new Promise(resolve=>{release=resolve;});
  const {service,request,pin} = await setup({transport:async()=>{enter();await gate;return {audio:makeWav(),mime:"audio/wav"};}});
  const ticket = await service.issueTicket(request,"app");
  const dispatching = service.dispatch(ticket,request,"app");
  await started;
  const snap = await service.snapshot(CHARON_STREAM);
  await service.append(CHARON_STREAM,snap.head,"revoke",{pin,reference:"fixture://later-revocation"},"reviewer","owner-reviewer");
  assert.equal(service.operationStatus(request.operation_id,"app").status,"STARTED");
  release();
  const result = await dispatching;
  assert.equal(result.mime,"audio/wav");
  assert.equal(service.operationStatus(request.operation_id,"app").status,"COMPLETED");
});

test("uncertain provider outcome is terminal and cannot trigger a second transport call", async () => {
  let calls = 0;
  const {service,request} = await setup({transport:async()=>{calls++;throw new Error("timeout");}});
  const ticket = await service.issueTicket(request,"app");
  await assert.rejects(service.dispatch(ticket,request,"app"),error=>error.status===502&&error.dispatchState==="uncertain");
  assert.equal(service.operationStatus(request.operation_id,"app").status,"UNCERTAIN");
  await assert.rejects(service.issueTicket(request,"app"),error=>error.dispatchState==="uncertain");
  assert.equal(calls,1);
});

test("concurrent append requests using the same head cannot both commit", async () => {
  const {service} = await setup({enabled:false});
  const snap = await service.snapshot(CAPTURE_STREAM);
  const results = await Promise.allSettled([
    service.append(CAPTURE_STREAM,snap.head,"initialize",{history_sha256:"1".repeat(64)},"app","biblr-service"),
    service.append(CAPTURE_STREAM,snap.head,"initialize",{history_sha256:"2".repeat(64)},"app","biblr-service"),
  ]);
  assert.equal(results.filter(x=>x.status==="fulfilled").length,1);
  assert.equal(results.filter(x=>x.status==="rejected"&&x.reason.status===409).length,1);
  assert.equal((await service.snapshot(CAPTURE_STREAM)).sequence,1);
});

import { generateDeveloperTts, probeDeveloperTts } from "../src/gemini-developer.mjs";

const developerEnv = {
  TTS_ROUTE:"developer-free", TTS_ENABLED:"true", TTS_BILLING_ACKNOWLEDGED:"false",
  TTS_FREE_PROJECT_ACKNOWLEDGED:"I_VERIFIED_UNBILLED_GEMINI_PROJECT",
  GEMINI_API_KEY:"synthetic-test-key",
};
test("Developer route requires explicit unbilled project and rejects mixed billing mode", () => {
  assert.equal(ttsEnabled(developerEnv),true);
  for (const override of [
    {TTS_ENABLED:"false"}, {TTS_FREE_PROJECT_ACKNOWLEDGED:"false"},
    {TTS_BILLING_ACKNOWLEDGED:"I_ACKNOWLEDGE_BILLABLE_TTS"},
    {GEMINI_API_KEY:""}, {TTS_ROUTE:"unknown"},
  ]) assert.equal(ttsEnabled({...developerEnv,...override}),false);
});
test("Developer route uses only authenticated Interactions request with Charon and exact text", async () => {
  const request = {route:"developer-free",model:"gemini-3.8-flash-tts",voice:"Charon",text:"Teste editorial.",style:"documentary"};
  let calls = 0;
  const result = await generateDeveloperTts(request,developerEnv,async (url, options) => {
    calls++;
    assert.equal(url,"https://generativelanguage.googleapis.com/v1beta/interactions");
    assert.equal(options.redirect,"manual");
    assert.equal(options.headers["x-goog-api-key"],developerEnv.GEMINI_API_KEY);
    const body = JSON.parse(options.body);
    assert.deepEqual(body.response_format,{type:"audio",mime_type:"audio/wav",sample_rate:24000});
    assert.deepEqual(body.generation_config.speech_config,[{voice:"Charon"}]);
    assert.equal(body.input[0].content[0].text,request.text);
    assert.equal(body.input[0].content[0].annotations[0].style,request.style);
    return Response.json({steps:[{type:"model_output",content:[{type:"audio",mime_type:"audio/wav",data:"AQID"}]}]});
  });
  assert.equal(calls,1);
  assert.deepEqual([...result.audio],[1,2,3]);
});
test("Developer transport refuses disabled configuration, quota failure and wrong response format without fallback", async () => {
  const request = {route:"developer-free",model:"gemini-3.8-flash-tts",voice:"Charon",text:"Teste",style:"documentary"};
  let calls = 0;
  const fail = async () => { calls++; return new Response(null,{status:429}); };
  await assert.rejects(generateDeveloperTts(request,{...developerEnv,TTS_ENABLED:"false"},fail));
  assert.equal(calls,0);
  await assert.rejects(generateDeveloperTts(request,developerEnv,fail));
  assert.equal(calls,1);
  await assert.rejects(generateDeveloperTts(request,developerEnv,async () => Response.json({
    steps:[{type:"model_output",content:[{type:"audio",mime_type:"audio/mpeg",data:"AQID"}]}],
  })));
});

test("Developer dispatch retains approval, receipt, exact WAV validation and replay prevention", async () => {
  for (const sampleRate of [48_000,24_000]) {
    let calls = 0;
    const audio = makeWav({sampleRate});
    const transport = request => generateDeveloperTts(request,developerEnv,async () => {
      calls++;
      return Response.json({steps:[{type:"model_output",content:[{
        type:"audio",mime_type:"audio/wav",data:btoa(String.fromCharCode(...audio)),
      }]}]});
    });
    const {service,request} = await setup({overrideEnv:developerEnv,transport,approvalRoute:"developer-free",requestRoute:"developer-free"});
    const ticket = await service.issueTicket(request,"app");
    if (sampleRate === 24_000) {
      const result = await service.dispatch(ticket,request,"app");
      assert.equal(result.audio_sha256,await sha256Hex(audio));
      assert.equal(service.operationStatus(request.operation_id,"app").status,"COMPLETED");
    } else {
      await assert.rejects(service.dispatch(ticket,request,"app"));
      assert.equal(service.operationStatus(request.operation_id,"app").status,"UNCERTAIN");
    }
    await assert.rejects(service.dispatch(ticket,request,"app"));
    assert.equal(calls,1);
  }
});

test("free route requires matching explicit approved route and rejects paid transport", async () => {
  for (const [overrideEnv,approvalRoute,requestRoute] of [
    [developerEnv,null,"developer-free"],
    [developerEnv,"developer-free",null],
    [null,"developer-free","developer-free"],
  ]) {
    let calls=0;
    const {service,request}=await setup({overrideEnv,approvalRoute,requestRoute,
      transport:async()=>{calls++;return {audio:makeWav(),mime:"audio/wav"};}});
    await assert.rejects(service.issueTicket(request,"app"),error=>error.status===403);
    assert.equal(calls,0);
  }
});

test("Developer failure retains only safe diagnostic code and still blocks replay", async () => {
  let calls = 0;
  const transport = request => generateDeveloperTts(request,developerEnv,async () => {
    calls++;
    return new Response("private upstream response synthetic-test-key",{status:403});
  });
  const {service,request} = await setup({overrideEnv:developerEnv,transport,approvalRoute:"developer-free",requestRoute:"developer-free"});
  const ticket = await service.issueTicket(request,"app");
  await assert.rejects(service.dispatch(ticket,request,"app"), error => error.dispatchState === "uncertain");
  const op = service.operationStatus(request.operation_id,"app");
  assert.equal(op.status,"UNCERTAIN");
  assert.equal(op.failure_code,"developer_http_403");
  assert.ok(!JSON.stringify(op).includes("synthetic-test-key"));
  await assert.rejects(service.dispatch(ticket,request,"app"));
  assert.equal(calls,1);
});

test("Developer preflight preserves native fetch receiver and performs only GET", async () => {
  const original = globalThis.fetch;
  let calls = 0;
  globalThis.fetch = function(url, options) {
    assert.equal(this,globalThis);
    assert.equal(url,"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash-tts");
    assert.equal(options.method,"GET");
    assert.equal(options.redirect,"manual");
    assert.equal(options.headers["x-goog-api-key"],developerEnv.GEMINI_API_KEY);
    calls++;
    return Promise.resolve(new Response("model metadata",{status:200}));
  };
  try {
    assert.deepEqual(await probeDeveloperTts(developerEnv),{ok:true, code:"model_reachable",http:200});
    assert.deepEqual(await probeDeveloperTts({...developerEnv,TTS_ENABLED:"false"}),{ok:false,code:"developer_disabled"});
    assert.equal(calls,1);
  } finally { globalThis.fetch = original; }
});

test("Developer preflight returns only safe codes and never follows redirects", async () => {
  const redirect = await probeDeveloperTts(developerEnv, async () => new Response("private",{status:302,headers:{Location:"https://example.com"}}));
  assert.deepEqual(redirect,{ok:false,code:"developer_http_302",http:302});
  assert.deepEqual(await probeDeveloperTts(developerEnv,async () => {throw new TypeError("Illegal invocation");}),{ok:false,code:"developer_fetch_binding"});
});
