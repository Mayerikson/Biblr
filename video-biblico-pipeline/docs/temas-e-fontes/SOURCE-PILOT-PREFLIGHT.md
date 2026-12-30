# M2-01B — Offline outbound review contract

Checkpoint: 2026-12-20. BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE.
Baseline: PR #186, commit `9f030e45513638e60071371e151e9b156fddb83f`;
[CI #2391](https://github.com/Mayerikson/Biblr/actions/runs/50669762082):
testes, authority-worker and charon-windows SUCCESS.

## Increment

The public Wikimedia/Crossref alternative now has deterministic offline
preflight and review-check commands. No live CLI or network activation added.

```sh
python scripts/vbp.py sources pilot-preflight --as-of 2026-12-20
python scripts/vbp.py sources pilot-preflight --as-of 2026-12-20 \
  --review REVIEW.json --review-sha256 REVIEWED_SHA256
```

First command emits the exact plan/profile hashes, four fixed HTTPS GET URLs,
request hashes, headers, response budget, socket timeout, source policy links,
cadence, attempts, and a **not approved** review template. No config, database,
DNS, HTTP, secrets or provider activation. Second command checks only a local,
bounded JSON review and an independently obtained SHA-256. To prepare review
evidence, a trusted reviewer must actually inspect:

1. Public access terms/rights and the current operational quota.
2. Zero incremental cost and absence of authentication or premium access.
3. Authorized egress and proxy configuration in the intended runtime; do not
   expose proxy credentials, use alternative routes around restrictions, or
   infer availability from this offline packet.
4. Actual request/header compatibility (including Wikimedia contact policy)
   and safe response/stop conditions.

The review pins both plan and profile, all four checks per source, zero cost,
a maximum of two attempts per source, local cadence floors and at most seven
days' validity. Invalid/expired/different reviews fail closed. The evidence
digests refer to separately inspected artifacts; their shape and review
document integrity are checked, not the truth of their assertions. A SHA-256
is not a signature or an authenticated owner decision. The checker explicitly
reports external approval unverified; the CLI does not issue live grants.

Internal `dispatch_reviewed_one` derives bounded grant values only with an
explicit separately-authorized flag, review pin, approved unexpired packet
and matching fetcher profile. Integration tests use fake HTTPS and existing
durable reservation, not real network. The exact review hash is recorded with
the reservation. Existing internal simulation remains compatible and the
original GDELT plan remains unchanged. No live entry point has been added.

## Verification

- Local focused suite (preflight, Crossref, plan, quota, dispatch and existing
  research discovery): 103 passed.
- Full local suite: 1,122 passed, 26 subtests passed; one existing pytest/anyio deprecation warning.
- CLI smoke: REVIEW_REQUIRED, four requests, zero live calls, review approval
  false. Compile checks and git diff check PASS. Independent: false.
- Exact-head GitHub CI pending at preparation. PR #186 remains open; do not
  merge this increment until predecessor acceptance, exact-head CI and
  outstanding review conditions are satisfied.

## Transversal evidence and next action

Reuses Biblr State, SourceGrant and SafeWebFetcher; no dependencies or separate
governance service. Shared request header constants reduce review drift.
Existing SIRO audit applies to bounded grants/provenance; ICS paused, PIA
frozen, AVP read-only, WIP=1 unchanged. Original AVP next-action text predates
the later API-first decision; no automatic portfolio state rewrite.

Documentation review: public Crossref pool does not need credentials; its
[published rates](https://www.crossref.org/blog/announcing-changes-to-rest-api-rate-limits/)
and [access modes](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication)
are distinct from the paid service. Continue using the conservative prior
cadence, regardless of shared-pool rate improvements.

A useful geographic discovery candidate is Wikimedia's documented
[list of most-viewed pages for a country](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/reference/page-views.html).
Do not equate article edition with audience country. The
[country data policy](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/concepts/country-data.html)
describes privacy/coverage limitations. Country-top membership and absence
must be modeled as a bounded, censored discovery list, not as arbitrary
per-topic demand or zero demand. No endpoint invocation or adapter in this
increment; separately evaluate response schema and coverage before adoption.
This is a candidate for the next geographic pilot, not a new grant.

**Next action:** review the exact public-source packet in a permitted runtime
and obtain separately authenticated zero-cost execution approval before
connecting a live entry point. Evaluate the country-top candidate without
interrupting that data-access gate. M2-01B partial; M2-01C NOT_RUN. No source
promotion, ranking, chosen editorial topic, additional cost or deployment.

Historical broad handoff/checkpoint files are left unchanged after the
privacy-review block in the previous cycle. This focused record is the
technical handoff and change record for this increment.
