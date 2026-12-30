# OpenRouter LLM adapter — activation contract

**Status:** adapter-ready configuration only. The provider remains disabled and is not in the default fallback chain.

## Existing transport

OpenRouter exposes an OpenAI-compatible chat-completions interface, so Biblr reuses the existing `OpenAICompat` transport. No second HTTP client or routing service is required.

The example configuration declares:
- base URL `https://openrouter.ai/api/v1`;
- environment variable name `OPENROUTER_API_KEY`;
- an explicit `enabled = false`;
- a model placeholder that must be replaced only after benchmark selection;
- no price field, intentionally.

The key value must exist only in the process environment or local `.env`; it must never be committed.

## Activation gates

Before enabling the provider:
1. Select the exact OpenRouter model ID using the Biblr model benchmark.
2. Verify current input/output pricing, model capabilities, privacy/data handling and commercial terms from official sources.
3. Record a current operation-level quote in `[multimodal.providers.openrouter.price]`.
4. Configure the legacy LLM estimate `custo_por_1k_tokens_brl` only after a documented conversion/estimation method is agreed. Missing cost blocks provider construction; it is not interpreted as free. A zero estimate also requires explicit `allow_zero_cost = true`; the example grants this only to local inference.
5. Set `enabled = true`, configure `OPENROUTER_API_KEY`, and explicitly include `openrouter` in `llm.cadeia` only if using the legacy chain. The governed route can build it directly with `build_provider(cfg, "openrouter")`.
6. Use `LLMClient(..., allow_fallback=False)` for a manually or automatically selected governed route. A failed provider must not fall through to another provider without a new route decision and authorization.

## Safety boundary

- The adapter does not make any call until invoked by the existing pipeline.
- Disabled providers are skipped even if listed in the chain.
- Enabling a provider without a configured, finite non-negative cost estimate raises `LLMError`.
- Providers marked `require_api_key = true` are blocked if the environment variable is absent.
- `build_provider` builds one selected provider without consulting or walking the fallback chain.
- `allow_fallback=False` preserves same-provider JSON repair retries but prevents cross-provider fallback.
- This change does not activate a paid model, authorize spending, or alter ICS.
