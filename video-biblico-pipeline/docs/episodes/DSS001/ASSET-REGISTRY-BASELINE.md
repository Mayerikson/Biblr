# DSS001 Asset Registry — baseline v1

**Status:** intake not started; no production assets are registered or approved.

This baseline connects the 27 DSS001 scene slots to the Visual Claims Matrix without inventing assets, licenses, creators, hashes, or approvals.

## Operating rules

- One scene may have multiple assets; one asset may serve multiple scenes only when each scene relationship is explicitly listed.
- Record the exact file path and SHA-256 of the bytes used in production.
- Record source URL, creator/provider, exact license/terms, evidence locator, and rights status.
- For generated media, also record provider, model, generation time, prompt or prompt hash, and job reference.
- A source page or bibliography citation is not a license.
- A generated asset is not automatically cleared: provider terms, commercial rights, model restrictions, and any third-party elements must be assessed.
- Record attribution obligations, permitted modifications, territory, term, and revocation/expiration conditions.
- Do not replace a file under the same identity without preserving the prior hash and version history.
- `NOT_CONFIRMED` always blocks production use.
- Human rights review and historical visual review remain separate gates.
- No placeholders authorize image generation, rendering, publication, or external spend.

## Runtime integration

The existing runtime module `vbp/asset_registry.py` stores episode-local `assets_registry.json` records and computes SHA-256 from files. This baseline is the editorial intake plan; it does not claim that the runtime registry has been populated.

## Current intake

- 27 scene slots created.
- 0 assets registered.
- 0 rights clearances.
- 0 scenes approved for production.

Machine-readable record: `assets-registry-baseline.v1.json`.
