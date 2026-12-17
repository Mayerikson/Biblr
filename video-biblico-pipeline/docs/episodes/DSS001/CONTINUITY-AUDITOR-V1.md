# DSS001 Continuity Auditor — declaration-level v1

The Continuity Auditor checks recurring entity declarations in the Visual Bible. It groups characters, locations and artifacts by stable `entity_id`, then detects differences in description and provenance fields across scenes.

## Deliberate boundary

This is a metadata audit, not image understanding. It does not compare pixels, faces, clothing, props, lighting, geography or camera continuity. A consistent declaration is not proof of visual consistency.

## Statuses

- `REVIEW_REQUIRED`: at least one recurring entity has conflicting declarations.
- `DECLARATIONS_CONSISTENT`: recurring entities have matching declarations; image-level continuity is still unassessed.
- `NOT_ASSESSED`: no recurring entities were available to compare.

## Provenance

- `OBSERVED` requires `evidence_ref`.
- `INFERRED` requires `inference_basis`.
- `APPROVED` requires both `reviewer` and `approval_ref`.

## Safety

No automatic correction is permitted. No status authorizes production or publication. Image-level review requires actual candidate assets, evidence and a human reviewer.
