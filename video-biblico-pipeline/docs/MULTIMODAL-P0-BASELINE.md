# P0 — Multimodal implementation baseline

- **Date:** 2026-12-17
- **Repository baseline:** `Mayerikson/Biblr`, `main` at `b2ecbb3d98ee6c9e3c24bdf5c8dc5679fc1143c2`.
- **Purpose:** characterize existing components before introducing the shared multimodal policy layer.
- **Scope:** `video-biblico-pipeline` only. ICS was not inspected as an implementation dependency and is not modified.

## 1. Verified existing components

| Area | Existing implementation | Baseline conclusion |
|---|---|---|
| LLM | `vbp/llm.py`: `Provider`, `OpenAICompat`, `Gemini`, `FakeProvider`, `build_providers`, `LLMClient` | OpenAI-compatible transport can target OpenRouter, but no dedicated route registry or scoped spend authorization exists in the client. |
| LLM budget | `vbp/budget.py`: per-run call/token/cost/time limits and pre-call reservation | Budget object is in-memory per execution; it is not a persistent authorization grant ledger. |
| LLM configuration | `config/pipeline.example.toml`: `llm.cadeia` plus provider declarations | Sample chain is local then Gemini; Groq is declared. OpenRouter is not currently the selected sample provider. |
| Images | `vbp/media.py`, `Manifest`, image provider strategy and Cloudflare path | Preserve scene hashes, manifest reuse, Cloudflare opt-in and current provider semantics. |
| Image budget | `docs/IMAGE-BUDGET-MVP-PLAN.md` | Approved design, but the document explicitly says persistent image budget implementation has not started. |
| Voice library | `vbp/voices.py`, `vbp/tts_providers.py`, `config/voices.example.toml`, `docs/VOICE-LAB.md` | Existing Biblr voice library is the canonical catalog; do not create another library. |
| Voice authority | `vbp/voice_authority.py`, capture and Charon decision/ledger commands | Charon has a restricted authority contract, identity/reference hash binding and uncertain-dispatch protections. Preserve these invariants. |
| TTS budget | `vbp/state.py` with TTS planning/ledger methods | Persistent TTS reservation and uncertainty behavior already exist; multimodal work must reuse or interoperate with this ledger rather than duplicate TTS accounting. |
| Audio/video render | `vbp/media.py`, `vbp/renderers/ffmpeg.py`, FFmpeg/ffprobe validation | FFmpeg remains the deterministic assembly and final validation engine. |
| Observability/state | `vbp/obs.py`, `vbp/state.py` | Reuse run IDs, event recording, cache and SQLite conventions where practical. |

## 2. Existing regression suites identified

Relevant existing tests include:

- `tests/test_pipeline.py`
- `tests/test_state_sqlite.py`
- `tests/test_tts_budget.py`
- `tests/test_voice_multiprovider.py`
- `tests/test_voice_pipeline_integration.py`
- `tests/test_voice_consent_rights.py`
- `tests/test_voice_integrity.py`
- `tests/test_governance_voice.py`
- `tests/test_cloudflare_images.py`
- `tests/test_renderers.py`
- `tests/test_render_audio_identity.py`

The project declares Python `>=3.11`, uses pytest, and discovers tests from `video-biblico-pipeline/tests`.

## 3. Gaps confirmed before P1

1. There is no shared multimodal provider registry for seven capability families.
2. There is no provider-neutral request/result/price/authorization contract.
3. The LLM client has an ordered provider chain and a run-scoped `broken` set. Its fallback behavior must be put behind an authorization-aware router before it can be used for paid alternatives.
4. The current LLM `Budget` is run-scoped and estimates cost from configured per-1k-token values; it does not itself persist owner grants or aggregate reservations across restarts.
5. Image generation has a separate approved budget plan, but its persistent reservation layer is not yet implemented.
6. TTS already has provider-specific price units, profile identity and persistent reservation controls; those are specialized contracts and must not be flattened into a generic token-cost assumption.
7. Provider configuration/credentials do not constitute authorization to spend. A current, sourced quote and explicit scoped owner grant are needed before dispatch.
8. Video generation and video understanding are distinct operations. Neither is inferred from FFmpeg rendering or from image-capable LLMs.

## 4. P0/P1 boundary

This delivery adds only provider-neutral contracts, deterministic route planning, and a persistent authorization/reservation ledger with offline tests. It does not call any provider, activate OpenRouter, alter the existing LLM chain, change media/voice/render execution, create credentials, or modify ICS.

Before wiring a live adapter, a later phase must add characterization tests around the exact existing path, integrate a reservation call before dispatch, preserve ambiguous outcomes, and run the existing regression suite.
