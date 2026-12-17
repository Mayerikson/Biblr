# DSS001 — Production readiness audit

**Episode:** Os Manuscritos do Mar Morto: o que as cavernas revelaram
**Audit basis:** current repository artifacts inspected on 2026-12-17.
**Scope:** documentary package inventory and readiness; no source ingestion or editorial approval is implied.

## 1. Existing assets found

| Artifact | Current repository state | SHA-1 Git blob |
|---|---|---|
| `docs/episodes/DSS001/roteiro.md` | Existing Portuguese script with hook, six sections, conclusion, YouTube description and editorial references. | `6850cc7e7c1a42f7529b429eff34d3e8819c90d7` |
| `docs/episodes/DSS001/roteiro.json` | Structured script with six sections and section-level references. | `e261f46fc5cbce6204015498b9bfae8bbe1d05c0` |
| `docs/episodes/DSS001/storyboard.json` | 27 numbered scenes with narration, visual category, description, image prompt and references. | `4994a45dcf0e9c01d4bddccdfea3f294e2923397` |

These are existing draft artifacts, not newly created by this audit. The audit does not overwrite them.

## 2. Measured script and storyboard baseline

- Spoken narration (hook + six section texts + conclusion): **1,024 words**.
- At 130 words/minute: approximately **7.9 minutes**.
- At 140 words/minute: approximately **7.3 minutes**.
- Existing storyboard: **27 scenes**, IDs 1–27.
- All 27 scenes have a non-empty visual description, image prompt and at least one source reference.
- Scene narration maps to the script text after whitespace normalization.
- Distinct URLs cited across the script, structured script and storyboard: **18**.
- URLs represented in the current seven-source manifest: **2 exact URL matches**. The other sixteen are supplementary URLs, object pages, alternate institutional paths or secondary references and need individual decisions before the final evidence review.

The runtime calculation is an estimate. Final duration must be measured from the approved Charon audio, including pauses, scene transitions and any title/closing cards.

## 3. Runtime gap and recommended editorial work

The current 1,024-word narration does not meet the 10–12 minute target at a measured documentary pace.

Planning range:
- 10 minutes at 130 wpm: approximately 1,300 spoken words.
- 11 minutes at 130 wpm: approximately 1,430 spoken words.
- 12 minutes at 130 wpm: approximately 1,560 spoken words.

Recommended target: **1,350–1,450 spoken words**, subject to the actual Charon sample and the approved edit. This implies adding approximately 326–426 words, not padding.

Potential substantive expansions, only after source/evidence review:
1. Discovery chronology: distinguish the first seven scrolls from later cave exploration and subsequent fragment reconstruction.
2. Manuscript counting: explain the different units (scrolls, manuscripts, fragments, compositions) and avoid false precision.
3. Qumran: present competing archaeological interpretations and clearly distinguish hypothesis from evidence.
4. Textual transmission: explain the Great Isaiah Scroll as a manuscript witness, with specific examples supported by specialist scholarship.
5. Publication history: show how fragment identification, editorial access and publication unfolded over decades.

Do not add all five sections automatically. Select only additions supported by reviewed evidence and useful to the narrative.

## 4. Source-reference reconciliation

The script/storyboard cite 12 distinct URLs, while the current curated manifest has seven entries. Exact URL matching currently identifies only two shared URLs. The following cited resources need an explicit decision: add as a curated source, map to an already captured canonical record with a documented alias, or remove from the final script if they are not used.

- Library of Congress: `comm.html`
- Library of Congress: `libr.html`
- Library of Congress: `scr1.html`
- Library of Congress: `today.html`
- Israel Antiquities Authority: discovery/publication URL on `deadseascrolls.org.il`
- Israel Antiquities Authority: conservation URL on `iaa-dss.appspot.com`
- Israel Antiquities Authority: digital library URL on `deadseascrolls.org.il`
- Israel Museum: Great Isaiah Scroll object page
- Israel Museum: Great Isaiah Scroll exhibition PDF
- Metropolitan Museum of Art: Dead Sea Scroll jar and lid object page

This list is a reconciliation queue, not a declaration that the sources are invalid. Different institutional pages may support different claims or objects. Confirm exact page identity, metadata and asset rights before using them.

## 5. Quality and approval gates

| Gate | Current state | Required evidence to close |
|---|---|---|
| Script exists | PASS | Existing Markdown and JSON located. |
| Storyboard exists | PASS | 27 scenes located. |
| Script/storyboard alignment | PASS preliminarily | Re-run repository validator on the exact candidate SHA. |
| Runtime target | FAIL / short | Revised, evidence-supported narration and measured audio duration. |
| Source coverage | BLOCKED | Resolve 16 supplementary/alternate URL references and ingest selected sources; see `research/SOURCE-RECONCILIATION-2026-12-17.md`. |
| Claim traceability | BLOCKED | Map each factual passage to real Research Store evidence and reviewed claim IDs. |
| Human editorial approval | PENDING | Owner/editor decision on exact script and storyboard hashes. |
| Charon rights and provider authorization | BLOCKED pending existing voice compliance checks | Pass the existing rights, provenance and provider authorization controls. |
| Visual asset rights | PENDING | Asset-level provenance, license/terms and attribution record. |
| Final audiovisual QA | NOT RUN | Rendered file, full playback review, captions and technical report. |

## 6. Next execution order

1. Resolve the GitHub required-check context for the open research PR without weakening branch protection.
2. Integrate the seven-source research package.
3. Execute local Research Store ingestion after a verified backup; preserve the real JSON capture report.
4. Review each source and evidence passage; no bulk approval.
5. Reconcile the ten supplementary/alternate URLs.
6. Revise the existing script in place, maintaining Markdown/JSON consistency and adding only evidence-backed material.
7. Update the existing 27-scene storyboard to match approved narration and record exact hashes.
8. Complete the owner/editor script and storyboard approval.
9. Verify Charon rights and authorization, then create a short controlled sample before full narration.
10. Produce images/audio/edit/render, then conduct full audiovisual QA.

**No TTS, image generation, rendering or publication was performed by this audit.**


## 7. Checkpoint after Charon integration and source audit (2026-12-17)

- PR #125 merged into main: external Charon authority reference backend, fail-closed Python adapter, Worker/SQLite Durable Object tests, Windows-native adapter tests and Wrangler dry-run CI.
- Merge commit: `c45ce9e02d8fa9729bd4b7c92ea3d95a27c781c7`.
- The merge validates code and synthetic/local tests only. Cloudflare deployment, production secrets, Google OAuth, voice rights, billable TTS and real audio remain NOT RUN.
- A new source reconciliation identified 18 distinct URLs in the script/storyboard package, with only two exact URL matches in the seven-source manifest. The detailed triage is in `research/SOURCE-RECONCILIATION-2026-12-17.md`.
- The blog and aggregator cited for the Isaiah 53:11 textual variant are not accepted as primary evidence; replace them with an academic edition/publication or a traceable manuscript witness before factual approval.
- This audit remains a readiness inventory, not a claim review, source capture report or production approval.
