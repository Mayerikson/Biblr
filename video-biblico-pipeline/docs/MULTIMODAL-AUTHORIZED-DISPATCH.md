# Multimodal authorized dispatch — execution boundary

**Status:** P2 policy core. The dispatcher is provider-neutral and contains no network client.

## Required call sequence

1. Resolve a capability request against the provider registry.
2. Confirm current price, current commercial terms, privacy class, capability and operation.
3. Validate the exact scoped owner grant, or an explicitly enabled verified zero-cost policy.
4. Persist an idempotent budget reservation in SQLite.
5. Invoke the adapter with a start callback.
6. The adapter calls the callback immediately before its first external or billable side effect.
7. On success, record actual usage when available; otherwise close as SETTLED_ESTIMATED and reconcile later.
8. On failure after start, retain the reservation as UNKNOWN; never release or automatically repeat it.
9. On failure before start, release the reservation. A repeated idempotency key returns the original record and cannot create a duplicate call.

## Settlement states

- RESERVED: authorization and budget reserved; no external call started.
- STARTED: adapter signaled immediately before dispatch.
- UNKNOWN: request may have reached the provider, but the outcome is ambiguous; budget remains reserved.
- SETTLED_ESTIMATED: operation succeeded but the provider did not return billable usage; the estimate remains reserved until reconciliation.
- SETTLED: actual usage recorded.
- OVERRUN: actual usage exceeded the estimate or grant ceiling; recorded visibly and never hidden.
- RELEASED: operation was proven not to have been dispatched.

## Adapter contract

The adapter receives a callback and must invoke it exactly before the external side effect. Cache hits and local preflight-only results do not invoke it. An adapter that performs network I/O without calling the callback violates the contract.

dispatch_authorized is the approved generic boundary for future paid modality adapters. It does not publish content, change editorial approvals, or bypass Charon voice authority. A successful route decision alone is not a spend reservation.

## Reconciliation

When a provider later exposes actual usage, call AuthorizationLedger.reconcile(reservation_id, actual_cost). Lower actual cost releases the difference from the grant's remaining budget; higher actual cost is recorded as OVERRUN. Unknown operations remain reserved until reconciled or explicitly resolved by an audited operator decision.
