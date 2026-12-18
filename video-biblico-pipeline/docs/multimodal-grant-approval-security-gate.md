# Multimodal grant approval — security gate

## Current behavior

Grant requests can be created and inspected, but grant issuance is intentionally disabled.

The previous approval path accepted `--approved-by` as a free-form string and compared it with `requested_by`. This only detects identical strings. It does not authenticate a reviewer or prove that a distinct human approved the request.

The public ledger methods for grant issuance now fail closed, as does the CLI. A private persistence helper remains only for controlled test-fixture setup; Python privacy conventions are not a security boundary against code running with the same process or database permissions. A different name, an explicit `--confirm`, or a caller-supplied boolean must never be treated as reviewer authentication.

## Re-enablement criteria

Grant issuance must remain disabled until all of the following exist and are tested:

1. A trusted identity provider or cryptographic signature verification rooted in an operator-managed trust anchor.
2. Proof bound to the exact grant request ID and immutable request fields (provider, model, capability, operation, budget, currency, call limit, editorial profile and expiry).
3. Verified reviewer identity distinct from the requester, with authorization to approve this scope.
4. Replay protection, expiry, revocation and auditable decision evidence.
5. Negative tests for forged names, altered request fields, expired/replayed proofs, untrusted keys and requester self-approval.

The trust anchor must not be supplied by the same untrusted CLI invocation that requests approval.

## Operational status

- Request creation: enabled; creates PENDING only.
- Request inspection/expiry: enabled.
- Manual rejection: **BLOCKED** until authenticated reviewer proof exists; it is a privileged audit-state transition.
- Grant issuance: **BLOCKED**.
- Provider activation, credentials, live inference and spend: separately gated and remain disabled.
