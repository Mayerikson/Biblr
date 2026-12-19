# M2-01 — registry manifest preflight and development cycle (2026-12-19)

## 1. O que estamos fazendo
IN-SCOPE, BIBLR-MVP2-MOTION-001 ACTIVE, WIP=1. P0 PR #171 merged
(`2ba32c24d9f56388fccb7667717cb9aaee725000`); post-merge CI #2321
[PASS](https://github.com/Mayerikson/Biblr/actions/runs/50440656826).
The active database evidence still has no Trends/Alerts records. Legacy GTI
produces preliminary triage, not a source-governed opportunity index.
This slice adds versioned local files and a metadata readiness gate without
replacing SQLite, GTI, the scorer or ingestion adapters.

## 2. Como vamos chegar lá
- `vbp/registry_reporting.py` loads bounded UTF-8 JSON (256 KiB, at most 500
  entries per array, version 1, duplicate keys and non-finite numbers rejected).
  Existing Source, CanonicalTopic and Observation types validate the records.
- `config/intelligence-registry.example.json` is a versioned candidate catalog
  (all sources unreviewed, markets/locales proposed; illustrative aliases).
  `config/intelligence-observations.example.json` contains no observations.
  Local reviewed copies and real observations must not expose sensitive URLs,
  tokens, private data or unreviewed media in this public repo.
- Observation bundle: schema_version and observations; each observation has
  source_id, query, country, locale, metric, unit, window_start / window_end
  (YYYY-MM-DD), collected_at (ISO timestamp with timezone), payload_sha256,
  value (number or null), coverage, series_id and granularity. Duplicate series
  windows are rejected; same source/query but different scale or market is not
  comparable by default.
- Readiness returns manifest hashes, source/identity/missingness/coverage/time
  checks, counts and reasons, not a score. A metadata-eligible observation is
  NOT a verified source, verified raw payload, normalized dimension or consent
  to collection. No automatic recommendation.
- Existing CLI remains backward-compatible; opt-in governed report separates
  legacy preliminary triage under `legacy_triage_not_governed`. Invalid manifests
  fail before opening SQLite. A valid opt-in report returns code 4 (no ranking
  authorization); code 2 for invalid input, code 1 for I/O errors.
- Example (Windows CMD, from application root):
  `python scripts\vbp.py topics report --registry-manifest config\intelligence-registry.example.json --registry-observations config\intelligence-observations.example.json`
  Expected governed result: NO_DATA, no score. The legacy report may initialize
  its existing SQLite tables; new manifest handling itself is read-only.
  No network, LLM, provider activation, new dependency, cost or publication.

### Criteria and validation
- PASS 14 focused tests (7 existing P0 tests + 7 new) via
  `python -m unittest discover -s tests -p "test_*registry*.py" -v`.
- PASS `python -m compileall -q vbp tests` for fetched/changed subset.
- Full suite and two CLI regressions: NOT_RUN locally (no complete checkout or
  pytest); required GitHub CI. Independent: false. No production data inspected
  or modified during implementation.
- Rollback: revert focused PR; no schema migration. CLI flag is opt-in.

### Auditoria transversal (read-only)
| Project / evidence | Finding and disposition |
|---|---|
| Biblr GTI, Trend report, editorial scorer; main 2ba32c24 | Existing aggregates lack verified per-observation binding; preserve them as triage only; defer scorer integration until provenance. |
| ICS marketplace_trends.py blob 4076a1044e555706259d3317003d157f273d2497 | Bounded payload, explicit provenance and fail-closed pattern reused conceptually; no marketplace code/dependency or data transplanted. |
| PIA Opportunity Learning spec blob e9f028b8727c9507710005e8b5f7f76b784d4d5c | Unknown data remains unknown, no auto-promotion. Reused as policy, not runtime. |
| AVP Execution Board blob 2f2e3beb52ce08b923cf473768d2f4bba9dd3cd0 | WIP=1 stays Biblr; ICS paused, PIA frozen; M2-01B remains blocked. |
| External: [RFC 8259 §4](https://www.rfc-editor.org/rfc/rfc8259#section-4), [Python json docs](https://docs.python.org/3/library/json.html) | Duplicate names have inconsistent interpretation; use stdlib hooks to reject duplicate keys and non-standard constants. No new dependency or third-party code; maintenance follows existing Python baseline. |

No additional external package is justified: standard library already fits
Python >=3.11, zero incremental cost, no extra license dependency, small
integration surface. Do not adopt an additional store or orchestration service.
Prior external source candidates remain pending terms/quota/rights review;
do not repeat completed DSS001 audits. No other repository changed.

## 3. Próximos passos
Next action (agent): bind existing source-specific RSS/CSV adapters to the
Observation contract with explicit provenance and reviewed manifests. M2-01B
remains BLOCKED until actual zero-cost authorized evidence is available; no
shortlist or editorial opportunity ranking claimed. Owner input only when
actual data/access or a reserved gate is needed.
