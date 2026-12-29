# M4-05 — Cinematic control checkpoint — 2026-12-28

Status: M4-05 OPEN; 5/12 (41.7%) last reported formal progress. Baselines Biblr d716153d1ca39e6b743f52adf3f18035ad2c8dab (#405), AVP 85b7fe19257ffc83252e4541951f2c2c638fa1e0 (#130). R5 technical pass is not editorial or audiovisual acceptance.

## Founder decisions
General development and merge authorization after validation; WIP=1, R$0 incremental, ICS paused, PIA frozen. No routine balance confirmations. Reuse existing components before new development. Minimum artistic benchmark 4/5; preserve existing M4-05 gates. No new project or motor.

## Session evidence (reported, artifacts not independently reverified in this checkpoint)
- LTX-2.5 seed 3.8/5: unnatural hand and jumping seeds. Hybrid variants 3.9: detached compositing/halo. Reject.
- Programmatic rain 3.9: weak visibility or scribble-like particles. LTX rain 4.4: approved individual shot, not whole gate.
- Rain-to-sprout pilot 3.9: missing causal and temporal transition. Reject montage.
- LTX seed-to-crack 3.5: rain good, seed/leaf out of focus, trajectory overshoots crack. Reject.
- HF free GPU used in experiments; actual billing unverified. No new spend authorized.

## Reuse and implementation order
AVP #107/#108/#110/#111 historical references; Biblr #311 merged, technical fixture parity only; character_motion.py, character_rigging.py, storyboard, visual bible, continuity audit and renderer registry. Historical ideas IDEA-0182/0183/0184/0185/0187/0188/0189; recover original materials and verify rights before reuse. First inspect current contracts and existing tests; then integrate object states and trajectories, initial/intermediate/final references, focus/depth and provider capability checks. Validate locally or free CI; generate controlled seed shot; compare programmatic/generative/hybrid under existing protocol. No claim of implemented integration yet. Proposed scoring dimensions are supplementary, not a replacement for approved gates.

## Next gates and product intent
M4-05 acceptance before M4-06 (30s), M4-07 (1min), then gated 5/10/15min. Long-term MVP8 product: provider-independent intelligent audiovisual studio, research to editorial, storyboard, direction, assets, animation, voice, sound, render, QA and authorized publication. Professional long-form 60–90min is a future goal, not a current capability.

## Resume
Read AVP COMECE POR AQUI and active delivery; verify current main SHAs and checks, reconcile checkpoint with existing documents. Implement the smallest tested integration, no additional planning-only PRs unless necessary. This checkpoint does not change governance, scope, gate status or budget.


## 29/12/2026 — implemented offline cinematic preflight

FD-017 / BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0; IN-SCOPE isolated implementation explicitly requested by the Founder after the #406 checkpoint. Baselines Biblr `29df91257b64ca7205aa6d08ef7e61f525e0b92c` (main CI 52438294204 SUCCESS) and AVP `3156d0182128a3d92becc52a95067794c9b05ab1` (main CI 52443035267 SUCCESS). AVP #131 integrated; subsequent AVP delta is capture-only. Canonical AVP still records R5 editorial review as pending; no gate is waived. Founder previously instructed continuation and no routine balance confirmations; exact cumulative Founder hours UNKNOWN, stop at original five hours or 30/12/2026, whichever first; WIP=1, R$0 incremental, no reset or extension.

- Recovered R5 original locally and reran exact-main short-script validator in a blob-verified partial isolated snapshot: unchanged source digest, 76 words (45–94), 32.6s estimated at 140 wpm, zero failed checks, zero exact duplicates, PASS technical. No original content or local paths published. Editorial/human acceptance PENDING; R5 consumed, R1–R4 negative evidence retained. No inference or R6.
- `labs/mvp4/cinematic_control.py` calls the existing two-briefing planner, real storyboard/timeline and existing `validate_trajectory/interpolate_transform`. It checks the referenced prop against declared before/after states, initial/intermediate/final numerical reference frames, screen-space corridor and target, per-frame translation/rotation/scale safeguards, declared focus depth at anchors, and transform continuity between shots in the same fixed coordinate space. Returns reusable keyframes/reference frames and explicitly non-executable status; existing router returns BLOCKED. No legacy/runtime modification or new renderer.
- Positive: seed and gears original synthetic fixtures, 3 shots each, 720 frames each (1,440 planned samples total), 9 anchors each; maximum center displacement per frame 0.891290px (seed), 0px (gears); gear rotation max 0.567214 degrees/frame. No generated images/frames/video; no pixel focus, focal optics, actual physics, hand interaction, compositing, camera-change mapping, voice or P/G/H audiovisual quality tested. One tracked prop per shot, authored illustrative depth/state, fixed-view coordinate system only; numeric bounds are fixture safeguards, not artistic criteria.
- Negative counterexamples: overshoot between valid anchors, abrupt motion, scale jump, missed destination, declared out-of-focus target, missing intermediate anchor, contradictory endpoint state, teleport at cut, state change without object motion, unregistered prop, invalid numbers, and provider injection. No network/render/files/dispatch during the planning call. 14/14 new focused unittest tests and 18/18 existing planner tests PASS. Existing character-motion pytest suite NOT_RUN locally (pytest unavailable; no install); full CI pending. First exact-snapshot R5 check lacked local_tts dependency; recovered exact blob and reran successfully. Self-review, not independent.
- R$0 incremental API/GPU cost for this implementation, no media/render/install/live calls. Historic invoice and economic cost UNKNOWN. Rights restricted to original in-repo fixture declarations; commercial rights not assessed. Existing rain 4.4/5 subshot remains positive, seed/transition/focus trials rejected as above. M4-05 OPEN; 5/12 (41.7%) by formal milestone count; 0/4 full videos accepted. No M4-06, model promotion, auto-merge, new priority, or work on MVP1–3/ICS/PIA.

**Next action:** review exact-head CI and diff of this isolated code PR for Founder merge; before any further real-media trial, reconcile R5 human editorial gate, rights, original deadline/remaining time, and experiment-specific resource/authorization limits. Do not rerun R5, bypass a gate or render on the basis of this checkpoint. Rollback by discarding/reverting this isolated PR.

Portable resumption: enter through AVP COMECE POR AQUI; revalidate current SHAs/CI, FD-017, WIP=1/R$0, original stop rule, this checkpoint and code PR. Preserve all rejection evidence. If CI passes, request only the applicable merge/acceptance decision; no runtime change, generation, GPU, install, spending, publication or promotion authorised by this prompt.
