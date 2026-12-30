# ADR-025 — Multi-Editorial Architecture and Biblr Kids Boundary

- **Status:** PROPOSAL — awaiting owner review and approval
- **Date:** 2026-12-07
- **Scope:** Biblr production platform and future editorial units
- **Related:** ADR-018 (Perennial Adaptive Enterprise), ADR-023 (Distribution Boundary), ADR-024 (Human Governability), `AGENTIC-ARCHITECTURE.md`, `AGENTIC-CONTRACTS.md`, `ACTION-AUTHORIZATION-CORE.md`

## 1. Context

Biblr currently has an established biblical-video production direction and an evolving pipeline for research, evidence, scripts, storyboards, media, narration, rendering, quality checks, and publication preparation.

The owner wants to evaluate a second editorial line for children's audiovisual content, provisionally called **Biblr Kids**. The intended formats include original music, animated stories, and educational content. The broad audience hypothesis is ages 2–9, but this range must be segmented into age-appropriate editorial profiles rather than treated as one undifferentiated audience.

The final consumer-facing brand name is deliberately undecided. This ADR establishes architectural boundaries only; it does not approve a brand, channel launch, production schedule, monetization plan, or implementation.

The expansion must not destabilize the existing biblical pipeline, mix editorial knowledge, weaken human governance, or collapse the production/distribution boundary already defined by ADR-023.

## 2. Decision

Adopt a **multi-editorial architecture** in which Biblr may host multiple editorial units over time, while each unit has explicit identity, configuration, knowledge, assets, policies, approvals, and performance records.

The architecture follows these rules:

1. **Biblr Core remains the shared production foundation**, but capabilities are shared only through explicit, versioned contracts and compatibility checks.
2. **Editorial units are isolated contexts**, not merely labels attached to episodes.
3. **Biblr Biblical remains the protected existing unit.** Its current behavior, data, prompts, assumptions, and release process must not change as a side effect of introducing Kids.
4. **Biblr Kids is a provisional internal identifier**, not an approved public brand name.
5. **Distribution remains an adjacent system**, as defined by ADR-023. Biblr produces and validates publication packages; it does not absorb platform connectors or treat package export as publication.
6. **Human authority and auditability apply to every editorial unit**, following ADR-024 and the applicable authorization boundaries.
7. **No multi-agent runtime, new external connector, or automated public publishing is introduced by this ADR.**

## 3. Editorial unit model

An editorial unit is a versioned configuration boundary that declares at least:

- stable internal `editorial_unit_id`;
- display name and brand status (provisional or approved);
- mission, positioning, and editorial principles;
- supported formats and content types;
- audience profiles and age-appropriateness rules;
- language, locale, and accessibility requirements;
- prompt/configuration bundle versions;
- knowledge namespace and allowed source classes;
- asset namespace and rights requirements;
- quality gates and human approval roles;
- export profile and distribution metadata;
- retention, privacy, and analytics rules.

An episode or production job must reference exactly one primary editorial unit and one versioned editorial profile. Cross-unit reuse must be explicit, licensed where required, recorded in provenance, and reviewed; it must never happen through implicit shared context.

## 4. Biblr Kids editorial scope

### 4.1 Provisional content pillars

The initial product hypothesis covers three formats:

- **Music and movement:** original songs, rhythm, movement, and musical learning.
- **Stories and adventures:** original characters, short narratives, friendship, imagination, and age-appropriate problem solving.
- **Playful learning:** colors, shapes, numbers, animals, nature, and everyday knowledge.

These are editorial hypotheses for validation, not implemented capabilities or a commitment to publish all formats immediately.

### 4.2 Audience segmentation

The broad 2–9 age hypothesis must be represented through separate profiles:

- **Early Kids:** ages 2–5 — simpler language, short narrative units, repetition used purposefully, concrete concepts, and age-appropriate pacing.
- **Junior Kids:** ages 6–9 — more developed stories, curiosity, challenges, and explanations with greater narrative complexity.

Every content item must declare its intended primary profile. Content must not be labelled as suitable for the entire 2–9 range merely to maximize reach. Age ranges are editorial planning defaults and do not replace platform audience classification or applicable legal requirements.

### 4.3 Brand decision deferred

The public brand name, logo, visual identity, channel structure, character names, and launch positioning remain undecided. They require a separate validation and approval process after the pilot concept and production constraints are understood.

## 5. Isolation boundaries

The following information must be namespaced by editorial unit and must not be silently shared:

| Domain | Required boundary |
|---|---|
| Editorial policy | Separate principles, exclusions, and review criteria |
| Audience | Separate age profiles, language, and suitability checks |
| Knowledge | Separate retrieval namespaces, source allowlists, and context assembly |
| Prompts and configuration | Versioned unit-specific bundles |
| Episodes and workflow state | Unit ownership on every episode/job |
| Assets | Separate catalogs, provenance, and reuse permissions |
| Intellectual property | Character, music, script, and license records |
| Quality assurance | Unit-specific checks plus shared technical checks |
| Approvals | Approval scope bound to unit, content, and applicable action |
| Analytics | Separate unit/content metrics and definitions |
| Publication packages | Unit identity and audience metadata preserved in export |

A shared technical service may be reused only when it is editorially neutral or receives an explicit unit-specific profile. Retrieval must not combine Biblical and Kids knowledge by default. A model must not infer or import theological, educational, character, or audience assumptions from another unit unless an explicitly approved cross-unit reference is supplied.

## 6. Shared Core capabilities

The following may become shared services behind stable contracts, subject to compatibility review:

- deterministic orchestration and workflow state;
- provider/model adapters and bounded budgets;
- media processing and rendering primitives;
- asset metadata and provenance primitives;
- technical quality checks;
- observability and operational diagnostics;
- policy evaluation and authorization interfaces;
- export/package generation.

Sharing a service does not imply sharing its database records, prompts, knowledge, credentials, or editorial decisions. The implementation may remain in one process and one repository initially; this ADR does not require microservices, distributed infrastructure, or a new framework.

If an existing capability embeds Biblical-specific assumptions, it must not be reused by Kids until those assumptions are isolated behind an explicit profile or adapter and regression-tested. Where safe extraction is not economical, a separate implementation is preferable to a risky refactor of the established path.

## 7. Distribution boundary

ADR-023 remains authoritative:

- Biblr is responsible for producing and validating editorial artifacts and a versioned publication package.
- The adjacent Distribution system imports the package, applies platform-specific metadata, schedules jobs, enforces publication authorization, and records external outcomes.
- The two systems do not share internal databases.
- Publication status and platform credentials remain in the Distribution boundary.
- A successful export is not evidence of upload, scheduling, or publication.

Kids-specific audience classification and metadata must travel in the package contract. The Distribution system must preserve them and must not infer that all content from a Kids unit has an identical platform classification without item-level evaluation.

## 8. Human governance, child safety, and rights

ADR-024 applies to all units. For Kids, the editorial and operational gates must additionally address:

- age suitability, language, themes, pacing, and emotional intensity;
- factual review for educational claims;
- avoidance of dangerous imitation, manipulative calls to action, and inappropriate commercial pressure;
- platform audience classification based on the actual intended audience and content, not on a revenue preference;
- human review of scripts, audio, visuals, metadata, and final exports;
- documented provenance and commercial-use terms for generated and third-party assets;
- ownership/permission records for characters, music, lyrics, voices, performances, fonts, and other materials;
- privacy minimization, with no collection of children's personal data in the initial MVP.

No content may be published externally solely because an agent or automated quality check marks it as ready. Required human approval and the applicable action authorization must be enforced at the external-effect boundary.

### 8.1 Action Authorization status

The Action Authorization Core added in the current mainline is a persistence/domain foundation for payload-bound, one-time authorization records. Its own documentation explicitly states that it does not authenticate a human and is not yet integrated into the YouTube LIVE executor.

Therefore, this ADR does not claim that end-to-end human identity verification or LIVE publication enforcement is complete. Kids publication must not be enabled until the trusted identity adapter, authorization validation, executor enforcement, and bypass-path tests are implemented and reviewed.

## 9. Intellectual property and asset model

Kids content is expected to rely on recurring characters, original music, environments, and reusable visual assets. These should be treated as controlled intellectual-property records, not as untracked files.

A future asset/IP registry should record, where applicable:

- asset identifier, type, version, and editorial-unit owner;
- creator/source and creation method;
- source files and derived files;
- license/permission basis and commercial-use status;
- attribution and usage restrictions;
- links to character, episode, music, or series records;
- approval and change history;
- content hashes and provenance.

A character bible and visual bible are future product artifacts, not deliverables implemented by this ADR. Reuse across episodes requires stable references and continuity checks. Reuse across editorial units requires explicit review and rights clearance.

## 10. Adoption strategy

Adopt incrementally, with no behavioral change to the existing Biblical pipeline in the documentation phase.

1. **Architecture baseline:** inventory current Biblical-specific assumptions, data paths, prompts, assets, policies, and export behavior.
2. **Contracts:** define editorial-unit and editorial-profile schemas, versioning, validation, and migration rules.
3. **Isolation tests:** prove that unit selection scopes knowledge, assets, configuration, workflow state, and outputs.
4. **Neutral capability assessment:** identify which existing services can be reused without importing Biblical assumptions.
5. **Kids foundation:** add the unit configuration and isolated registries only after contracts and tests are approved.
6. **Creative pilot:** separately approve brand, character bible, music/voice workflow, and three representative pilot formats.
7. **Distribution pilot:** validate package metadata and audience classification; keep publication gated and controlled.
8. **Scale decision:** use measured quality, production time, correction rate, and unit cost before increasing output volume.

Each implementation step must be independently reversible and must preserve existing workspaces and artifacts.

## 11. Non-goals

This ADR does not:

- choose or register the final Kids brand;
- create a YouTube channel or publish content;
- implement animation, music generation, TTS, or a new renderer;
- introduce new agents or a multi-agent framework;
- implement multi-tenancy or distributed services;
- merge Biblical and Kids databases or knowledge bases;
- move Distribution into Biblr Core;
- approve affiliate links, sponsorships, merchandise, or checkout;
- claim legal clearance, platform compliance, monetization eligibility, or production readiness.

Commercial models and monetization experiments require separate decisions and must not influence factual, educational, or age-appropriateness reviews.

## 12. Consequences and trade-offs

### Positive

- allows new editorial products without rebuilding the production foundation;
- protects the current Biblical pipeline from unrelated changes;
- makes knowledge, rights, assets, and audience boundaries explicit;
- enables reuse of genuinely neutral infrastructure;
- creates a controlled path for future formats and business lines.

### Costs and risks

- requires explicit schemas, namespaces, migration discipline, and regression tests;
- some existing pipeline components may prove too domain-specific to share;
- stronger isolation can duplicate some configuration or storage;
- editorial review and rights management add operational work;
- a broad audience hypothesis may fragment production unless profiles are kept distinct.

The preferred trade-off is explicit isolation first and reuse second. Avoid premature abstraction.

## 13. Acceptance criteria for this ADR

This proposal is ready for owner approval when reviewers confirm that:

1. Biblr Biblical remains the protected existing editorial unit.
2. Biblr Kids is provisional and its public brand remains undecided.
3. Each content item belongs to one primary editorial unit and one versioned audience profile.
4. Knowledge, assets, prompts, approvals, policies, and analytics are isolated by unit.
5. Shared capabilities require explicit contracts and compatibility tests.
6. ADR-023's separate Distribution boundary is preserved.
7. ADR-024's human-governance principles apply to every unit.
8. The incomplete LIVE identity/authorization integration is accurately disclosed.
9. This ADR introduces no runtime behavior or claim of implementation.
10. Future implementation is incremental, testable, and reversible.

## 14. Validation evidence and limitations

This is a documentation-only architectural proposal. It does not modify runtime code and does not claim runtime tests, child-safety certification, legal review, platform approval, OAuth validation, or real publication tests.

Review should verify consistency with ADR-018, ADR-023, ADR-024, the current Policy Core, and the Action Authorization Core. Any conflict must be resolved explicitly before implementation.
