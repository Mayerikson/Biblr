# M2-01B — Public bibliographic source pilot

Checkpoint: 2026-12-20. BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE.
Baseline: PR #185, commit `c35f8c5ccbf9f312fa9a0eacca1881cd3e8a60be`,
[CI #2389](https://github.com/Mayerikson/Biblr/actions/runs/50668998655):
all three jobs successful.

## Evidence and source roles

Documentation checked on 2026-12-20; no live data request in this increment.

| Source | Public access / policy | Conservative pilot bounds | Evidence role |
| --- | --- | --- | --- |
| Wikimedia Analytics | CC0; compliant User-Agent and sequential requests. General rate limits vary by client and can change. | 2 calls, 15 s minimum post-completion spacing | Article attention by edition, not country demand |
| Crossref REST public pool | Free public metadata, no registration; official public list limit 1 request/s, concurrency 1. Abstracts can have different copyright terms. | 2 calls, 2 s minimum post-completion spacing, 3 works per call | Bibliographic candidates, not audience demand |
| GDELT DOC | Public documentation available; official operational rate limit not verified | No grants issued; remains blocked | Media coverage candidate, not demand |

Official references:

- [Wikimedia Analytics access policy](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html)
- [Wikimedia API rate limits](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits)
- [Crossref REST API documentation](https://www.crossref.org/documentation/retrieve-metadata/rest-api/)
- [Crossref public/polite pool rate limits](https://www.crossref.org/blog/announcing-changes-to-rest-api-rate-limits/)
- [Crossref Swagger API reference](https://api.crossref.org/swagger-ui/index.html)
- [GDELT DOC API documentation](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/)

## Implemented and limitations

- An explicit alternative plan, `br-bibliographic-pilot-v1`, selects Wikimedia
  and Crossref. The original GDELT plan remains the default; no automatic
  fallback or provider promotion. The existing fixed synthetic pilot terms are
  technical probes, not editorial selections.
- Crossref queries request `query.bibliographic`, `rows=3` and
  `select=DOI,title,type`. No credentials, email, abstracts, full text,
  pagination or new dependency. Strict bounded JSON, duplicate DOI and
  unexpected-field validation. Unusual DOI syntax or schema changes may be
  rejected intentionally; compatibility with a real response remains untested.
- Crossref candidates are not Observation objects. Dispatch reports only
  bibliographic record count and technical provenance; zero records does not
  mean zero market interest. No persisted bibliography or editorial score yet.
- Reuse the existing State, quota and simulated HTTP client; the pinned plan
  cannot change after reservation. Four attempts total, two per source,
  serial execution, no redirects or retries; a malformed response blocks
  the source. Spacing floors do not authorize a call: a reviewed SourceGrant
  is still mandatory.
- Existing SIRO architectural audit remains applicable (versioned grants,
  bounded quotas, provenance). No ICS, PIA or AVP modification; WIP=1.
- No live invocation / CLI transport, billing, deployment, production,
  automatic scheduling, ranking, or source activation. M2-01B partial;
  M2-01C NOT_RUN.

## Verification and next action

- Focused local suite: 58 passed.
- Full local suite: 1,092 passed, 26 subtests passed; one existing
  pytest/anyio deprecation warning. Independent review: false.
- Exact-head remote CI pending at preparation. Do not merge before all
  acceptance gates and CI checks pass.
- Next: prepare a reviewed, credential-free outbound preflight and grant
  evidence for these two sources, including response/header compatibility,
  current policy and safe stop conditions. Live collection remains gated.
  Market-specific demand sources must still be separately validated before
  cross-country recommendations. Editorial comparison remains an approved
  later implementation, not a reason to interrupt the collection work.
