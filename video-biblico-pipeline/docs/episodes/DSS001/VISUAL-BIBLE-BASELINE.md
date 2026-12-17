# DSS001 — visual baseline and continuity inventory

**Purpose:** inventory the existing editorial storyboard before populating the versioned Visual Bible.  
**Status:** technical inventory only; not a human visual approval, asset license, image-generation authorization or publication gate.

## Source of truth and distinct artifacts

- Main editorial storyboard: `docs/episodes/DSS001/storyboard.json`, 27 scenes, Git blob `4994a45dcf0e9c01d4bddccdfea3f294e2923397`.
- Script: `docs/episodes/DSS001/roteiro.json`.
- CVI revision: `docs/episodes/DSS001/cvi-19/storyboard-revisado.json`, 19 scenes, Git blob `c83f62c2f0a1376bd64c4a90ab289c38118f0ef9`.
- Human review: `docs/episodes/DSS001/cvi-19/REVISAO-HUMANA.md`.
- CVI technical report: `docs/episodes/DSS001/cvi-19/RELATORIO-CENAS.md`.

The 19-scene CVI artifact is a distinct subset and must not be substituted for the 27-scene editorial storyboard. The human decision record applies to the five reviewed compositions in that subset only:
- Scenes 1, 10, 11 and 19: composition/prompt approved editorially; image generation was not authorized.
- Scene 8: maintain generic representation; do not depict an identifiable facsimile of 1QIsaᵃ without an authorized visual reference and a new human review.
- The other 14 scenes were outside that specific decision.
- No approval in this record authorizes image generation, TTS, rendering, paid calls or publication.

## Main storyboard inventory — 27 scenes

### Narrative blocks

| Block | Scenes |
|---|---:|
| gancho | 1 |
| secao_1 | 4 |
| secao_2 | 4 |
| secao_3 | 4 |
| secao_4 | 4 |
| secao_5 | 4 |
| secao_6 | 4 |
| conclusao | 2 |
| **Total** | **27** |

### Visual classification

| Category | Scenes |
|---|---:|
| paisagem_historica | 6 |
| visualizacao_geografica | 1 |
| ilustracao_narrativa | 9 |
| representacao_de_artefato | 11 |
| **Total** | **27** |

### Shot scale and camera motion

| Shot | Scenes |
|---|---:|
| wide | 11 |
| medium | 8 |
| close_up | 8 |
| **Total** | **27** |

| Camera movement | Scenes |
|---|---:|
| pan_right | 7 |
| pan_left | 7 |
| zoom_in_slow | 7 |
| static | 6 |
| **Total** | **27** |

The source uses these combinations:
- `wide / pan_right`: 6
- `wide / pan_left`: 5
- `medium / zoom_in_slow`: 5
- `medium / pan_right`: 1
- `medium / pan_left`: 2
- `close_up / static`: 6
- `close_up / zoom_in_slow`: 2

No named character profiles are assigned in the 27-scene storyboard. It contains 12 distinct textual source references across scenes. Those are research references, not automatically licensed visual assets.

## Production implications

1. Preserve the 27-scene editorial storyboard as the primary scene sequence until a new, explicit editorial decision supersedes it.
2. Treat the CVI 19-scene file as a separate revision lineage with its own scoped approvals.
3. Keep the storyboard's visual categories as declared metadata; do not upgrade them to OBSERVED or APPROVED facts.
4. The prompts describe intended generated illustrations/reconstructions. They are not proof that an image exists, is accurate, or is licensed.
5. Populate the Visual Bible's scene-level references only with actual visual references and asset rights evidence. Do not copy textual research citations into the visual-reference register as if they were image licenses.
6. The current inventory does not establish that 27 production images exist or have passed visual QA.
7. The production runbook still blocks live narration on Charon rights/authority, owner-local assets, source/claim verification, exact script/storyboard approval, provider budget preflight, real visual assets and full render QA.

## Next acceptance sequence

- [ ] Owner/editor confirms which storyboard lineage is the active production candidate.
- [ ] Record exact script and storyboard SHA-256 values from the production workspace and bind the approval seal.
- [ ] Populate visual identity attributes with explicit OBSERVED / INFERRED / APPROVED provenance.
- [ ] For each of the 27 scenes, identify actual visual continuity entities and actual reference assets, or leave them NOT_ASSESSED.
- [ ] Attach rights evidence for every external visual asset.
- [ ] Run the Visual Bible Quality Gate against the exact selected storyboard.
- [ ] Review all WARN/FAIL/NOT_ASSESSED findings; no automatic correction or regeneration.
- [ ] Proceed only through the separate operational gates in `FIRST-DOCUMENTARY-PRODUCTION-RUNBOOK.md`.

## Regression and renderer finding

The 27-scene storyboard legitimately uses `pan_left` and `static`. Previously the renderer did not implement either effect and silently used its default slow zoom for unrecognized movements. The Visual Bible validator and art-review heuristic also incorrectly treated the director's default `SHOT_MOTION` mapping as an allowlist. The companion change makes the supported movement set explicit, implements leftward pan and static framing, and rejects unknown values instead of silently substituting another effect.
