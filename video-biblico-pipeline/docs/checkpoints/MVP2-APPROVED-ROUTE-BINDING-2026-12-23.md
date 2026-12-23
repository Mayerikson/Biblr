# MVP2 - Approved Native Route Binding

Date: 2026-12-23
Base: 7fb1d8e (PR #335)
Roadmap: 09.05
Status: PARTIAL - LOCAL INTEGRATION VERIFIED

## Objective

Bind a reviewed audiovisual route to a verified native
video asset using the existing action authorization core.

## Incremental reuse audit

- PR #326: native video integrity and provenance.
- PR #331: native scene route preparation.
- PR #332: directed scene technique comparison.
- PR #333: episode route planning.
- PR #335: native hybrid pilot integration.
- Existing ActionAuthorizationStore: scoped, expiring,
  revocable, single-use authorization.
- Existing multimodal router and asset registry.

No duplicate router, authorization database, asset registry,
renderer or external provider integration was introduced.

## Implementation

- vbp/route_binding.py
- tests/test_route_binding.py
- tests/test_route_binding_integration.py

The binding includes the scene digest, complete capability
request, declared asset availability, selected technique,
provider, model, episode identifier, asset path and SHA-256.

The existing authorization store validates and consumes
the exact binding after audiovisual revalidation.

## Local evidence

Environment:
- Windows
- Python 3.13.17
- pytest 9.2.0
- FFmpeg and FFprobe 9.1

Results:
- Authorization tests: 14 passed in 9.65 seconds.
- Integration tests: 11 passed in 12.05 seconds.
- Expanded targeted regression: 89 passed.
- Tracked diff check: PASS.

Integration exercises the real router, native asset
importer, FFprobe, SHA-256, provenance registry and
SQLite authorization store.

Synthetic fixtures are used for the video, provider
catalog and reviewer identity.

## Verified protections

- Exact authorization consumption.
- Replay rejection.
- Expiration and revocation.
- Scene and request modification rejection.
- Provider and model mismatch rejection.
- Physical MP4 tampering rejection.
- Paid and unknown-price route rejection.
- Disabled and expired-price route rejection.
- Missing commercial eligibility rejection.

## Economic and operational boundaries

Incremental external API spend: BRL 0.
New dependencies: none.
External provider calls: none.
Production authorization: false.
Dispatch authorization: false.
Publication eligibility: false.
Artistic acceptance: NOT_ASSESSED.
Independent acceptance: NOT_RUN.

## Remaining limitations

The binding is verified at authorization consumption.
The renderer does not yet enforce the approved digest
throughout the rendering lifecycle.

Changes to asset bytes or provenance after authorization
consumption require additional protection.

Provider adapter version, price evidence and provenance
metadata are not fully frozen by the current binding.

The current implementation is scoped to native clips.
Other audiovisual techniques remain pending.

Real reviewer authentication, external provider rights,
quota availability and artistic quality remain unverified.

The pilot is not yet wired to consume approved bindings.

## Next action

Complete roadmap 09.05 by enforcing approved bindings
at the existing renderer boundary.

Reuse native clip staging and the existing renderer.
Prevent silent substitution of approved assets.

Then proceed with roadmap 09.07 through 09.10.

## Rollback

Revert the implementation commit if necessary.
No production data migration or external side effect
is introduced by this delivery.
