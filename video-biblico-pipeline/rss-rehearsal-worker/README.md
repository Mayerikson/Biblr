# One-shot synthetic schedule rehearsal

Offline candidate only. The disabled example is not a live deploy configuration:
no trigger, route, access key, actual database binding, live acquisition,
or production migration.
Do not bind to Charon or operational storage. The schema is for an isolated
synthetic database, separate from the previous manual readback table.

Run from `video-biblico-pipeline` with Node 22+ (built-in SQLite available):

```sh
node --test rss-rehearsal-worker/tests/schedule.test.mjs
python -m unittest discover -s tests -p test_rss_scheduler_rehearsal.py -v
```

The scheduled handler permits only one exact UTC minute, with a 15-minute
arrival grace window, explicit enable flag, and a fixed permanent reservation
key. Incomplete/ambiguous results must be reconciled by readback, not retry.
A completed run has one reservation, two fictional capture rows, one outcome.
Provider-managed delivery and transactional behavior must be separately
validated; local SQLite tests are not cloud evidence. A reset/restore or
different database invalidates the one-shot invariant.

The fixture's digest and manifest are compatible with the existing
`rss-capture-review --hex-rows` contract. Export only these columns in a
private authorized readback, keeping the pre-write manifest pin separately:

```sql
SELECT country, collected_at_utc, request_sha256, payload_sha256, bytes,
       hex(payload) AS payload_hex
FROM synthetic_schedule_captures ORDER BY country;
```

No capture from this rehearsal is valid market evidence. Do not import into
operational State or treat a scheduler success status as proof of completion.
The receipt, row count and exact hash review are the acceptance evidence.

## Preflight and one-shot receipt qualification

`wrangler.disabled.example.json` deliberately disables both URL types,
uses empty routes/cron and a dummy non-remote database identity. It is
not the default Wrangler config and must not be deployed. Only the
offline preflight uses it; no credentials/real identifiers are required.

Generate and privately retain the manifest and its SHA-256 before
any future authorized execution (replace the example UTC slot):

```sh
node rss-rehearsal-worker/tools/reconcile.mjs prepare 2026-12-21T12:00:00.000Z
```

After a separately approved isolated run, a single read-only statement
in `readback.sql` returns the reservation, capture rows and outcome
as one JSON cell. Save that cell's JSON object as a private file.
Compare it against the pre-write pin, not against a pin extracted from
the returned outcome itself:

```sh
node rss-rehearsal-worker/tools/reconcile.mjs reconcile 2026-12-21T12:00:00.000Z PINNED_SHA256 PRIVATE_RECEIPT_JSON
```

- `NO_RESERVATION_OBSERVED`: no returned rows; never proof that retry is safe.
- `RESERVATION_UNRESOLVED`: one reservation, no batch receipt; no retry.
- `SYNTHETIC_RECEIPT_PASS`: exact reservation and two expected captures
  and outcome, matching the previously pinned manifest; not transport
  or account attestation. Extract `hex_rows` into a separate private
  JSON array for existing Python capture review using the original manifest.
- A mismatch/inconsistent receipt exits nonzero.

No output may be interpreted as real trend evidence or source authorization.
No automatic reset/migration/retry/deploy is included.

## Official local runtime integration

The CI `rss-local-runtime` job installs the repository's existing
pinned Wrangler package in disposable storage and uses its Miniflare
dependency. The actual scheduled handler and D1-compatible schema run
inside local workerd with a dummy D1 binding and loopback-only network
namespace, never `wrangler deploy` or `--remote`. No live data, secret,
production or Charon binding. The package install is outside that
network namespace, as it requires the official npm registry.

The smoke harness delivers scheduled events, tests disabled/wrong
slot, concurrent reservation and duplicate delivery, confirms the
single reservation survives local runtime disposal/restart in a
temporary persistence path, injects a D1 batch constraint failure,
and reconciles the one-shot readback using the pre-write pin. Storage
is discarded at the end. The official local emulator and the prior
Node SQLite unit tests are complementary, not evidence of actual
cloud deployment, cron delivery, billing or source rights.


## Fourteen-day bounded window candidate

The prior one-shot smoke passed official local CI (#2462/#2463);
this extension is not a deployed collector. `window-schema.sql`
is an alternative isolated schema, not a migration of a real database.
`src/window.mjs` exports `windowPlan(start)` and `collectWindow`.
No default scheduled handler or actual network transport exists.
All present callers inject synthetic responses. Do not deploy or
bind this candidate to the manual rehearsal DB or operational State.

- Exact plan pin, explicit enable flag, 14 UTC noon slots with 15 min
  grace, one reserved attempt per BR/US country/day, max 28.
- Exact request fingerprints, no redirects/credentials, max 256 KiB
  per raw capture, 20-second abort signal (transport must honor it).
- One sealed plan per intact DB; known failures persist as bounded
  reason, unknown mutations abort, unresolved reservation consumes
  attempt; no automatic retry or reset. Raw is not parsed evidence.
- `window-readback.sql` returns three separate arrays; pass them as
  `{plans, reservations, outcomes}` to `reviewWindow(start, pin, ledger)`.
  Use the pre-window plan pin retained separately. The returned manifest
  and hex rows are compatible with existing Python capture review;
  the manifest hash is derived after readback, not evidence of authenticated
  source transport. No raw captures means no manifest.
- Tests replay 28 synthetic responses into the existing isolated
  canonical Python pipeline. No real demand or ranking inference.

```sh
node --test rss-rehearsal-worker/tests/*.test.mjs
python -m unittest discover -s tests -p test_rss_scheduler_rehearsal.py -v
```

The test-only local workerd harness additionally delivers all fourteen
scheduled slots twice using a separate dummy D1 binding and fixtures.
CI smoke at the new head pending. Actual private runtime, trigger,
export, quota, permissions and source transport NOT_RUN.
