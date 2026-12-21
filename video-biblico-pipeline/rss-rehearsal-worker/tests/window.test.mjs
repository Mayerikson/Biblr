import assert from "node:assert/strict";
import { test } from "node:test";
import { collectWindow, windowPlan, MAX_BYTES } from "../src/window.mjs";
import { reviewWindow } from "../tools/window-review.mjs";
import { localDb } from "./local-db.mjs";

const start = "2026-12-21";
const slot = Date.parse(start + "T12:00:00.000Z");
const schema = new URL("../window-schema.sql", import.meta.url);
const response = (country) => new Response("<rss><channel><item><title>Window fixture " + country
  + "</title></item></channel></rss>", { headers: { "content-type": "application/rss+xml" } });
export function ledger(sql) {
  return {
    plans: sql.prepare("SELECT * FROM rss_window_plan").all(),
    reservations: sql.prepare("SELECT * FROM rss_window_reservations").all(),
    outcomes: sql.prepare("SELECT day_utc,country,status,reason,collected_at_utc,payload_sha256,bytes,CASE WHEN payload IS NULL THEN NULL ELSE hex(payload) END AS payload_hex FROM rss_window_outcomes").all(),
  };
}
export async function setup() {
  const { sql, db } = localDb(schema);
  const p = await windowPlan(start);
  const env = { WINDOW_ENABLED: "true", WINDOW_START_UTC: start, WINDOW_PLAN_SHA256: p.sha256, WINDOW_DB: db };
  const calls = [];
  const transport = async (url, options) => {
    calls.push(url);
    assert.match(url, /^https:\/\/trends.google.com\/trending\/rss\?geo=(BR|US)$/);
    assert.equal(options.method, "GET");
    assert.equal(options.redirect, "error");
    assert.equal(options.credentials, "omit");
    return response(url.slice(-2));
  };
  const run = (at = slot, reader = transport) => collectWindow({ scheduledTime: at }, env, {
    transport: reader, clock: () => at + 2000,
  });
  return { sql, db, p, env, calls, run, transport };
}

test("exact 14 UTC slots, 28 attempts, 7 MiB cap, plan crosses year", async () => {
  const p = await windowPlan(start);
  assert.equal(p.manifest.window_end_utc, "2027-01-03");
  assert.equal(p.manifest.max_attempts, 28);
  assert.equal(p.manifest.max_storage_raw_bytes, 7 * 1024 * 1024);
  assert.equal(p.manifest.scheduled_slots_utc.length, 14);
  assert.equal((await windowPlan(start)).sha256, p.sha256);
  await assert.rejects(windowPlan("2026-02-30"));
  await assert.rejects(windowPlan("2026-12-21T12:00:00Z"));
});

test("disabled, wrong pin, invalid slot, absent transport never access DB or reader", async () => {
  const { env, p } = await setup();
  const db = { prepare() { throw new Error("db touched"); } };
  const transport = () => { throw new Error("transport touched"); };
  const event = { scheduledTime: slot };
  const options = { transport, clock: () => slot };
  assert.equal(await collectWindow(event, {...env, WINDOW_DB: db, WINDOW_ENABLED:"false"}, options), "BLOCKED_DISABLED");
  assert.equal(await collectWindow(event, {...env, WINDOW_DB: db, WINDOW_PLAN_SHA256:"0".repeat(64)}, options), "BLOCKED_PLAN");
  assert.equal(await collectWindow(event, {...env, WINDOW_DB: db}, {clock: () => slot}), "BLOCKED_DISABLED");
  assert.equal(await collectWindow({scheduledTime:slot+60000}, {...env, WINDOW_DB:db}, {transport, clock:()=>slot+60000}), "BLOCKED_SLOT");
  assert.equal(await collectWindow(event, {...env, WINDOW_DB:db}, {transport, clock:()=>slot+900001}), "BLOCKED_SLOT");
  assert.equal(await collectWindow({scheduledTime:Date.parse(p.manifest.scheduled_slots_utc.at(-1))+86400000}, {...env, WINDOW_DB:db}, {
    transport, clock:()=>Date.parse(p.manifest.scheduled_slots_utc.at(-1))+86400000,
  }), "BLOCKED_SLOT");
});

test("14-day raw window: concurrent deliveries and replays perform exactly 28 fixture calls", async () => {
  const {sql, p, calls, run} = await setup();
  for (const day of p.manifest.scheduled_slots_utc) {
    const at = Date.parse(day);
    await Promise.all(Array.from({length:4}, () => run(at)));
    await run(at);
  }
  assert.equal(calls.length, 28);
  const r = await reviewWindow(start,p.sha256,ledger(sql));
  assert.equal(r.raw_captures,28);
  assert.equal(r.reserved_attempts,28);
  assert.equal(r.all_market_days_raw,true);
  assert.equal(r.market_demand,"UNKNOWN");
  assert.equal(r.ranking_authorized,false);
  assert.equal(r.hex_rows[0].collected_at_utc,"2026-12-21T12:00:02+00:00");
});

test("known HTTP failure, independent country and next day; no replay of failed attempt", async () => {
  const {sql,p,run,calls,transport} = await setup();
  let failed = 0;
  await run(slot, async (url, options) => {
    if (url.endsWith("BR")) { failed++; return new Response("", {status:503}); }
    return transport(url, options);
  });
  await run(slot);
  await run(slot+86400000);
  const r = await reviewWindow(start,p.sha256,ledger(sql));
  assert.equal(failed,1);
  assert.equal(calls.length,3);
  assert.equal(r.counts.FAILED,1);
  assert.equal(r.counts.CAPTURED_RAW,3);
  assert.equal(r.counts.NOT_OBSERVED,24);
  assert.equal(r.market_days.find(x=>x.status==="FAILED").reason,"HTTP_STATUS");
  assert.equal(r.automatic_retry_authorized,false);
});

test("oversized streaming body and wrong content type never persist bytes", async () => {
  const {sql,p,run} = await setup();
  await run(slot, async url => url.endsWith("BR")
    ? new Response(new Uint8Array(MAX_BYTES+1), {headers:{"content-type":"application/rss+xml"}})
    : new Response("not RSS", {headers:{"content-type":"text/html"}}));
  const r = await reviewWindow(start,p.sha256,ledger(sql));
  assert.equal(r.status,"NO_RAW_CAPTURE");
  assert.equal(r.counts.FAILED,2);
  assert.equal(r.manifest,null);
  assert.deepEqual(r.market_days.filter(x=>x.status==="FAILED").map(x=>x.reason),["OVERSIZED","UNEXPECTED_CONTENT_TYPE"]);
});

test("one sealed window per database: changed start/pin cannot open another window", async () => {
  const {sql,p,run,env,transport,calls} = await setup();
  await run();
  const other = await windowPlan("2026-12-22");
  const at = slot+86400000;
  assert.equal(await collectWindow({scheduledTime:at},{...env,WINDOW_START_UTC:"2026-12-22", WINDOW_PLAN_SHA256:other.sha256},
    {transport,clock:()=>at}),"BLOCKED_WINDOW_SEAL");
  assert.equal(calls.length,2);
  assert.equal((await reviewWindow(start,p.sha256,ledger(sql))).raw_captures,2);
});

test("ambiguous reservation commit blocks that attempt forever; no duplicate transport", async () => {
  const {sql,db,p,run,calls} = await setup();
  const prepare = db.prepare;
  db.prepare = statement => {
    const original = prepare(statement);
    if (!statement.startsWith("INSERT INTO rss_window_reservations")) return original;
    return {bind(...params){const bound=original.bind(...params);return {async run(){await bound.run();return {success:true,meta:{}};}};}};
  };
  await assert.rejects(run(),/Unconfirmed/);
  assert.equal(calls.length,0);
  db.prepare=prepare;
  await run();
  const r=await reviewWindow(start,p.sha256,ledger(sql));
  assert.equal(calls.length,1);
  assert.equal(r.counts.RESERVATION_UNRESOLVED,1);
  assert.equal(r.counts.CAPTURED_RAW,1);
});

test("readback rejects tamper, duplicate, foreign and orphan outcomes", async () => {
  const {sql,p,run} = await setup();
  await run();
  const original=ledger(sql);
  const mutations=[
    r=>{r.outcomes[0].payload_hex="00";},
    r=>{r.outcomes[0].collected_at_utc="2026-12-21T00:00:00+00:00";},
    r=>{r.outcomes.push(r.outcomes[0]);},
    r=>{r.outcomes[0].country="GB";},
    r=>{r.reservations.pop();},
    r=>{r.plans[0].plan_sha256="0".repeat(64);},
  ];
  for(const mutate of mutations){const r=structuredClone(original);mutate(r);await assert.rejects(reviewWindow(start,p.sha256,r));}
});

test("exact payload cap accepted; declared overflow intercepted before reading", async () => {
  const {sql,p,run} = await setup();
  await run(slot, async url => url.endsWith("BR")
    ? new Response(new Uint8Array(MAX_BYTES), {headers:{"content-type":"text/xml"}})
    : new Response("small", {headers:{"content-type":"text/xml","content-length":String(MAX_BYTES+1)}}));
  const r=await reviewWindow(start,p.sha256,ledger(sql));
  assert.equal(r.raw_captures,1);
  assert.equal(r.hex_rows[0].bytes,MAX_BYTES);
  assert.equal(r.market_days.find(x=>x.status==="FAILED").reason,"OVERSIZED");
});

test("redirected response rejected, errors remain bounded reasons only", async () => {
  const {sql,p,run}=await setup();
  await run(slot, async url=>{
    if(url.endsWith("BR")) return {redirected:true,url:"https://example.invalid"};
    throw new Error("untrusted transport error not persisted");
  });
  const r=await reviewWindow(start,p.sha256,ledger(sql));
  assert.equal(r.raw_captures,0);
  assert.deepEqual(r.market_days.filter(x=>x.status==="FAILED").map(x=>x.reason),
    ["UNEXPECTED_RESPONSE","TRANSPORT_ERROR"]);
});

test("live phases: first BR/US only, then continuity of the existing window", async () => {
  const {env, sql, p, calls, transport} = await setup();
  const live = (at, phase) => collectWindow({scheduledTime:at}, env, {
    phase, transport, clock:()=>at+2000,
  });
  assert.equal(await live(slot, "window"), "BLOCKED_PHASE");
  assert.equal(await live(slot+86400000, "pilot"), "BLOCKED_PHASE");
  assert.equal(await live(slot+86400000, "window"), "BLOCKED_PRIOR_COVERAGE");
  await Promise.all(Array.from({length:4},()=>live(slot,"pilot")));
  assert.equal(calls.length,2);
  assert.match(calls[0],/BR$/);
  assert.match(calls[1],/US$/);
  assert.equal(await live(slot,"pilot"),"BLOCKED_DUPLICATE");
  assert.equal(await live(slot+2*86400000,"window"),"BLOCKED_PRIOR_COVERAGE");
  assert.equal(await live(slot+86400000,"window"),"WINDOW_SLOT_PROCESSED");
  assert.equal(calls.length,4);
  assert.equal((await reviewWindow(start,p.sha256,ledger(sql))).raw_captures,4);
});

test("live BR failure stops US and any later attempt; unresolved reservation also stops", async () => {
  const {env, sql, p, calls, transport} = await setup();
  const live = (at, phase, reader = transport) => collectWindow({scheduledTime:at}, env, {
    phase, transport:reader, clock:()=>at+1000,
  });
  let attempts = 0;
  const failed = await live(slot,"pilot",async () => {
    attempts++;
    return new Response("",{status:503});
  });
  assert.equal(failed,"WINDOW_STOPPED_FAILURE");
  assert.equal(attempts,1);
  assert.equal(await live(slot,"pilot"),"BLOCKED_PRIOR_OUTCOME");
  assert.equal(await live(slot+86400000,"window"),"BLOCKED_PRIOR_OUTCOME");
  assert.equal(calls.length,0);
  const r=await reviewWindow(start,p.sha256,ledger(sql));
  assert.equal(r.counts.FAILED,1);

  const other=await setup();
  other.sql.prepare("INSERT INTO rss_window_plan VALUES(1,?,?,?)").run(p.sha256,start,p.manifest.window_end_utc);
  other.sql.prepare("INSERT INTO rss_window_reservations VALUES(?,?,?,?,?)").run(start,"BR",
    new Date(slot).toISOString(),p.manifest.request_fingerprints[0].request_sha256,p.sha256);
  assert.equal(await collectWindow({scheduledTime:slot},other.env,{
    phase:"pilot",transport:other.transport,clock:()=>slot+1000,
  }),"BLOCKED_PRIOR_OUTCOME");
  assert.equal(other.calls.length,0);
});

test("scheduled-only entrypoint and disabled deploy example have no HTTP routes", async () => {
  const { default: worker } = await import("../src/live.mjs");
  const { readFileSync } = await import("node:fs");
  const cfg=JSON.parse(readFileSync(new URL("../wrangler.live.example.json",import.meta.url),"utf8"));
  assert.deepEqual(Object.keys(worker),["scheduled"]);
  assert.equal(cfg.main,"src/live.mjs");
  assert.equal(cfg.workers_dev,false);
  assert.equal(cfg.preview_urls,false);
  assert.deepEqual(cfg.routes,[]);
  assert.deepEqual(cfg.triggers.crons,[]);
  assert.equal(cfg.vars.WINDOW_ENABLED,"false");
  assert.equal(cfg.d1_databases[0].remote,false);
  let noRetry=0;
  await worker.scheduled({noRetry:()=>noRetry++},{WINDOW_PHASE:"invalid"});
  assert.equal(noRetry,1);
});

test("actual scheduled entrypoint uses the bounded transport, with no external requests in test", async () => {
  const {default: worker}=await import("../src/live.mjs");
  const {env, sql, p, calls, transport}=await setup();
  const originalFetch=globalThis.fetch;
  const originalNow=Date.now;
  const originalInfo=console.info;
  try {
    globalThis.fetch=transport;
    Date.now=()=>slot+2000;
    console.info=()=>{};
    await worker.scheduled({scheduledTime:slot},{...env,WINDOW_PHASE:"pilot",WINDOW_ENABLED:"false"});
    assert.equal(calls.length,0);
    await worker.scheduled({scheduledTime:slot},{...env,WINDOW_PHASE:"pilot"});
    assert.equal(calls.length,2);
    await worker.scheduled({scheduledTime:slot+86400000},{...env,WINDOW_PHASE:"pilot"});
    assert.equal(calls.length,2);
    assert.equal((await reviewWindow(start,p.sha256,ledger(sql))).raw_captures,2);
  } finally {
    globalThis.fetch=originalFetch;
    Date.now=originalNow;
    console.info=originalInfo;
  }
});
