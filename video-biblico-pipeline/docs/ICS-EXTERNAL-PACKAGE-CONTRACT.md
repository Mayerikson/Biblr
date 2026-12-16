# ICS external approved-content ingestion — integration contract

**Status:** design only; no ingestion implementation in this commit.  
**Canonical contract:** [ICS ↔ Biblr Handoff Contract v1](https://github.com/Mayerikson/intelligence-commerce-studio/blob/feat/ics-biblr-handoff-contract-v1/docs/integrations/ics-biblr/CONTRACT-v1.md).

## Current incompatibility

Biblr `State.add_episode` currently accepts only `id`, `titulo`, `tema`, `referencias` and `personagens`. The default `Pipeline._run_episode` executes `stage_script` and `stage_storyboard` before its native approval gate. Therefore, converting an ICS ContentPackage into a normal episode/pauta would cause Biblr to regenerate the script and break the exact ICS approved-content hash. Do not implement a CSV-only bridge.

## Required additive entrypoint

Implement a separate opt-in external-package import path. It must validate the ICS schema/hash/approval, preserve the exact source package and source hash, map scenes deterministically into Biblr-native `roteiro.json` and `storyboard.json`, and skip only the LLM regeneration stages in this explicit mode. Existing native Biblr episodes and their pipeline behavior must remain unchanged.

The imported package must still pass Biblr's own human approval gate. ICS commercial approval does not approve Biblr's editorial/media content. The native Biblr approval hash must continue to bind its generated internal script and storyboard. Image/TTS/render use existing Biblr stages and gates; publication must be forcibly disabled for imported ICS jobs.

## Scene mapping requirements

- ICS `Scene.order` → stable ordered scene identity.
- ICS `Scene.voice_over` → exact narration text used by TTS and subtitles.
- ICS `Scene.visual_direction` → visual prompt/context, with factual vs illustrative classification kept explicit.
- ICS `Scene.on_screen_text` → overlay/subtitle context; do not silently append marketing claims.
- ICS `Scene.evidence_ids` → provenance map retained in the episode manifest.
- ICS package `script`, caption, CTA and affiliate disclosure must be preserved byte-for-byte in the external source record. The final video cannot omit disclosure or CTA without an explicit review failure.

## Invariants

- No LLM rewrite or silent fallback.
- Validate idempotency key and request payload hash before creating workspace files.
- Conflicting replay returns conflict; same request returns existing job.
- No secrets or external provider credentials in the request.
- No publication, external account mutation, paid provider activation or paid hosting.
- Keep the existing Biblr native approval and technical renderer/audio integrity checks.
- Keep ICS and Biblr data stores separate.

## Not yet implemented

The schema, serializer, Biblr import function, deterministic native-schema mapper, external-mode pipeline branch, result manifest and cross-repository end-to-end tests remain NOT_IMPLEMENTED. This note records the required compatibility boundary; it does not claim the integration exists.


## Day 2 implementation checkpoint — 2026-12-16

The ICS side now has a local request builder in branch `feat/ics-biblr-handoff-contract-v1`. It validates the persisted package hash, commercial approval binding, current product/offer revisions and Product Intelligence shortlist, then emits deterministic JSON with publication hard-coded off. The builder does not call Biblr or create media jobs. Its authored offline tests are NOT_RUN pending CI.

Biblr remains documentation-only at this checkpoint. No external-package importer, native script/storyboard mapper, external-mode pipeline branch or result manifest has been implemented. The existing Biblr pipeline remains unchanged. The next Biblr coding task is to implement an additive importer that maps the ICS scenes into Biblr-native script/storyboard structures and preserves the native approval hash gate; it must not reuse the ordinary `cmd_add`/CSV flow as that path regenerates script content.
