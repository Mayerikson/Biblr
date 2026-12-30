# Localization Intelligence V1 — contracts and release gates

## Scope

The first localization increment establishes a deterministic locale catalog, per-episode localization planning and a versioned translation-package validator. It does not yet execute translations or generate localized media.

## Locale policy

| Code | Language | Role | State |
|---|---|---|---|
| `pt-BR` | Portuguese (Brazil) | Source | Current active source |
| `en` | English | Target | Planned |
| `es` | Spanish | Target | Planned |
| `zh-CN` | Simplified Chinese | Target | Planned |
| `ru` | Russian | Target | Planned |

The locale code is explicit so later market-specific variants can be added without changing existing IDs.

## Workflow boundary

1. Freeze and hash the approved Portuguese source segments.
2. Create one independent translation package per target locale.
3. Preserve segment IDs, claim IDs, citation IDs, attribution and uncertainty.
4. Validate the source hash and package contract.
5. Run native-language review and domain-specific editorial review.
6. Only a separately authorized release workflow may create media or distribution packages.

## Package invariants

- A localized package references exactly one active editorial profile and one source language.
- The source language must match the profile's language.
- Target locales must be supported and cannot equal the source locale.
- Segment IDs are unique; source and translated text are both retained.
- Claim and citation references remain attached to their original segments.
- The source-content SHA-256 is recomputed from ordered segment IDs and source text.
- Translation provider/model provenance is required.
- Package status cannot self-assert approval or publication.
- Validation returns `VALID_PENDING_HUMAN_REVIEW`; it never authorizes release.

## CLI

List the catalog:

```bat
python scripts/vbp.py localization languages
```

Create a planning-only matrix:

```bat
python scripts/vbp.py localization plan --profile biblr-biblical --episode DSS001
```

The plan performs no network access, LLM calls, translation, media generation, or publication.

## Explicitly not implemented yet

- Translation provider adapters and cost controls.
- Translation memory and approved terminology/glossary.
- Subtitle, narration and on-screen-text synchronization per locale.
- Locale-specific voice selection and pronunciation QA.
- Native-speaker review workflow and audit ledger.
- Per-market rights, legal, cultural and platform metadata.
- Localized rendering and distribution package generation.

These are separate increments and remain blocked until their contracts and tests are implemented.
