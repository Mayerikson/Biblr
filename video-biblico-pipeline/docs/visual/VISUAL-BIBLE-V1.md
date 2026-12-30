# Visual Bible v1 — DSS001

Status: contract and deterministic gate; not yet populated with approved DSS001 scene data.

## Purpose

Keep a versioned visual identity and scene-level continuity record for one episode. The contract is descriptive and auditable; it does not generate, alter, or approve images.

## Contrac

- `schema_version`: `biblr.visual_bible.v1`.
- `episode_id` and explicit `version`.
- Episode-wide visual identity: medium, palette, lighting, texture, aspect ratio and style reference.
- Per-scene narrative function, visual category, shot and movement.
- Continuity entities separated into characters, locations and artifacts.
- References carry source, role, provenance and license status.
- Per-scene checks: `visual_identity`, `scene_composition`, `continuity`, `historical_accuracy`, `rights`.

## Provenance

- `OBSERVED`: requires a verifiable `evidence_ref`.
- `INFERRED`: requires an explicit `inference_basis`; never present as a historical record.
- `APPROVED`: requires a named `reviewer` and `approval_ref`.
- Reference license status `PENDING` yields WARN; `RESTRICTED` yields FAIL.

## Quality Gate

- `PASS`: all required checks explicitly PASS and no restricted/pending reference.
- `WARN`: at least one warning or pending reference.
- `FAIL`: failed check, restricted reference, or scene present in the Bible but absent from the storyboard.
- `NOT_ASSESSED`: missing required checks or missing storyboard scene coverage.

The report is structural and provenance-aware. PASS does not establish historical truth, rights ownership, or publication approval. No score can compensate for a failed gate.

## CLI

```cmd
python scripts\\vbp.py visual-bible check --input workspace\\episodios\\DSS001\\biblia-visual.json --storyboard workspace\\episodios\\DSS001\\storyboard.json --output workspace\\episodios\\DSS001\\relatorio-biblia-visual.json
```

The input and storyboard paths above are an example of the intended workspace layout, not a claim that these files already exist. The command never overwrites inputs. Existing reports require explicit `--overwrite`.

## DSS001 rollou

1. Inspect the real storyboard and scene assets.
2. Populate the visual identity and scene entries from existing approved materials.
3. Mark uncertain attributes INFERRED, never OBSERVED or APPROVED.
4. Attach exact reference IDs and rights evidence.
5. Run the gate and resolve FAIL/NOT_ASSESSED items.
6. Do not regenerate/correct media automatically; keep human review and the existing approval workflow.


## Camera movement compatibility

The storyboard director's `SHOT_MOTION` table defines a default movement per shot. It must not be interpreted as the complete set of legal shot/movement combinations. The renderer contract is explicit and includes `pan_left` and `static` in addition to zoom, `pan_right`, tilt and dutch movements. Unsupported movements fail closed rather than silently falling back to a different camera effect.

DSS001's 27-scene storyboard is a regression fixture for this contract. Its actual use of `pan_left` and `static` must remain valid. The 19-scene CVI revision is a separate subset with its own review history; it does not replace or approve the full 27-scene editorial storyboard.


## DSS001 populated draf

The first scene-level draft is stored at `docs/episodes/DSS001/visual-bible.v1.json` and covers all 27 scenes in the primary editorial storyboard. It is deliberately labeled `1.0.0-draft.1`.

### Provenance

Every episode-level visual identity attribute (medium, palette, lighting, texture, aspect ratio and style reference) now carries explicit provenance. The current values are `INFERRED`, derived from the existing text prompts only. No value is marked `OBSERVED` or `APPROVED`; no visual master reference was found or approved.

Scene continuity entities are also `INFERRED` and intentionally generic. They do not assert that an unidentified person is a historical individual or that a generic object is the exact archaeological artifact. The 1QIsaᵃ scroll is labeled as an intended subject, not a verified facsimile.

### Reference and rights separation

The storyboard's bibliography links are textual research sources, not visual asset references and not image licenses. Accordingly, the draft's per-scene visual `references` arrays remain empty until actual image assets, source URLs/IDs, usage rights and license evidence are recorded.

### Current Quality Gate interpretation

- `scene_composition = PASS`: only confirms that source storyboard shot and movement metadata exist and are supported by the renderer. It is not a visual QA approval.
- `visual_identity = WARN`: direction of art is inferred from text prompts and has no approved visual master.
- `continuity = NOT_ASSESSED`: there are no verified production images to compare.
- `historical_accuracy = NOT_ASSESSED`: no final image has undergone human historical review.
- `rights = NOT_ASSESSED`: no final visual asset or license record is attached.

Therefore the overall episode status is `NOT_ASSESSED`, publication eligibility is false, and automatic correction is disabled. This is the correct result until real visual evidence is supplied.

### Offline evaluation

From `video-biblico-pipeline`:

```bash
python scripts/evaluate_visual_bible.py
python scripts/evaluate_visual_bible.py --output docs/episodes/DSS001/visual-bible-report.v1.json
```

The evaluator reads only the Visual Bible and the exact editorial storyboard, checks scene coverage and emits a deterministic JSON report. It makes no network calls, generates no media, and does not approve assets.
