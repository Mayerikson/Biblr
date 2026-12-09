# Biblr — Post-MVP AI & Media Opportunities

**Status:** research register only; not implemented or authorized for the active MVP.  
**Priority boundary:** the first complete audiovisual episode and existing C0–C7 gates remain protected.  
**Related:** [Image Provider Strategy](IMAGE-PROVIDER-STRATEGY.md)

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

The existing [Image Provider Strategy](IMAGE-PROVIDER-STRATEGY.md) is the source of truth for evaluation gates and quota controls.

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
