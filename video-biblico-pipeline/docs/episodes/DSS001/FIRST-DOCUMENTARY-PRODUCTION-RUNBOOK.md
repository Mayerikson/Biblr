# DSS001 — First documentary production runbook

**Execution decision:** Charon / Gemini TTS; documentary style; Brazilian Portuguese; 16:9; target runtime 8–15 minutes (12-minute default).
**Priority:** finish one real long-form episode before expanding multilingual production or building new channel automation.
**Publication:** private/unlisted review artifact only; no public release is authorized by this runbook.

## 1. What is already in the repository

- The pipeline has a staged workflow: script → storyboard → human approval → images → narration → FFmpeg render → publication gate.
- The Voice Lab includes the selected profile `m-documentario-charon`, provider Gemini, model binding `gemini-3.8-flash-tts`, and the Charon voice.
- The documentary voice profile is rated 4/5 in the prior owner audit.
- The reference master is expected at `workspace/voices/m-documentario-charon/referencia.wav`; its registered SHA-256 is `b7771ef820fade744e74238a0281b24cc4c5ddbc39919569750821abfd109c3d`.
- The target master specification is WAV, mono, 48 kHz, PCM 24-bit. A separate documentary mastering stage targets -16 LUFS integrated and -1.5 dBTP true peak.
- The render stage validates per-scene audio against its manifest, then produces MP4, SRT and thumbnail.
- The source-ingestion runbook and curated source manifest are already in `docs/episodes/DSS001/research/`.

These are repository contracts and recorded metadata. They do not prove that the owner's current local workspace contains the required files or that the episode is ready for live production.

## 2. Current hard blockers — do not bypass

1. **Voice rights:** `docs/VOICE-PROFILE-CHARON.md` records `rights.confirmed = false` and `rights.status = pending_verification`. The prior acceptance of Gemini Free Tier data-processing terms is not a voice license.
2. **Charon authorization:** the production adapter requires a valid owner-pinned authorization record, matching the provider, voice, model, reference hash, reviewer, episode-narration purpose and exact approved text hashes. It also requires an active decision in the external Voice Authority. Do not create placeholder approvals or infer consent.
3. **Owner-local assets:** the original profile cards, reference WAV and transcript must be present and match the registered digest. The repository intentionally does not contain these private assets.
4. **Research gate:** capture does not equal verification. Every source and claim used in the final script must be inspected and reviewed; the runbook must not mark anything verified without an actual human check.
5. **Human editorial approval:** the script/storyboard pair must be reviewed and sealed before media generation.
6. **Provider and budget preflight:** verify the effective Gemini model, Charon voice, pricing estimate, quotas, API key and data-processing settings. A zero-cost assumption is not valid for a remote Gemini call.
7. **Real visual assets:** placeholders are not acceptable in the final documentary. Each image needs provenance/rights metadata and visual QA.
8. **Render QA:** FFprobe validity is necessary but not sufficient. The complete film must be watched/listened to and checked for sync, black frames, subtitle timing, pronunciation and factual accuracy.

If any gate is blocked, stop at that gate. Do not substitute silence, placeholders, another voice or a different provider without recording a new decision.

## 3. Phase A — owner machine preflight (no paid calls)

Run in Windows CMD from `video-biblico-pipeline`:

```bat
python scripts\vbp.py doctor
python scripts\vbp.py voice list
python scripts\vbp.py voice inspect-charon --library workspace\voices
python scripts\vbp.py research profiles
python scripts\vbp.py research status
python scripts\vbp.py backup create
python scripts\vbp.py backup list
```

Record the actual output. Verify the backup with its returned ID:

```bat
python scripts\vbp.py backup verify ID_DO_BACKUP
```

Inspect the local configuration without sharing secrets:

- `config/pipeline.toml`: `[geral]`, `[video]`, `[research]`, `[narracao]`, `[orcamento]`.
- `config/voices.toml`: Gemini enabled state, exact model/voice binding, current pricing basis and estimate.
- `.env`: presence of `GEMINI_API_KEY` only; never copy or send its value.
- `config/charon-authorizations/`: owner-pinned approval material must exist and validate; do not create or alter it automatically.

The Charon example config is `config/pipeline.charon.example.toml`. Merge only its documented `[narracao]` fields into the owner's local config after reviewing the existing file. Do not overwrite the local config wholesale.

## 4. Phase B — research and editorial lock

1. Make a consistent backup before research writes.
2. Execute the curated capture runbook in `docs/episodes/DSS001/research/INGESTION-RUNBOOK.md`.
3. Persist the capture report and map every manifest key to real source/evidence IDs.
4. Inspect the original sources and captured passages; record source decisions individually.
5. Build claims only from selected evidence, under the approved profile and an explicitly bounded LLM budget. If the local LLM is unavailable and the incremental budget remains zero, stop; do not fall back to a remote provider.
6. Review every claim used by the script, its source locator, wording, uncertainty and attribution.
7. Generate or resume the DSS001 script and storyboard from the reviewed evidence.
8. Complete the factual, historical and theological review. The owner/editor must approve the exact script/storyboard hashes.

Do not start live TTS or paid image generation before the approval seal is current.

## 5. Phase C — Charon narration gate

Before any live synthesis, verify all of the following:

- `voice inspect-charon` returns PASS and the reference SHA-256 matches this runbook.
- The local Charon profile cards agree, the transcript is present, and the 48 kHz mono PCM24 reference is intact.
- The profile's selected provider is Gemini and the voice/model binding matches the approved Charon identity.
- Rights evidence has been reviewed and `rights.confirmed` is true through the documented owner process. Do not infer this from the 4/5 voice score or data-processing acknowledgment.
- A valid owner-pinned Charon authorization exists for the exact episode-narration purpose and exact text hashes.
- The external Voice Authority confirms the matching approval decision and has not revoked it.
- The current provider price, account quota, cost ceiling and call ceiling are verified. Record estimated and actual usage separately.
- A short, bounded test segment is authorized and its audio is checked before the full batch.

The pipeline's Charon transport is protected by an external authority. If that service is unavailable, ambiguous or revoked, narration must remain BLOCKED. Never retry an uncertain dispatch automatically.

Only after all gates pass may the owner explicitly authorize the TTS execution using the existing CLI's documented live flag. TTS authorization is separate from image-generation authorization and publication authorization.

## 6. Phase D — images and final render

- Generate or import only the storyboard-approved visual assets.
- Keep an asset manifest with source/provider, prompt or source URL, license/rights evidence, SHA-256, scene ID and reviewer.
- Reject placeholders and unlicensed imagery in the release candidate.
- Generate scene narration and confirm each audio manifest entry/hash.
- Render the 1920×1080, 25 fps MP4 with the configured documentary preset.
- Generate subtitles and thumbnail from the final approved scene order.
- Run FFprobe and audio loudness/peak checks; inspect every scene and the complete runtime.
- Watch the entire film once at normal speed. Listen to the entire narration; verify names, dates, pauses, transitions and subtitle alignment.
- Preserve source audio and all intermediate artifacts. Mastering must create derivatives, not overwrite originals.

## 7. Phase E — release candidate and Shorts

The first milestone is a complete long-form DSS001 release candidate, not public publication.

Acceptance checklist:

- [ ] 8–15 minutes, with actual duration measured.
- [ ] Portuguese-Brazilian documentary narration using Charon.
- [ ] Every scene has a real, reviewed visual asset.
- [ ] Every scene has validated narration audio and a matching manifest hash.
- [ ] Script claims trace to reviewed evidence.
- [ ] Human approval is bound to the final script/storyboard hashes.
- [ ] 1920×1080 MP4 contains valid video and audio streams.
- [ ] SRT subtitles match the spoken narration and scene timing.
- [ ] Thumbnail is legible and factually appropriate.
- [ ] Full audiovisual review completed and findings resolved.
- [ ] Cost, provider usage, render duration and artifact hashes recorded.
- [ ] No public upload or release without a separate explicit publication decision.

Only after the long-form release candidate passes review should the team derive 3–5 Shorts from approved passages. Shorts are a follow-on task; they must not delay the long-form episode.

## 8. Scope freeze during DSS001

Until the long-form release candidate is accepted:

- No new language production, translation engine expansion or multilingual rendering.
- No new editorial profiles or unrelated agent/dashboard work.
- Keep the existing Localization Core and Translation Memory code intact; do not expand it on the DSS001 critical path.
- No parallel documentary pilot.
- Fix only defects that block research, voice, imagery, rendering, QA or delivery of DSS001.

## 9. Status reporting contract

Every update must distinguish:

- `PASS`: executed and evidenced in the actual environment.
- `FAIL`: executed and failed, with a reproducible diagnostic.
- `BLOCKED`: a required authorization, asset, service or human decision is absent.
- `NOT_RUN`: not executed.

Never report a GitHub CI pass as proof that the owner-local workspace has Charon assets, rights authorization, API access, research approvals, real images or a completed documentary.

**Current repository-recorded status:** Charon rights pending verification; DSS001 TTS previously recorded as NOT_RUN; no current local workspace inspection has been performed by this runbook. The next action is Phase A on the owner's machine, not a speculative live API call.


## 10. Four-scene acceptance run — 2026-12-18

The existing sample integration on this branch selects scenes 1–4 for images, narration and an isolated render. The editorial references corrected in PR #157 are included here without changing narration or visual direction (27 scene IDs maintained; references only in scenes 11–12). The scene 1 and 6 narration already qualifies the traditional discovery account; do not regenerate either.

First reconcile the actual Windows workspace, not an empty test database. From the current checkout, use the read-only status commands below (no inference):

```bat
git status -sb
python scripts\vbp.py status
python scripts\vbp.py research status
python scripts\vbp.py research claim-status --claim-id claim-504cd718406b17ce5531c61892ce83ad
python scripts\vbp.py voice inspect-charon --library workspace\voices
```

Compare the canonical repository script/storyboard with the owner-local files and preserve the latter before any intentional replacement; the updated reference hashes require a new editorial seal. Do not overwrite or reinitialize the production workspace. The reviewed claim and source captures must be reconciled using their actual hashes; no automatic approval. A previously reported REVISION_REQUIRED decision is not replaced by the revised text alone.

Public provider documentation checked on 2026-12-18:
- Google lists Charon as a prebuilt informative voice: https://ai.google.dev/gemini-api/docs/speech-generation .
- The exact `gemini-3.8-flash-tts` pricing table lists standard free-tier text input and audio output, subject to actual account eligibility/quota; free-tier content may be used for product improvement. Paid audio pricing changes on 2027-01-01. https://ai.google.dev/gemini-api/docs/pricing#gemini-3.8-flash-tts .
- Gemini additional terms state Google does not claim ownership of generated original content; this does not establish rights over the local reference, third-party content, or account-specific terms. https://ai.google.dev/gemini-api/terms .
- Cloudflare Workers AI publishes a shared 10,000-neuron daily free allocation, with excess on Workers Paid billed; FLUX.2 Klein 4B output is listed at 26.05 neurons / 512x512 tile. https://developers.cloudflare.com/workers-ai/platform/pricing/ . Actual account plan, remaining quota, tile rounding, exact BFL endpoint terms and usage receipt are unresolved (#160).
- This execution environment has no configured voice-authority URL/token, Cloudflare account/token or OpenRouter key. No external production calls or actual audio/video were made. #104 and #160 remain OPEN.

After all editorial, rights, authorization and zero-cost account gates pass, the existing CLI invocation is:
```bat
python scripts\vbp.py run -e DSS001 --image-scenes 1,2,3,4 --until RENDER --tts-live --images-live --image-grant-id SIGNED_GRANT_ID
```
**Do not run this command now:** live flags authorize provider calls that can be billable, and the account/gates are not established. Replace SIGNED_GRANT_ID only with an actual valid scoped signed grant. The workspace episode must already contain the approved script/storyboard; do not use a fake LLM, external/manual images, alternate voice, or publication flag. Inspect the run summary for BLOCKED rather than relying on the CLI exit code alone.

Expected artifact: `workspace/episodios/DSS001/samples/sample-*/video.mp4` (under the configured workspace), with selected scene media and subtitles. Acceptance: actual Charon audio, FLUX provider provenance, four scenes only, target 83–89 s (measure actual duration), no placeholders, manual listening/playback and subtitle timing review. Record output path, hashes, provider usage and any defects. Do not run the full 27 scenes until that real sample passes. Reuse validated scene assets; no public upload.
