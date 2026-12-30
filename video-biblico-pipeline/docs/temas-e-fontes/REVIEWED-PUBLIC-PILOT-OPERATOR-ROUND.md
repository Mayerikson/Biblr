# M2-01B — One-shot reviewed public-source operator round

Checkpoint: 2026-12-20. BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE.
Baseline: PR #188, commit `dba94241041c95603cb4140c06f390b6d2adf628`;
[push CI #2394](https://github.com/Mayerikson/Biblr/actions/runs/50671287005):
testes, authority-worker and charon-windows SUCCESS. A pull-request event run
was not returned; the exact-head push run was verified. PR remains unmerged.

## Scope and decision

A single limited round has explicit owner consent: at most four public,
credential-free, zero-incremental-cost Wikimedia Article Pageviews and
Crossref public-pool metadata requests, no retries, no publication. The
consent is not a general provider activation, not a reviewed runtime manifest,
and not an authorization to collect country-top, GDELT, or paid API results.
Keep the geographic candidate separate; do not expand the approved round.

The new operator entry point invokes the existing reviewed exact plan only.
Reuses State, SourceGrant, PilotQuota, SafeWebFetcher, strict converters and
the preflight review. No new dependency, scheduled workflow, deployment or
credentials; no external data requests in this development increment.

## Operator procedure (only in a permitted reviewed runtime)

```sh
python scripts/vbp.py sources pilot-preflight --as-of 2026-12-20
python scripts/vbp.py sources pilot-preflight --as-of 2026-12-20 \
  --review REVIEW.json --review-sha256 REVIEWED_SHA256
# Only after independent verification of the review and runtime egress:
python scripts/vbp.py sources pilot-run --as-of 2026-12-20 \
  --review REVIEW.json --review-sha256 REVIEWED_SHA256 --confirm-network
```

- First command prepares the current plan/profile and a **not approved**
  template. The profile now includes the one-shot policy, stop on any failed
  attempt, maximum reviewed local spacing of 60 seconds, no proxy bypass,
  and bounded local evidence capture; old profile hashes will not match.
- Review must pin the exact bytes and actual inspected permission, quota,
  policy and request-profile evidence. The digest must come from an
  independently trusted review; it is integrity, not proof of identity.
  Do not fabricate evidence digests, infer runtime egress from the consent,
  or mark the template approved automatically.
- Without confirmation, a current reviewed zero-cost packet, and a permitted
  credential-free runtime, the runner is blocked. Configured proxies are
  refused without exposing their values or disabling them. The check is
  conservative, not a certification of direct egress. Review the runtime
  separately and follow all its network controls.
- This command uses the configured existing operational State and an adjacent
  private workspace artifact directory, not an arbitrary new ledger per call.
  The single round marker is committed before any request; append-only triggers
  protect reservations, outcomes and marker against accidental update/delete.
  A previous attempt, existing round, interruption, or artifact directory
  blocks automatic restart. Keep one canonical runtime/State; the code does
  not establish distributed one-shot enforcement across separate installations.
- Serial requests, no redirects/retries, maximum two per source, respect
  smaller reviewed limits. Wikimedia spacing at least 15 seconds after the
  previous result; Crossref at least 2 seconds. Stop the whole round at the
  first failed/unsettled attempt or evidence-write failure. Quota reservation
  remains consumed on failure; no automatic resume.
- Validated Wikimedia responses plus normalized observations are saved inside
  `source-pilot-artifacts`; Crossref stores only the normalized selected
  metadata with exact payload SHA-256, never the raw envelope. Evidence files
  are created exclusively, flushed and fsynced; local round report contains
  technical counts, not an editorial decision. Keep artifacts and SQLite
  private; never attach or commit raw capture files or review evidence to
  the public repository. A failed local write may leave partial artifacts;
  retain ledger for diagnosis rather than retrying.
- This is a compatibility/evidence trial, not a source homologation or
  market-ranking run. Wikimedia article edition does not identify audience
  country. Crossref references are not audience demand.

## Documentary / runtime validation

- [Wikimedia Analytics access policy](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html):
  CC0, client identification and serial request policy.
- [Wikimedia rate limits](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits):
  limits can change; prior conservative cadence remains the local floor.
- [Crossref access modes](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication)
  and [public pool rate policy](https://www.crossref.org/blog/announcing-changes-to-rest-api-rate-limits/):
  public credential-free metadata distinct from premium/polite access.

Current execution environment restricts outbound access to other allowed
services; a configured proxy was detected without logging its value. Actual
Wikimedia/Crossref egress is **BLOCKED** here; no DNS, HTTP or data API probe
was sent, no operational review was fabricated, no real round marker consumed.
An approved runtime with credential-free permitted egress and the existing
canonical ledger is still needed.

## Verification

- Focused local tests: 118 passed (runner, quota, reviewed dispatch, preflight,
  geographic adapter). Full local suite: 1,180 passed, 26 subtests passed; one existing pytest/anyio deprecation warning.
- Simulated HTTPS cases cover four successful reservations and validated
  captures, source spacing, lower grant limits, refusal of second round,
  first-error stop, capture failure, interruption, immutable ledger,
  unconfirmed command, and proxy refusal before transport construction.
- Offline CLI preflight: REVIEW_REQUIRED; four proposed requests, zero actual
  requests, approval false; compile and diffs passed. Independent: false.
- Exact-head remote CI pending at preparation; do not merge before required
  checks and predecessor acceptance. M2-01B partial, M2-01C NOT_RUN.
- Reuses prior SIRO grant/provenance patterns. Biblr WIP=1, ICS paused, PIA
  frozen, AVP read-only. No other repository or portfolio scope modified.
  Historical broad handoff files remain unchanged per previous privacy-review
  limitation, this focused technical record is the checkpoint.

**Next action:** establish a permitted runtime and independently verified
review packet, then execute the already-authorized single Wikimedia/Crossref
round using the canonical operational State. No further general approval
needed for the exact bounded round; a different provider or scope still
requires review and separate authorization.
