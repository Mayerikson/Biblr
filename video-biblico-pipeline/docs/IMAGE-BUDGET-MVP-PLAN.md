# Image Budget & Provider Integration — MVP Plan

**Status:** approved design; implementation not started  
**Date:** 2026-12-09  
**Priority:** production MVP first; image-provider work must not displace the first end-to-end documentary release.

## Decision

Add a provider-independent image generation budget and adapter layer to Biblr. Keep the current image manifest, input hashing, reuse behavior, and archival/versioning semantics. Do not replace the existing asset/manifest mechanism.

The first integration milestone is a safe, testable budget boundary in DRY_RUN. Real provider calls remain disabled until provider access, pricing, and account limits have been verified.

## Provider strategy

Support independent adapters for:

1. **Gemini Image** — eligible only when the configured account/model has available quota and the current pricing/limits are verified.
2. **Pollinations** — eligible only with a valid API credential and verified current pricing/credit policy.
3. **Prodia** — optional adapter; enable only after the account has a usable API token and confirmed credits/pricing. The current newly created account showed USD 0.00 and required an upgrade to create API tokens, so Prodia is not currently an available free provider.

Provider order must be configuration-driven. Do not assume any provider is free, do not assume a free tier is available to every account, and do not create multiple accounts or rotate temporary email identities to evade provider limits.

## Budget model

Introduce an image-specific budget (separate from the existing LLM budget in `vbp/budget.py`) with:

- maximum image generations per episode;
- maximum estimated spend per episode;
- maximum estimated spend per day;
- maximum calls per provider per episode/day;
- configurable safety reserve / spendable fraction;
- maximum concurrent requests (initially 1);
- retry policy (initially 0 automatic retries for generation requests);
- DRY_RUN as the default; live generation requires explicit opt-in.

Initial conservative defaults for the first controlled test:

| Setting | Initial default |
|---|---:|
| Spendable fraction of a *known, provider-reported* quota | 70% |
| Protected reserve | 30% |
| Maximum generated images per episode | 15 |
| Concurrent image requests | 1 |
| Automatic generation retries | 0 |
| Live generation | disabled |

Important: if a provider does not expose a reliable quota/balance endpoint, Biblr must not pretend it knows the remaining free balance. In that case, enforce explicit operator-configured USD caps and per-provider call caps. The 70/30 split applies only to a verified reported quota; it is not a guarantee of free credits.

## Reservation and accounting rules

1. Calculate the full set of images required after manifest/cache inspection.
2. Reuse a valid existing image when its input key matches; reused assets consume no new generation reservation.
3. Estimate costs using provider/model-specific pricing metadata with a timestamp/source. If price is unknown or stale, block live generation.
4. Reserve the full planned episode budget before the first provider call. Do not partially generate an episode and then discover the budget is exhausted.
5. Persist reservations and actual outcomes so a process restart cannot reset daily limits.
6. Reconcile estimated and actual cost when the provider returns usage data. If actual usage is unavailable, retain a conservative estimate and mark it as unconfirmed.
7. When a limit is reached, stop image generation with a clear BLOCKED diagnostic. Do not silently switch to a paid provider.
8. Fallback is allowed only when the next provider is explicitly enabled, its credentials are present, its price is verified, and its independent budget has room.
9. Provider errors, rate limits, insufficient credits, and timeouts must not trigger unbounded retries.
10. Never log API keys, authorization headers, or secret response fields.

## Architecture

- `vbp/image_budget.py`: reservation, caps, daily accounting, and budget report.
- `vbp/image_providers/base.py`: provider contract (capabilities, estimate, generate, usage metadata).
- `vbp/image_providers/gemini.py`, `pollinations.py`, `prodia.py`: isolated adapters; add only after their current APIs are verified.
- `vbp/media.py`: orchestration only; preserve current `Manifest` cache/reuse behavior and scene input hashing.
- Configuration: provider enablement/order, model, per-provider limits, daily/episode caps, and live opt-in. Secrets remain in environment variables or the existing secret configuration mechanism, never in TOML committed to Git.
- Persistence: use the existing SQLite state/workspace conventions for reservations and daily usage; do not rely on in-memory counters alone.

The provider contract must normalize output to a validated image file, record provider/model/request metadata, and return estimated/actual usage without exposing credentials.

## Implementation sequence

### P0 — baseline and contract
- Inspect current image manifest and configuration contracts.
- Add unit tests for reservation, cap boundaries, stale/unknown prices, concurrency, restart persistence, and blocked fallback.
- No network calls.

### P1 — budget manager
- Implement persistent episode/day reservations and reports.
- Add configuration validation and deterministic DRY_RUN planning.
- Verify cache hits are excluded from generation spend.

### P2 — provider adapters
- Implement one adapter at a time, starting with the provider whose account access and pricing are actually verified.
- Add mocked contract tests and opt-in integration smoke tests.
- Keep Prodia disabled until the account has a usable token and confirmed credit terms.

### P3 — pipeline integration
- Connect the image stage to the budget manager and adapters.
- Preserve storyboard, manifest, approval, and asset provenance behavior.
- Ensure budget exhaustion returns BLOCKED and does not affect narration/rendering state incorrectly.

### P4 — production acceptance
- Run the full test suite.
- Run end-to-end DRY_RUN and inspect the generated budget report.
- Perform one explicitly authorized, single-image live smoke test under a very small cap.
- Only then enable a controlled episode batch.

## Acceptance criteria

- Existing tests and manifest reuse behavior remain green.
- A cache hit makes no provider call and consumes no new generation budget.
- Episode/day/provider caps are enforced before network calls.
- Unknown pricing or unavailable account quota blocks live generation.
- A provider failure cannot cause an unapproved paid fallback.
- Restarting the process does not reset daily usage or reservations.
- Credentials never appear in logs, reports, artifacts, or committed files.
- DRY_RUN is the default and live mode requires explicit opt-in.
- Production MVP delivery remains the top-level project priority.

## Out of scope for MVP

- Automatic account creation or temporary-email rotation.
- Evading free-tier limits or provider terms.
- Unbounded provider/model experimentation.
- Local diffusion installation (Ollama, ComfyUI, Forge, or similar).
- Video generation APIs.
