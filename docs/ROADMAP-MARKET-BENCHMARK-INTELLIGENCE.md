# Roadmap — Market Benchmark Intelligence

**Status:** Proposed / Post-MVP  
**Priority:** P1 after the first audiovisual MVP is homologated  
**Scope:** Cross-cutting capability; not part of the current MVP critical path.

## Problem

Internal technical benchmarks and editorial listening/viewing are necessary but insufficient to estimate audience preference. A voice, image style, music bed, video model, editor, or render configuration can score well technically while performing poorly with the intended audience. A lesser-known option may also be unusually effective for a specific format or audience.

## Product decision

Build a cross-cutting Market Benchmark Intelligence capability. It complements, but does not replace, human editorial approval. Keep three evidence dimensions independent:

1. **Technical benchmark:** quality, latency, reliability, reproducibility, compatibility, cost, licensing and operational constraints.
2. **Market evidence:** public user reviews, comments, creator reports, community discussions, adoption signals and documented case studies.
3. **Editorial and audience validation:** internal review and, when feasible, controlled audience tests with a defined target audience.

## Scope

Apply the same framework to:
- Voice, narration providers, models and voice profiles.
- Image generation models, styles and asset workflows.
- Video generation models and editing workflows.
- Music, sound effects and audio processing.
- Renderers, codecs, subtitles and accessibility tools.

## Evidence model

For each observation, record:
- Source URL or stable identifier, source type and collection date.
- Product/model/version and task/use-case context.
- Original rating or a short excerpt where legally permitted; otherwise a concise paraphrase.
- Sentiment and topic (naturalness, realism, consistency, ease of use, artifacts, support, price, licensing, etc.).
- Sample size and collection method when available.
- Confidence, recency and known selection/sampling bias.
- Rights, privacy and terms-of-service constraints for collection and reuse.

Likes, star ratings, comments, benchmark scores and popularity are not interchangeable. Preserve attribution and do not present anecdotal comments as representative market research.

## Evaluation and ranking

Show separate scorecards rather than a single opaque winner:
- Technical score.
- Market reception, including evidence volume, recency and confidence.
- Editorial fit.
- Total cost and licensing/commercial-use status.

A composite recommendation is permitted only when user-defined weights and minimum evidence thresholds are explicit. Show uncertainty and allow manual override. Never trigger an automatic purchase, paid API activation, voice selection, licensing decision or publication.

## Research workflow

1. Define the use case and target audience before collecting evidence.
2. Identify comparable candidates and versions.
3. Collect public evidence only from permitted sources and within applicable platform terms.
4. Deduplicate and classify feedback by topic.
5. Separate first-hand user experience from promotional material and affiliate content.
6. Triangulate community signals with reproducible technical tests.
7. Present evidence, limitations, confidence and recommendation to the editor.
8. Record the human decision and outcome for future comparisons.

## Governance and constraints

- The MVP remains focused on completing and homologating the first real documentary and its Shorts.
- This capability is post-MVP; no new implementation or external data collection is required to finish the current MVP.
- Incremental budget target remains R$ 0. No paid APIs, subscriptions, scraping services or automated paid calls by default.
- Prefer public, permitted, attributable sources and manual/low-cost research initially.
- Respect privacy, copyright, platform terms and rate limits. Do not collect private, restricted or personal data.
- Market evidence cannot prove licensing rights, technical quality or audience preference for the Biblr channel.
- Use controlled audience tests only when a suitable audience and consent process exist.

## Acceptance criteria

- A comparable candidate matrix exists for at least one category.
- Technical, market and editorial evidence remain independently inspectable.
- Each market signal is attributable, dated and accompanied by confidence/limitations.
- The method documents sample size, recency, selection bias and missing evidence.
- Recommendations are reproducible and manually overridable.
- No paid action or external publication occurs without separate approval.

## MVP boundary

Do not implement this capability before the first documentary is rendered, reviewed and the core pipeline is reproducible. During MVP, continue using technical validation, rights checks and human editorial approval. Add market intelligence only when it directly resolves a production decision without delaying the pilot.
