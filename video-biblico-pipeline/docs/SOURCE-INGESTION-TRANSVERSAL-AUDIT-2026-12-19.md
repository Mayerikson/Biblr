# Transversal Source Intelligence Audit — 2026-12-19

**Delivery:** BIBLR-MVP2-MOTION-001 · **WIP:** 1 · **Budget:** R$ 0 incremental
**Decision scope:** Biblr Source Ingestion Engine and international discovery, with read-only review of ICS, PIA and AVP.
**No cross-repository writes:** ICS remains paused; PIA remains frozen; AVP is governance-only.

## Executive conclusion

The remembered project is **SIRO-001 — Scalable Source Intelligence & Resource Optimization**, not a deployed search engine. ICS PR #194 merged the SIRO architecture document on 2026-12-17. SIRO is a valuable design reference for a multi-source, quota-governed, adaptive intelligence system, but its own status is documentation-only / post-MVP. It does not provide a ready-to-run India search engine or reusable connector implementation.

Biblr already has the most relevant technical foundation for editorial research: a Google Trends RSS collector that validates up to 32 ISO markets (with 11 curated country/locale mappings in the new engine), canonical source/topic/observation contracts, a research discovery adapter and a profile-scoped evidence store. The new Source Ingestion Engine must orchestrate and persist those capabilities, not replace them with a parallel source catalog or scoring system.

**India is partially supportable now:** the existing Google Trends RSS collector already includes `IN` in its seven-market default. The previous PR #181 draft accidentally narrowed this default; this audit corrects that regression. The existing Google Trends BigQuery international dataset is a second zero-card candidate, with an India-specific read-only Sandbox query pack added in this delivery. Neither source has been live-homologated in this session.

**India-local web search is not yet available as a verified zero-cost automated connector.** Biblr's DuckDuckGo adapter has no country selector. ICS's current Brave adapter sends only query/count, although the current Brave API supports country/language targeting; its quickstart requires an API key and credit card, even to access monthly credits, so it is outside the current no-card/R$0 boundary. DuckDuckGo documents `kl=in-en` for India but says its URL parameters are intended for individual use; apps/extensions must preserve branding and advertising. The current HTML extraction adapter must not be treated as a supported regional API. Official guidance: https://duckduckgo.com/duckduckgo-help-pages/settings/params ; https://api-dashboard.search.brave.com/documentation/services/web-search ; https://api-dashboard.search.brave.com/documentation/quickstart.

## 1. SIRO-001 — ICS

**Evidence**
- SIRO specification: `docs/siro-001/SIRO-001-SCALABLE-SOURCE-INTELLIGENCE.md`, SHA `5edfe87b666147b3b468c0adbbe0af756e866892`.
- PR #194 merged 2026-12-17; its delivery is documentation, not a running search service.
- Current provider port: `src/affiliate_automation/studio/providers.py`, SHA `5733e27b998cc9f616ba1f33beec283d8d43cee1`.
- Authorization policy: `src/affiliate_automation/studio/policy.py`, SHA `b7aacfa7523e8016bfe4426df6a88b8a2bbf1788`.
- Mercado Livre Trends adapter: `src/affiliate_automation/studio/marketplace_trends.py`, SHA `4076a1044e555706259d3317003d157f273d2497`.

**What is reusable as a pattern**
- Versioned source registry and explicit per-source grants.
- Separate technical reliability, evidence quality/coverage, commercial usefulness and cost.
- Hard quota reservations, conservative limits, cache, deduplication, staggered refresh and resumable checkpoints.
- Preserve original signal semantics; correlate only after provenance and entity resolution.
- Treat foreign demand as a hypothesis until independently validated in Brazil.
- Keep owner decisions and rejected hypotheses in the audit trail.

**What is not reusable as an active Biblr connector**
- SIRO is a roadmap and source benchmark, not an implementation.
- ICS `BraveSearch` currently sends `q` and `count`; it does not set country or search language. Its authorization gate requires external-research permission, the search key and explicit zero-cost confirmation.
- ICS `marketplace_trends.py` is specifically a Mercado Livre Brazil adapter (`MLB` / `BR`) with OAuth and explicit authorization. It is not a global marketplace connector.
- SIRO lists India candidates such as Meesho, Flipkart/Shopsy, ShareChat and Moj, but their official API availability, terms, scopes, quotas and zero-cost access are not proven by that list.
- The SIRO document explicitly defers implementation until the ICS post-MVP gate. ICS remains paused in the portfolio's current active-delivery record; do not start or modify ICS as part of Biblr.

**Disposition:** adopt SIRO's architecture and governance patterns in Biblr; do not copy ICS code, credentials, product catalog, commercial score or provider assumptions.

## 2. Biblr — existing capabilities and gaps

**Evidence**
- `vbp/trend_intelligence.py`, SHA `d86b9aa22efed8032513a268911b97c5a6ef375e`: Google Trends RSS; ISO alpha-2 validation; maximum 32 markets; existing default `BR, US, GB, CA, AU, IN, JP`.
- `vbp/intelligence_registry.py`, SHA `2c1ed4e9f6fc46231799c683863cfb6661126560`: canonical Source, Observation, Alias and CanonicalTopic contracts.
- `vbp/registry_reporting.py`: manifest validation and metadata-readiness report; it deliberately does not approve source homologation or ranking.
- `vbp/research_discovery.py`, SHA `4f6539d7f82cf257ff6d6922d826229544f1c2e0`: bounded no-key DuckDuckGo HTML search; query-only request, no country/locale targeting.
- `vbp/global_topic_intelligence.py`, SHA `afa6038c5623b4910e0eeb149104b44e06d25aee`: current editorial triage fuses Trends, registered Alerts and profile-scoped Research Store evidence.
- Existing offline GDELT and Wikimedia converters emit the canonical `Observation` contract. They are not search-volume providers.

**Findings**
1. India was already present in the Trends RSS collector's default set. The source manifest had not granted India/English coverage, and the first PR #181 draft accidentally reduced the default market list. The revised PR restores all seven default markets, registers India/English plus Japan/Japanese query locales, and limits optional markets to the four additional curated mappings ES/MX/CN/RU. `ja` is an intelligence-query locale only; it does not enable Japanese content localization.
2. The current DDG adapter does not target India. A query mentioning India is not equivalent to a country-scoped result set.
3. The existing canonical `Observation` model must be the persistence contract. The revised PR stores its fields, validates through the dataclass and adds only source-specific detail JSON. The first draft's custom observation shape was a parallel contract and is removed.
4. Existing `global_topic_intelligence` remains the editorial triage consumer. The new source ledger does not silently add GDELT or Wikimedia metrics to an editorial score.
5. GDELT counts are media-coverage observations, not search demand or audience location. Wikimedia Pageviews are page attention with no audience-country field; `ZZ` remains a non-market sentinel. Neither can be used to claim India demand.
6. GitHub repository search was removed from the first PR draft: developer ecosystem stars/rank are not a useful Biblr editorial-demand signal and would add an unrelated source.

**Disposition:** Biblr remains the only repository changed in this delivery. The source engine reuses the existing Trends/Alerts stores, hardened fetcher, converters, SourceRegistry and Observation contract.

## 3. India — what can and cannot be searched now

| Capability | India coverage | Status / limitation |
|---|---|---|
| Google Trends Trending Now RSS | `geo=IN` | Existing supported market; included in restored seven-market default. Trending-item presence is not absolute search volume. |
| Google Trends international BigQuery | `country_code='IN'` | Public Top/Rising dataset candidate. Added bounded read-only Sandbox SQL; no query/export performed here. Confirm live national/region rows and schema before importing. |
| General web search | Not market-scoped in Biblr | Current DDG adapter sends query only. No claim of India-local result ranking. |
| Brave Search API | Technically supports country and search-language parameters | Current ICS adapter does not set them. Official quickstart requires a key and card to activate; not enabled under no-card/R$0 constraints. |
| India marketplaces/social platforms | Meesho, Flipkart/Shopsy, ShareChat, Moj are SIRO candidates | Official access, permitted fields, quotas and zero-cost terms not verified. No scraping, session reuse or undocumented endpoints. |
| GDELT | Global monitored-media coverage | `ZZ` country sentinel; cannot represent India audience demand. |
| Wikimedia Pageviews | Edition-specific page attention | API does not provide audience-country breakdown; `ZZ` sentinel. |

**India-first approach**
1. Collect the public Google Trends RSS market `IN` alongside the existing seven-market baseline.
2. Use the BigQuery Sandbox Top/Rising queries for `IN`; the Sandbox route is documented as usable without a billing account or credit card. Preserve exact SQL, partition date, row count, bytes processed and CSV SHA-256.
3. Keep English as the first curated query language for the India pilot. Hindi and other Indian languages require curated aliases, locale validation and separate evidence; never invent translations or transliterate silently.
4. Add a country-targeted web-search provider only after its official API, country/language parameters, terms, no-card access, quota and zero-cost status are verified.
5. Treat India marketplace sources as candidate research, not available connectors, until an official permitted API or owner-authorized export is proven.

Google's international Trends dataset documents approximately 50 countries, country/sub-region Top and Rising terms, daily data and a rolling five-year history. It is aggregated and normalized: equal scores in two countries do not imply equal search counts. This dataset provides Top/Rising discovery, not arbitrary full-web search.

## 4. PIA — role and reuse

**Evidence**
- PIA README SHA `c3e2760041f90fa387825eea5bdebd5df51e36a7`.
- Cross-Portfolio Intelligence SHA `40e296281daf5db8860527013d4c054c2e2bf3a1`.
- Knowledge Reuse Roadmap SHA `cefeda753b2bb3c269e3a3d4fc5c751bbfd765c8`.

PIA is frozen for new functionality and is specified as auditor/recommender, not an external source-search or ingestion runtime. Its useful patterns are provenance, epistemic states (Observed/Derived/Inferred/Hypothesis/Unknown/Contested), source rights, sanitization, contextual applicability assessment and human destination-owner approval.

**Disposition:** no PIA code, connector or raw project data is imported. PIA remains a read-only oversight/knowledge-reuse reference.

## 5. AVP — governance and portfolio control

**Evidence**
- Machine-readable `portfolio/active-delivery.yml`, SHA `ca0bd7b297af8ec60ae62503f6c5b59cf3e7758f`, records Biblr as active WIP=1 and ICS paused.
- `governance/AUTHORIZATION-POLICY.md`, SHA `f11e794b7b7da49e2c3a74f3e20c9a34ed5e80fa`, defines versioned grants, resource/tool allowlists, risk/spend/rate ceilings, expiry and revocation.
- Human-readable `portfolio/ACTIVE-DELIVERY.md`, SHA `30e34d36de605d5d657db572d2e9f4773e910041`, still shows the older 2026-12-15 ICS delivery. It is stale relative to the 2026-12-19 machine-readable WIP record.

**Disposition:** reuse AVP's deny-by-default, explicit grants, rate ceilings and WIP=1 as governance patterns. Do not modify AVP in this Biblr PR. Record the stale human-readable board as a separate AVP documentation reconciliation item; the YAML is the current machine-readable authority.

## 6. Architecture decision for Biblr

Build a **source federation**, not one monolithic search scraper:

1. **Source Registry:** the existing Biblr registry remains canonical for provider, countries, locales, terms, quota, classification, review and status.
2. **Query Planner (next slice):** accepts a canonical topic, explicit country and curated locale aliases; emits bounded source-specific tasks. Country, query language and editorial language must remain distinct. Missing aliases yield `UNRESOLVED`; no guessed translation.
3. **Provider adapters:** Trends RSS, registered Alerts feeds, GDELT and Wikimedia remain isolated. BigQuery import follows the real owner-run sample. A regional web-search adapter is a separate gated provider.
4. **Observation ledger:** persist the existing canonical Observation fields, append-only, with raw payload hash and request-context hash. Source-specific metadata stays in detail JSON.
5. **Research Store:** remains the evidence/source repository for cited documents; do not turn search snippets into verified evidence without retrieval, extraction and source review.
6. **Readiness and review:** use the existing SourceRegistry/CanonicalTopicRegistry and metadata-readiness report. Metadata eligibility is not homologation; ranking/publication remains blocked until independent source, coverage, rights and human-review gates pass.
7. **Source benchmark (later):** track technical availability, freshness, coverage, payload validity, cost and useful evidence separately. Add adaptive scheduling only after verified per-source grants and quota/reset semantics exist.

## 7. Delivery decisions and next steps

- [x] Inspect SIRO-001 and PR #194; establish it is a design specification, not a deployed engine.
- [x] Audit ICS provider ports, authorization and Brazil-only Mercado Livre Trends adapter.
- [x] Audit Biblr Trends, research, registry, converters and Global Topic consumer.
- [x] Audit PIA's frozen/read-only role and knowledge reuse specification.
- [x] Audit AVP WIP/authorization controls and record the stale human-readable board.
- [x] Restore Biblr's seven-market Trends default, including India and Japan.
- [x] Align source ingestion persistence with canonical Observation and metadata readiness.
- [x] Add India-specific BigQuery Sandbox Top/Rising and region-inventory SQL.
- [ ] Pass exact-head CI and merge PR #181 after review.
- [ ] Build the canonical market-aware query planner and curated alias workflow.
- [ ] Inspect actual India BigQuery export and homologate its live schema, coverage, freshness and terms.
- [ ] Benchmark country-targeted web-search providers that satisfy no-card/R$0; do not activate Brave under the current constraint.
- [ ] Research India marketplace sources only through official APIs/authorized exports.
- [ ] Add per-source grants, hard quota reservation, 429/reset handling and resumable scheduling before recurring execution.

No cross-repository code was copied. No credentials, paid calls, API activation, live BigQuery query, external deployment, recurring schedule or cost was used.
