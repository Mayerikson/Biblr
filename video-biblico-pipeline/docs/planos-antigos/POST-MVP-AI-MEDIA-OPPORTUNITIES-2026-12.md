# Biblr — Post-MVP AI & Media Opportunities

> **18/12/2026:** a ordem histórica C0–C7 foi substituída pelo [plano MVP 2](MVP1-CLOSURE-MVP2-PLAN.md); candidatos seguem condicionados a prova isolada, direitos e orçamento zero. Não foram instalados.

**Status:** research register only; not implemented or authorized for the active MVP.  
**Priority boundary:** the first complete audiovisual episode and existing C0–C7 gates remain protected.  
**Related:** [Image Provider Strategy](../modelos/IMAGE-PROVIDER-STRATEGY.md)

## 1. Purpose

Preserve new references and identify possible improvements to image, video and local-inference workflows without expanding the active MVP or duplicating the Intelligence Commerce Studio's commercial content workflows.

## 2. Image generation and editing APIs

### Prodia and alternatives
Evaluate Prodia as one possible image-generation provider, alongside alternatives only when their official API, pricing, terms and output quality are verified.

Required adapter boundary:
- Provider-independent request/result contract.
- Explicit model, dimensions, parameters and reference-image permissions.
- Cost estimate before execution and actual-cost reconciliation.
- Queue, timeout, idempotency, bounded retries and cache.
- Provenance: provider, model, prompt version, timestamp, hash, rights and human review.
- Quality benchmark using fixed representative prompts.

The existing [Image Provider Strategy](../modelos/IMAGE-PROVIDER-STRATEGY.md) is the source of truth for evaluation gates and quota controls.

### Temporary email reference
Internxt Temporary Email was mentioned as a possible convenience for receiving test messages. It may be used only for legitimate manual testing where the target service permits it. Do not automate disposable-account creation, rotate identities or use temporary inboxes to bypass API quotas, free-tier restrictions, billing, identity checks or anti-abuse controls. Prefer a single authorized account, explicit usage budgets, caching and provider-approved quota requests.

## 3. Local inference candidates

| Candidate | Potential use | Required validation |
|---|---|---|
| llama.cpp / Llama App | Local model serving and OpenAI-compatible local API | Model compatibility, quantization, RAM/VRAM, throughput and quality |
| Inkling 2 Mini | Candidate open-weight model for image/text-aware workflows | Current official model card, license, image support, context, memory, quality and local runtime compatibility |
| Magnitude | Explore spreading model execution across GPU, RAM and storage | Hardware compatibility, actual latency, stability and total resource consumption |

No model is selected by newsletter claims alone. Run a reproducible benchmark against current workflow baselines. The owner's RTX 3050 6 GB is a constraint for VRAM-resident models; test CPU/RAM offload only in an isolated experiment and record speed/quality trade-offs.

## 4. Video and derivative content

ReelyToon and similar text-to-animation tools may be evaluated for short animated derivatives, explainers or concept tests. Before adoption, verify:
- Commercial-use rights and output ownership.
- Character consistency and scene-level control.
- Export resolution, aspect ratios, watermarking and duration limits.
- Cost/usage limits and data retention.
- Whether output can meet Biblr's editorial, historical and theological standards.

Do not replace the established FFmpeg/rendering pipeline or the human editorial gate based on a promotional demo.

## 5. Quality, rights and human review

Every generated asset must have traceable provenance. Review:
- Historical and contextual accuracy.
- Visual consistency across scenes.
- Anatomy, artifacts, typography and legibility.
- License, commercial rights and third-party reference permissions.
- Fit with the approved storyboard and narration.
- Human approval before inclusion or publication.

## 6. Experiments and promotion gates

1. **Research:** official documentation, license, pricing, limits and privacy.
2. **Benchmark:** fixed prompts/assets and a documented baseline.
3. **Isolated proof:** no writes to the active production pipeline.
4. **Decision:** adopt, defer or reject based on quality, cost, reliability and rights.
5. **Integration:** only after explicit owner approval and only if it supports a current milestone.

## 7. Explicit non-goals

- Interrupting the first-episode C0–C7 delivery.
- Building a second content-generation pipeline already covered by Biblr.
- Circumventing quotas or provider controls with temporary email/account rotation.
- Autonomous publishing or use of unreviewed generated media.
- Sending personal or third-party images without authorization.

**Current decision:** keep these items in the post-MVP research backlog. No API, model or video service is approved for production use by this document.

## 8. New candidates — December 2026

The following candidates were added from the owner's December 10 review. They are research items only; listing them does not mean they are installed, integrated, benchmarked, or approved for production.

### 8.1 HyperFrames — preferred first rendering experiment

Reference: https://github.com/heygen-com/hyperframes

Potential use:
- HTML/CSS-based video composition, motion graphics, titles, captions and transitions.
- Reusable documentary layouts and scene templates.
- Agent-assisted authoring of video compositions.

Validation:
- Confirm current repository activity, license and runtime requirements.
- Verify deterministic rendering, output formats, fonts, media handling and CLI behavior.
- Compare a representative DSS001 sequence with the existing FFmpeg output.
- Measure render time, output quality, reliability and integration/maintenance cost.
- Keep the current renderer and production pipeline intact during the proof of concept.

Decision boundary: first candidate to investigate; not a renderer replacement decision.

### 8.2 Remotion — alternative, not a parallel adoption

Reference: https://www.remotion.dev/

Potential use:
- React-based programmatic video templates, animation and data-driven compositions.

Validation:
- Confirm current license and eligibility for the intended commercial use.
- Assess whether React adds a concrete capability that the existing stack and HyperFrames cannot provide.
- Compare developer/runtime complexity and render performance.

Decision boundary: evaluate only if a specific requirement justifies React. Avoid maintaining both HyperFrames and Remotion without a demonstrated benefit.

### 8.3 Venice AI — multimodal provider candidate

Reference: https://venice.ai/

Potential use:
- Explore image, video, text or audio generation through available models and API capabilities.

Validation:
- Verify official API documentation and which modalities/models are currently exposed.
- Confirm pricing, rate limits, account requirements, commercial rights, privacy and data-retention terms.
- Benchmark fixed prompts and assets against existing providers.
- Keep each modality behind a provider adapter; do not couple Biblr's domain logic to a vendor SDK.

Decision boundary: research API and costs first; no production dependency or paid calls authorized by this entry.

### 8.4 PhAI-M1 — isolated video-generation experiment

Reference: https://phai.phanthy.com/console

Potential use:
- Test reference-image, character/object and background conditioning for selected documentary shots.

Validation:
- Verify official documentation, API availability, access requirements and current limits.
- Confirm export quality, resolution, duration, audio behavior, reference consistency, rights and commercial-use terms.
- Use a small fixed set of non-sensitive, owner-approved test assets.
- Compare output against the approved storyboard and existing production approach.

Decision boundary: experimental candidate only; a web console is not evidence of a stable integration API.

### 8.5 Voicebox — local voice workflow candidate

Reference: https://voicebox.sh/

Potential use:
- Compare local or self-hosted TTS/voice workflows, multiple engines and voice project management.
- Evaluate whether it can provide a reliable alternative or complement to the current narration provider.

Validation:
- Verify current engine list, language/locale support (especially Brazilian Portuguese), license, model provenance and commercial rights.
- Test pronunciation, prosody, consistency, long-form narration, latency and audio quality against the current approved voice.
- Measure GPU VRAM, system RAM and CPU requirements on the actual target machine.
- Require explicit voice-owner consent for cloning or imitation; do not clone third-party voices without authorization.

Decision boundary: compare before any migration; preserve the currently selected voice/provider unless the owner approves a change.

## 9. Evaluation order and shared acceptance gates

Recommended order:
1. HyperFrames: isolated rendering proof of concept.
2. PhAI-M1: isolated visual test with a few representative scenes.
3. Venice AI: API, pricing, rights and provider-adapter research.
4. Voicebox: voice quality and hardware benchmark.
5. Remotion: only if HyperFrames fails a demonstrated requirement.

Every candidate must pass:
- Official-source verification with date, version and evidence.
- License, commercial-use, privacy and retention review.
- Reproducible benchmark against a current baseline.
- Quality, consistency, latency, failure-rate and cost-per-approved-asset measurement.
- Provenance, human review and rollback plan.
- Separate implementation PR and explicit owner approval before integration.

No candidate in this section changes the active priority: finish and validate the first complete audiovisual episode through the existing C0–C7 workflow. No installation, account connection, API activation, paid generation or production migration is authorized by this research register.
