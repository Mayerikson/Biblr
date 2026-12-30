# ADR-027 — Biblr Multimodal Intelligence

- **Status:** ACCEPTED — architectural direction approved; implementation not started by this ADR.
- **Date:** 2026-12-17.
- **Approver:** project owner, through explicit decisions in the design review.
- **Scope:** `video-biblico-pipeline` and future shared Biblr Core capabilities.
- **Explicit exclusion:** Intelligence Commerce Studio (ICS). No ICS source, configuration, data, credentials, or runtime is changed by this decision.
- **Related:** ADR-019 (model benchmark), ADR-020 (editorial intelligence), ADR-021 (visual intelligence), ADR-024 (human governability), ADR-026 (editorial profile isolation), `IMAGE-BUDGET-MVP-PLAN.md`, `IMAGE-PROVIDER-STRATEGY.md`, `VOICE-LAB.md`, `VOICE-LAB-MULTIPROVIDER.md`, `AGENTIC-ARCHITECTURE.md`.

## 1. Context and approved decisions

Biblr already contains modality-specific components: a portable LLM client with OpenAI-compatible providers, an existing budget abstraction, image generation paths including Cloudflare, a versioned voice library and TTS provider adapters, persistent TTS reservations, media manifests and hashing, observability, and FFmpeg-based audiovisual rendering. These components have different maturity and authorization states. A single unified router does not yet exist.

The owner approved the following decisions:

1. **Full scope:** build a unified architecture covering all seven capabilities defined in section 3.
2. **Native voice library:** keep and extend Biblr's existing Voice Library, profiles, provenance, rights checks, approvals, and Charon-specific authority. Do not create a parallel voice catalog.
3. **Both video paths:** support optional AI-generated video/clips and preserve deterministic FFmpeg assembly/rendering. AI generation must not replace FFmpeg.
4. **Central model access:** use OpenRouter as the preferred central gateway for compatible LLM models, while keeping specialized provider adapters independent.
5. **Biblr-owned orchestration:** model/provider selection, budgets, policy, fallback, audit, and execution state belong to Biblr—not to OpenRouter or an external gateway.
6. **Choice of model:** allow explicit manual selection or policy-based automatic selection by task.
7. **Cost authorization:** any fallback or alternative that can incur a charge, consume a paid quota, or has unknown cost requires explicit owner authorization before execution.
8. **No ICS changes:** ICS is reference material only; it is not a dependency or implementation target.

These decisions approve the architecture and specification, not live provider calls, new subscriptions, paid experiments, production activation, or public publishing.

## 2. Architectural principles

- Preserve working code and contracts; refactor incrementally behind adapters rather than rewrite modality pipelines.
- Prefer OpenRouter for compatible text/multimodal LLM calls; use direct specialist adapters when the task, media format, latency, rights, or provider API requires them.
- Keep routing deterministic and policy-driven. A model may recommend a route, but it cannot grant permissions, increase budgets, authorize spending, or alter workflow state.
- Use the smallest/least expensive model that meets the task's measured quality and capability requirements; escalate to a larger model only when the policy allows it.
- Treat every provider, model, voice, endpoint, price, and capability as versioned configuration/evidence, not as a permanent assumption.
- Default to local/offline, mock, or DRY_RUN behavior where available. Remote execution is opt-in and separately authorized.
- Keep editorial profile isolation, source provenance, rights, and human review gates independent of model selection.
- No silent paid fallback, hidden model substitution, unbounded retry, or automatic account/quota workaround.
- Never store API keys in Git, TOML examples, logs, reports, prompts, or generated artifacts.

## 3. Capability scope

| Capability | Responsibility | Existing baseline / target boundary |
|---|---|---|
| Text Intelligence | Research assistance, planning, extraction, classification, reasoning, script support, translation, structured output | Extend `vbp/llm.py` and existing OpenAI-compatible provider support; do not replace editorial evidence gates. |
| Image Generation | Generate/edit scene assets and thumbnails | Preserve `vbp/media.py`, Cloudflare path, manifest, hashes, and image strategy; add specialist adapters only behind a common contract. |
| Image Understanding | Caption, classify, inspect, compare, OCR/visual evidence support | New capability contract; use a compatible multimodal LLM or specialist adapter. It must not silently treat generated descriptions as verified facts. |
| Voice Intelligence | Voice profiles, TTS synthesis, voice selection and evaluation | Extend the existing Biblr Voice Library and `vbp/voices.py` / `vbp/tts_providers.py`; retain identity, rights, consent, and Charon restrictions. |
| Audio Intelligence | Speech-to-text, audio inspection, segmentation, quality analysis and post-production | Add STT/analysis adapters and integrate with existing audio files, hashes, manifests, FFmpeg and the proposed Audio Post-Production Engine. |
| Video Intelligence | Video/frame understanding, scene description, transcript alignment, summarization and visual QA | New orchestration capability built from authorized frame extraction, audio transcription and multimodal analysis; direct video input is optional and capability-gated. |
| Video Production | AI-generated clips where authorized, plus deterministic editing, composition, subtitles, audio and final rendering | Preserve FFmpeg renderer and existing storyboard pipeline. AI video generation is an optional upstream asset producer, never a replacement for final assembly. |

A provider is eligible only for capabilities explicitly declared and verified in its registry entry. A model that accepts image input is not automatically an image generator; a TTS model is not an STT model; a video understanding endpoint is not a video generation endpoint.

## 4. Target architecture

```text
                         OWNER / EDITOR
                 intent · mode · approval · budget
                                |
                                v
+------------------------------------------------------------------+
|                       BIBLR ORCHESTRATOR                         |
|                                                                  |
|  Task classifier -> Policy engine -> Capability router           |
|                          |                 |                     |
|                          v                 v                     |
|                 Authorization gate    Provider registry          |
|                          |                 |                     |
|                          +--------+--------+                     |
|                                   v                              |
|                       Provider adapters                          |
|              +--------------------+---------------------+       |
|              | OpenRouter adapter / OpenAI-compatible   |       |
|              | Specialist image, TTS, STT, video adapters|       |
|              | Local/offline adapters                    |       |
|              +--------------------+---------------------+       |
|                                   |                              |
|                                   v                              |
|       Budget/reservations · cache · retries · circuit breaker    |
|       State/manifest · provenance · observability · audit        |
|                                   |                              |
|                                   v                              |
|       Editorial gates · human review · FFmpeg production         |
+------------------------------------------------------------------+
```

The router is an internal Biblr service/module, not a new paid gateway. It must not require OmniRoute. OmniRoute may be reconsidered only if a later benchmark demonstrates a concrete operational advantage that justifies the extra deployment, credentials, failure domain, and maintenance. OpenRouter remains an external model gateway, not the owner of Biblr policy or state.

### 4.1 Core contracts

The implementation should introduce versioned, provider-neutral contracts equivalent to:

- `CapabilityRequest`: task ID, modality/capability, operation, input references/hashes, language, editorial profile, quality constraints, privacy/retention class, requested mode, and idempotency key.
- `ProviderCapability`: provider/model/version, supported operations and input/output formats, languages, context/size limits, streaming/batch support, regional/privacy constraints, commercial-use constraints, and status.
- `RouteDecision`: selected provider/model, alternatives considered, policy version, reason codes, benchmark evidence, price snapshot, and whether human authorization is required.
- `UsageEstimate`: unit, quantity, currency, estimated cost, price source/version/timestamp, uncertainty, and expiration.
- `ExecutionResult`: status, normalized artifact/reference, provider/model, remote request ID, latency, usage returned by provider, estimated/actual cost state, retry count, and safe error code.
- `AuthorizationGrant`: owner approval scoped to operation, provider/model or approved set, maximum spend, currency, episode/day/run limits, expiry, and the price/policy snapshot approved.
- `AssetProvenance`: source/provider/model, prompt/template version, input and output hashes, timestamp, license/consent evidence, transformations, and human-review state.

Provider adapters may implement only the operations they actually support. Missing optional fields must be explicit; unknown cost is not zero.

### 4.2 Registry and configuration

The provider registry is the source of truth for routing eligibility. Each entry must declare:

- stable provider and model IDs, version, endpoint family and adapter version;
- capabilities and supported operations;
- language, formats, size/context, resolution, duration and rate limits where applicable;
- authentication variable names (never credential values);
- pricing unit, currency, source URL, verification time, validity and uncertainty;
- data handling, retention, region and commercial-use terms;
- benchmark status and quality thresholds;
- enabled/disabled state and authorization class.

Configuration separates provider availability from provider approval. A configured credential does not imply permission to spend. An adapter being implemented does not imply that its remote service has been tested or approved.

### 4.3 Manual and automatic selection

**Manual mode:** the owner pins provider/model/voice for a task or profile. The router validates capability, policy, price and authorization; it must not silently replace the pinned selection.

**Automatic mode:** Biblr filters the registry to providers that satisfy the task contract, privacy/rights constraints, language, quality threshold, price freshness, authorization grant, and remaining budget. It then ranks only eligible candidates using recorded criteria: task-specific benchmark quality, estimated cost, latency/reliability, and operational constraints. The selected route and rejected candidates are recorded with reason codes.

Automatic selection does not mean automatic permission. If no eligible candidate remains, return `BLOCKED` or `NEEDS_APPROVAL`; do not invent a route.

## 5. Cost, authorization and fallback policy

### 5.1 Non-negotiable spending rule

Before any remote call that can incur a charge, consume a paid credit/quota, or has unknown pricing:

1. Resolve the exact provider, model, operation and pricing unit.
2. Obtain a current price snapshot from an official source or authorized provider account.
3. Estimate the complete planned operation, including expected output units and bounded retries.
4. Reserve the amount against persistent run/episode/day limits.
5. Verify a valid owner authorization grant covers this provider/model and maximum amount.
6. Only then dispatch the request.

If pricing is missing, stale, ambiguous, not comparable, or cannot be bounded, live execution is blocked. A free-tier label or promotional credit is not proof of zero cost. Quota exhaustion, overage billing, minimum charges, currency conversion and taxes must not be assumed away.

### 5.2 Alternative provider / fallback

- No cross-provider fallback is automatic when the alternative may cost money or its cost is uncertain.
- On failure, the router may present a recommendation containing provider/model, capability fit, reason for fallback, price snapshot, estimated maximum cost, data handling and remaining budget.
- Execution waits for explicit owner authorization. The approval must cover the proposed alternative and its cap; approval for one provider/model does not authorize another.
- A previously approved allowlist can authorize automatic selection only within its explicit scope and spending ceiling. It must be revocable and expire.
- A verified no-charge alternative may be selected automatically only if its quota, terms and no-charge status are current and the owner has enabled that policy. Otherwise ask.
- No fallback may bypass rights, consent, editorial, privacy, model provenance or Charon gates.

### 5.3 Failure classes and handling

| Failure | Required behavior |
|---|---|
| Invalid request / unsupported capability | Fail fast; no retry and no provider substitution. |
| Authentication / permission failure | Disable that provider for the current run; report configuration error; do not try another paid provider. |
| Rate limit / quota exhausted | Respect provider retry guidance; do not rotate accounts; request approval before a paid alternative. |
| Timeout before dispatch is known | Mark outcome ambiguous; reconcile request status if supported; do not blindly resend a potentially billable generation request. |
| Provider timeout / connection loss after dispatch | Preserve reservation and remote request ID if available; mark `UNKNOWN` until reconciled; do not duplicate generation. |
| Transient 5xx / retryable error | Bounded retry only when the same-provider retry policy and already-approved budget cover it; generation retries default to zero unless idempotency is guaranteed. |
| Invalid or low-quality output | Validate and mark `REVIEW` / `FAIL`; regeneration is a new billable action and requires remaining approved budget. |
| Price changed / budget exceeded | Block before dispatch; require a new estimate and authorization. |
| Rights, consent or provenance missing | Block, regardless of price or provider availability. |

Use explicit terminal/intermediate statuses such as `PASS`, `REVIEW`, `FAIL`, `BLOCKED`, `NEEDS_APPROVAL`, `UNKNOWN`, and `CANCELLED`. Never report a failed/ambiguous remote call as free or successful.

## 6. Model and modality strategy

### 6.1 Text and reasoning

- OpenRouter is the preferred central gateway for compatible LLM calls.
- Retain the existing `OpenAICompat` abstraction and add explicit OpenRouter configuration/model identifiers, price metadata, usage reconciliation and route audit.
- Allow local/offline models and direct specialist providers as separately registered adapters.
- Use SLM/smaller models for bounded extraction, tagging, formatting and classification when benchmarked adequate; use larger LLMs for complex synthesis, reasoning and long-context tasks.
- Preserve structured-output validation, prompt/data isolation, cache hashing, editorial-profile isolation and existing evidence gates.
- Replace the current implicit provider-chain behavior with authorization-aware routing: a provider failure must not automatically advance to a potentially billable provider.

### 6.2 Images

- Preserve the current image stage, Cloudflare adapter, placeholders/external workflow, manifests, input hashes and asset reuse.
- Implement the provider-neutral image budget and adapter contract described in `IMAGE-BUDGET-MVP-PLAN.md`; that document's persistent budget layer remains a design item until verified in code.
- Image generation and image understanding are separate operations and budgets.
- Cache hits consume no new generation budget. Unknown/stale pricing blocks live generation. Generation retries default to zero.
- Every image must retain prompt, model/provider, hash, rights and human review provenance.

### 6.3 Voice and audio

- Extend the existing Biblr Voice Library at its configured workspace path; do not copy ICS data or code.
- Keep provider/model/voice ID/language/format and sample/reference hashes bound to versioned profiles.
- Preserve voice rights, consent, capture provenance, human listening/evaluation, explicit selection and revocation.
- Charon remains a restricted, explicitly authorized profile tied to its existing provider/model/reference hash and authority dispatch. It cannot be routed to a substitute voice/provider by generic fallback.
- Keep current TTS adapters and per-provider pricing units. Add STT, audio analysis and post-production adapters under separate capability contracts.
- Original audio is immutable; processed derivatives record parameters, hashes and before/after metrics. Perceptual quality still requires human review.

### 6.4 Video intelligence and production

- Video intelligence may combine frame extraction, OCR/visual inspection, STT, timestamps and multimodal model analysis. Every derived description is an analysis result, not verified source evidence.
- AI-generated video/clips are optional assets with provider/model, prompt, duration, resolution, cost, rights and provenance. They require explicit authorization before paid generation.
- FFmpeg remains the deterministic assembly/rendering engine for scenes, audio, subtitles, transitions and final output.
- A video-generation provider failure must not silently replace a clip with a paid alternative or alter the storyboard. The stage blocks or asks for approval.
- Final outputs continue through existing technical, editorial, factual, rights and human approval gates.

## 7. Preservation and migration boundaries

The implementation must first add characterization tests around existing behavior, then integrate incrementally. At minimum, preserve:

- `vbp/llm.py`, `vbp/budget.py`, `vbp/state.py`, and `vbp/obs.py` contracts where possible;
- `vbp/media.py`, `Manifest`, image hashes/cache/reuse and existing Cloudflare behavior;
- `vbp/voices.py`, `vbp/tts_providers.py`, voice profile workspace, pricing units and TTS reservation ledger;
- `vbp/voice_authority.py`, Charon authorization, capture provenance and hash binding;
- `vbp/renderers/ffmpeg.py`, storyboard, scene IDs, subtitle synchronization and render validation;
- editorial profile isolation, evidence manifests, rights gates and human approvals.

Changes to public CLI flags, configuration keys, persisted SQLite schemas, manifests, or artifact formats require explicit migrations, compatibility tests and rollback documentation. Do not remove a provider or rename a configuration key as an incidental part of router work.

**ICS boundary:** do not modify `Mayerikson/intelligence-commerce-studio`; do not import its modules, credentials, database, voice profiles, audio samples or runtime. Its prior Voice Intelligence work informed the audit only. Any future interoperability would require a separate ADR and explicit approval.

## 8. Implementation plan

Implementation is staged. Each phase has its own PR, tests and acceptance gate; no phase automatically authorizes paid live calls.

| Phase | Scope | Exit criteria |
|---|---|---|
| P0 — Baseline | Inventory existing providers, commands, configs, tests, price sources, persisted budgets and live flags | Verified capability matrix; characterization tests; gaps and migration plan |
| P1 — Contracts and registry | Versioned request/result/capability/price/authorization contracts; registry; policy engine | Schema validation, deterministic route decisions, no network calls |
| P2 — Text routing | OpenRouter adapter/configuration, manual/automatic policy, authorization-aware fallback | Mocked contract tests; current LLM tests preserved; paid fallback blocked without grant |
| P3 — Image | Persistent image reservations, registry adapter integration, image understanding | Cache and provenance preserved; stale/unknown prices blocked; no silent fallback |
| P4 — Voice and audio | Voice Library integration, TTS route policy, STT/audio analysis contracts | Charon invariants preserved; rights/consent gates; deterministic offline tests |
| P5 — Video | Video intelligence pipeline, optional AI clip adapter, FFmpeg integration | FFmpeg baseline unchanged; AI generation isolated, budgeted and provenance-bound |
| P6 — Control plane | CLI/configuration first, then panel for mode, provider/model, budget, approvals, history and diagnostics | Manual/automatic behavior demonstrable; no hidden paid action |
| P7 — Release acceptance | Full offline suite, platform checks, security review, benchmark and separately authorized live smoke tests | Documented PASS per capability; owner approves production enablement separately |

The first implementation PR should be limited to P0/P1 design contracts and characterization tests. Do not implement every adapter in one change. Do not delay the current documentary MVP or its C0–C7 production gates.

## 9. Testing and acceptance criteria

Required automated tests include:

- provider registry schema, duplicate IDs, unsupported capabilities and disabled providers;
- deterministic manual and automatic route selection, including reason codes;
- stale/unknown/zero/changed pricing and currency/unit conversions;
- authorization scope, expiry, revocation, per-call/episode/day caps and concurrent reservations;
- paid alternative blocked without an explicit matching grant;
- provider authentication failure, rate limit, timeout ambiguity, 5xx, malformed output and bounded retries;
- idempotency, restart recovery, duplicate prevention and reconciliation of unknown outcomes;
- cache hit with zero new provider call/reservation;
- secret redaction and safe error reporting;
- modality-specific format, size, language, rights and provenance validation;
- Charon provider/model/reference-hash and authority invariants;
- image manifest compatibility and FFmpeg audiovisual synchronization;
- offline test suite with network blocked, plus Windows and Linux checks.

A capability is not production-ready merely because unit tests pass or an adapter exists. Production readiness requires verified current provider terms/prices, authorized account access, representative benchmark, privacy/rights review, successful controlled smoke test under an explicit cap, and human acceptance of outputs.

## 10. Out of scope

- Rewriting the existing media pipeline or replacing FFmpeg.
- Replacing the Biblr Voice Library or copying ICS Voice Intelligence implementation/data.
- Making OmniRoute a required dependency.
- Automatic provider/account creation, temporary-email rotation, quota evasion or billing circumvention.
- Automatic paid fallback, subscriptions, credit purchases, or model upgrades.
- Autonomous public publishing or external distribution.
- Automatic approval of factual, historical, theological, visual, audio or voice outputs.
- Treating a model-generated description as source verification.
- Enabling all providers or remote transports by default.

## 11. Final decision

The owner has approved the **full Biblr Multimodal Intelligence architecture**, the **existing Biblr Voice Library**, and **AI video generation alongside FFmpeg production**. OpenRouter is the preferred central gateway for compatible LLM models; Biblr retains its own routing, authorization, budget, adapter and governance layers.

The approved spending rule is strict: **no potentially billable alternative or fallback executes without an explicit authorization grant covering that provider/model and cost ceiling**.

This ADR records the final architecture and implementation sequence. It does not claim that the unified router, all seven capabilities, missing adapters, or the control panel have already been implemented.
