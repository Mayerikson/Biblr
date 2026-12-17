# Visual Bible v1 — DSS001

Status: contract and deterministic gate; not yet populated with approved DSS001 scene data.

## Purpose

Keep a versioned visual identity and scene-level continuity record for one episode. The contract is descriptive and auditable; it does not generate, alter, or approve images.

## Contract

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

## DSS001 rollout

1. Inspect the real storyboard and scene assets.
2. Populate the visual identity and scene entries from existing approved materials.
3. Mark uncertain attributes INFERRED, never OBSERVED or APPROVED.
4. Attach exact reference IDs and rights evidence.
5. Run the gate and resolve FAIL/NOT_ASSESSED items.
6. Do not regenerate/correct media automatically; keep human review and the existing approval workflow.
