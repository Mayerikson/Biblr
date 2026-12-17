import assert from "node:assert/strict";
import {createHash} from "node:crypto";

const base = process.env.WORKER_BASE_URL || "http://127.0.0.1:8787";
const appToken = "ci-app-token-not-production";
const reviewerToken = "ci-reviewer-token-not-production";
const appAuth = {Authorization:"Bearer " + appToken};
const reviewerAuth = {Authorization:"Bearer " + reviewerToken};
const genesis = "0".repeat(64);
const hash = value => createHash("sha256").update(value).digest("hex");

async function call(path, {method="GET",token=appToken,body}={}) {
  const headers = token ? {Authorization:"Bearer " + token} : {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch(base + path, {
    method, headers, body:body === undefined ? undefined : JSON.stringify(body),
  });
  const type = response.headers.get("content-type") || "";
  const data = type.includes("application/json") ? await response.json() : new Uint8Array(await response.arrayBuffer());
  return {response,data};
}

const health = await call("/healthz",{token:null});
assert.equal(health.response.status,200);
assert.equal(health.data.status,"ok");
assert.equal(health.data.tts_enabled,false);

const capture = await call("/v1/streams/capture/snapshot");
assert.equal(capture.response.status,200);
assert.equal(capture.data.head,genesis);

const [left,right] = await Promise.all([
  call("/v1/streams/capture/events",{method:"POST",body:{
    expected_head:genesis,kind:"initialize",payload:{history_sha256:"1".repeat(64)},
  }}),
  call("/v1/streams/capture/events",{method:"POST",body:{
    expected_head:genesis,kind:"initialize",payload:{history_sha256:"2".repeat(64)},
  }}),
]);
assert.equal([left,right].filter(x=>x.response.status===201).length,1);
assert.equal([left,right].filter(x=>x.response.status===409).length,1);

const deniedAppApproval = await call("/v1/streams/charon/events",{method:"POST",body:{
  expected_head:genesis,kind:"approve",payload:{pin:"a".repeat(64),reference:"ci"},
}});
assert.equal(deniedAppApproval.response.status,403);

const text = "Aprovação sintética de homologação.";
const evidence = Buffer.from("evidência sintética, sem direitos de voz reais");
const approval = {
  profile:"m-documentario-charon",provider:"gemini",voice:"Charon",
  model:"gemini-3.8-flash-tts",purpose:"episode_narration",
  reference_sha256:"a".repeat(64),reviewer:"ci-reviewer",
  approved_at:new Date(Date.now()-60_000).toISOString(),
  expires_at:new Date(Date.now()+3_600_000).toISOString(),
  evidence_reference:"ci://synthetic-only",
  evidence_sha256:hash(evidence),
  text_sha256:[hash(text)],
};
const approvalBytes = Buffer.from(JSON.stringify(approval));
const pin = hash(approvalBytes);
const registered = await call("/v1/charon/approvals/" + pin,{
  method:"PUT",token:reviewerToken,
  body:{approval_b64:approvalBytes.toString("base64"),evidence_b64:evidence.toString("base64")},
});
assert.equal(registered.response.status,201);

const approved = await call("/v1/streams/charon/events",{method:"POST",token:reviewerToken,body:{
  expected_head:genesis,kind:"approve",payload:{pin,reference:"ci://approval"},
}});
assert.equal(approved.response.status,201);
assert.equal(approved.data.actor,"ci-reviewer");

const charon = await call("/v1/streams/charon/snapshot");
assert.equal(charon.response.status,200);
assert.equal(charon.data.sequence,1);
assert.equal(charon.data.events[0].actor,"ci-reviewer");

const dispatchRequest = {
  operation_id:"ci-charon-operation-001",pin,reviewer:"ci-reviewer",
  provider:"gemini",voice:"Charon",model:"gemini-3.8-flash-tts",
  reference_sha256:"a".repeat(64),purpose:"episode_narration",text,style:"fixture",
};
const ticket = await call("/v1/charon/tickets",{method:"POST",body:dispatchRequest});
assert.equal(ticket.response.status,503);
assert.equal(ticket.data.dispatch_state,"denied");
const status = await call("/v1/charon/operations/ci-charon-operation-001");
assert.equal(status.response.status,200);
assert.equal(status.data.status,"NOT_FOUND");

console.log("PASS: Cloudflare Worker local DO smoke test (SQLite, CAS, role separation, approval, TTS disabled).");
