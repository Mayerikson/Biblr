# P0 — Intelligence Registry contracts (2026-12-19)

Delivery: BIBLR-MVP2-MOTION-001 / M2-01; owner authorized development; WIP=1.
Scope: offline contract foundation, not an operational ingestion or ranking milestone.

## Source Registry
`vbp.intelligence_registry.Source` records stable source/provider identity, classification,
policy, proposed countries/locales, endpoint reference, terms/license references,
quota, zero-cost ceiling (micro-USD), reliability and dated review reference.
Unknown metadata remains unknown; no source receives implicit approval. Eligibility is
only a metadata check, not legal verification, live authorization or quota enforcement.
YouTube API provider IDs cannot enter the composable policy.

Candidate inventory from the existing approved specification (not a claim of access,
quota, license clearance or commercial permission):

| Candidate | Signal | Current runtime gate |
|---|---|---|
| Google Trends RSS / CSV | recent terms / historical series | NOT_HOMOLOGATED |
| Google Trends BigQuery public dataset | broad international discovery | NOT_HOMOLOGATED |
| Google Alerts / curated RSS | mentions | NOT_HOMOLOGATED; private URLs stay local |
| GDELT | news/events | NOT_HOMOLOGATED |
| Wikimedia | page attention | NOT_HOMOLOGATED |
| Baidu / Yandex / Naver | market-specific signals | UNVERIFIED |
| YouTube API / Analytics | isolated platform metrics | ISOLATED; no composite |

`Observation` preserves original value (including None), unit, source, market, locale,
query, series identity, granularity, window, timestamp and payload hash. The series key
is a necessary comparability check, not proof that independently scaled indexes can
be combined. No score transformation or aggregation occurs here.

## Canonical Topic Registry
Curated stable topic ID, definition, provenance and exact normalized aliases for
pt-BR, en, es, zh-CN and ru. NFKC/casefold/whitespace normalization preserves accents
and script. No automatic translation or fuzzy matching. Ambiguous aliases return
candidate IDs without selecting one; optional curated negative terms conservatively
exclude matching contexts using normalized substring matching (heuristic, not semantic
disambiguation). Unknown aliases remain unresolved. No topic shares or promotion
occurs automatically. Five-language test examples are synthetic, not market observations.

## Transversal audit — current main, read-only
- Biblr: existing `vbp/editorial_opportunity.py`, Trends, Alerts, Global Topic and Research
  Store are reusable; no replacement scorer, collector or storage service.
  [Specification](../editorial/EDITORIAL-OPPORTUNITY-AND-EXPERIMENT-INTELLIGENCE-001.md) already records
  external open-source candidates and license caveats. Preserve DSS001 frozen.
- ICS: [marketplace_trends.py](https://github.com/Mayerikson/intelligence-commerce-studio/blob/main/src/affiliate_automation/studio/marketplace_trends.py)
  provides bounded, fail-closed collection and provenance ideas. Reuse patterns only;
  commerce-specific endpoint, dependencies and data are not portable. ICS stays paused.
- PIA: [Opportunity Learning](https://github.com/Mayerikson/Portfolio-Intelligence-Agent/blob/main/docs/knowledge/OPPORTUNITY-LEARNING-SPEC.md)
  defines unknown evidence and non-automatic promotion; use conceptually. PIA remains frozen.
- AVP: [canonical board](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/active-delivery.yml)
  confirms WIP=1 active Biblr and M2-01B data gap; no board transition.
- Decision: standard-library-only immutable contracts, no added dependency/license burden,
  no provider calls or new cost. Integration risk is unreviewed alias/rights metadata; keep
  scoring integration disabled until validated. Existing open-source findings are reused,
  not newly verified. No other repository was modified.

## Validation
- PASS: `python -m unittest discover -s tests -p test_intelligence_registry.py -v` — 7 tests.
- PASS: `python -m compileall -q vbp/intelligence_registry.py tests/test_intelligence_registry.py`.
- NOT_RUN locally: full pytest (checkout failed TLS verification; pytest absent); GitHub CI requested.
- independent: false. No network collection, paid calls, media or publication.
- Remaining: persisted reviewed catalog, import adapter integration, actual source
  homologation, canonical topic corpus review, scoring/ranking integration, experiment
  persistence and learning loop. Existing SQLite remains untouched; real demand ranking
  BLOCKED. No claims of source reliability or editorial approval.

**Next action:** connect versioned source/topic manifests to the existing M2-01
offline reporting path, explicitly blocking unreviewed or unresolved signals.
