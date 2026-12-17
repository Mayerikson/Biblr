# Multimodal Provider Registry — configuration contract

**Status:** P1 implementation contract. Registry metadata only; no provider transport is activated by this file.

## Configuration location

The provider catalog is declared under `[multimodal.providers.<key>]` in `config/pipeline.toml`. The example entry for OpenRouter is deliberately disabled and has no price quote. It is a placeholder until the exact model, current tariff, commercial terms, data handling and benchmark result are verified.

Required fields:
- `model_id`: exact provider model identifier.
- `capabilities`: one or more of `text`, `image_generation`, `image_understanding`, `voice`, `audio`, `video_intelligence`, `video_production`.
- `operations`: operations actually supported by the adapter, such as `complete`, `generate`, `inspect`, `transcribe`, `synthesize`, `analyze`, or `render`.
- `enabled`: must be explicitly true before routing considers the provider.
- `privacy_classes`: data classes accepted by the provider.
- `commercial_use` and a current terms source/verification window when monetized use is required.

A provider may omit `price` while being inventoried. The registry records that price as unknown; the router blocks it for live execution. It must never be represented as zero.

## Price quote

A configured `price` table is a complete operation estimate, not merely a unit tariff. It must contain:
- `estimated_cost`: decimal amount for the planned operation;
- `currency`: ISO 4217 currency code;
- `unit`: estimation unit, e.g. `1k_tokens`, `characters`, `audio_seconds`, `image`, or `video_seconds`;
- `source`: official pricing source or authorized account evidence;
- `verified_at` and `valid_until`: timezone-aware ISO-8601 timestamps.

Missing quote means unknown. Partial quote is invalid. Stale quote is ineligible. A no-charge route requires an explicit zero-cost policy and a current source/validity window.

## Security and boundaries

- Registry entries contain public metadata only. They never receive API keys, tokens, account IDs, or secret values.
- Transport configuration remains separate. Credentials are referenced by environment-variable names only.
- `registry_from_config` does not create clients, call providers, reserve spend, or change pipeline execution.
- A route decision is not a reservation. A successful scoped grant must be reserved through `AuthorizationLedger` before a paid dispatch.
- OpenRouter is the preferred gateway for compatible LLM models; specialist image, voice, audio and video adapters remain independent.
- No ICS code, configuration, voice data, or credentials are part of this catalog.
