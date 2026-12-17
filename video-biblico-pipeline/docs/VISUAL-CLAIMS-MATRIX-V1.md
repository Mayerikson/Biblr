# DSS001 Visual Claims Matrix v1

Status: **draft / unvalidated**. This document defines how the 27-scene storyboard's visual assertions are connected to historical evidence. It does not approve images or authorize production or publication.

## Scope

- One primary visual claim is recorded for each of the 27 scenes, copied from the storyboard's `descricao` field.
- The scene's narrative text is retained as context, not treated as proof.
- Bibliography entries are normalized into a source catalog and linked to the scenes that cite them.
- Every source is initially marked `BIBLIOGRAPHY_CANDIDATE`, not a verified visual reference.
- All claims start as `UNVALIDATED`; all rights start as `NOT_ASSESSED`.

## Evidence rules

1. A source that supports the historical context does not necessarily support every visible detail.
2. Artifact-level fidelity requires a direct catalog, collection, photograph, scan, or authoritative object record for the exact artifact.
3. Geographic claims require a reliable map or archaeological/geographic source; generated map labels must be added in post-production and checked.
4. Reconstructions of people, clothing, buildings, tools, and historical scenes must remain explicitly illustrative where the evidence does not establish exact appearance.
5. Contested interpretations (including the relationship between Qumran and the scrolls, and the identity of a community) must not be visualized as settled fact.
6. No claim can become `APPROVED` without a reviewer, a precise evidence locator, a rationale, and rights assessment for any asset used.

## Status meanings

| Status | Meaning |
|---|---|
| UNVALIDATED | Candidate references exist, but claim-to-evidence support has not been reviewed. |
| EVIDENCE_LINKED | A precise source locator has been attached; human assessment remains pending. |
| HUMAN_REVIEW_REQUIRED | Evidence is assembled but a human decision is outstanding. |
| APPROVED | Explicit human approval with reviewer and evidence locator. |
| REJECTED | Evidence does not support the visual assertion or the assertion must be revised. |

## Files

- Machine-readable matrix: `docs/episodes/DSS001/visual-claims-matrix.v1.json`
- Source storyboard: `docs/episodes/DSS001/storyboard.json`
- Visual Bible: `docs/episodes/DSS001/visual-bible.v1.json`

## Current limitation

This first pass performs traceability and conservative classification only. It does not independently prove historical accuracy, validate every source's claims, verify image licenses, inspect rendered images, or infer a historical appearance. The episode remains blocked for visual approval and publication.
