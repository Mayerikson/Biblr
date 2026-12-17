# Multimodal authorization operations

The multimodal ledger is stored at `workspace/multimodal.sqlite3` (or the
configured workspace). This operational interface is intentionally limited
to inspection and revocation. It does not create, approve, extend or activate
grants, and it never displays provider credentials.

## Read-only commands

```cmd
python scripts/vbp.py multimodal audit
python scripts/vbp.py multimodal grants --active-only
python scripts/vbp.py multimodal reservations --limit 100
python scripts/vbp.py multimodal reservations --grant-id GRANT_ID
python scripts/vbp.py multimodal reservations --status UNKNOWN
```

Grant listings expose scope, approval metadata, limits and revocation status.
Reservation listings expose provider/model, operation, cost estimate, actual
cost and lifecycle state. Results are bounded to 100 by default and at most
1,000 records per command.

## Revocation

Revocation is an explicit, immediate action:

```cmd
python scripts/vbp.py multimodal revoke --grant-id GRANT_ID
python scripts/vbp.py multimodal revoke --grant-id GRANT_ID --confirm
```

The first command is a dry confirmation check and performs no mutation. The
second records the revocation timestamp. Revocation is idempotent; a second
attempt reports that the grant was already revoked or was not found.

## Operational safety

- The CLI does not provide grant issuance. A grant must be created through a
  separately reviewed owner-approval workflow.
- Revoking a grant blocks future reservations. Existing reservations remain
  in the ledger for accounting and incident review.
- UNKNOWN and OVERRUN reservations must never be silently deleted or released.
- Keep the SQLite workspace protected by OS-level file permissions and backups.
- This interface does not enable any provider or initiate a network request.


## Two-person grant approval

A grant request is a proposal only; it cannot authorize provider dispatch.

Create a bounded request:

```cmd
python scripts/vbp.py multimodal request --provider cloudflare --model flux-test --capability image_generation --operation generate --max-cost 0.25 --currency USD --requested-by producer --expires-at 2026-12-20T00:00:00Z --max-calls 2 --editorial-profile biblr-biblical
```

Review pending requests:

```cmd
python scripts/vbp.py multimodal requests --status PENDING
```

A second, distinct responsible person must approve the exact request ID:

```cmd
python scripts/vbp.py multimodal approve-request --request-id REQUEST_ID --approved-by reviewer --confirm
```

The ledger rejects self-approval (case-insensitive), expired requests and repeat approval.
The grant is inserted and the request marked APPROVED in one SQLite transaction.
The approved scope, ceiling, call count, profile and expiry are copied exactly from
the request; the approver identity and approval timestamp are recorded separately.

This is a two-person control within the CLI, not cryptographic identity proof.
The operating organization must authenticate the requester and approver out of band.
Do not treat a typed name as proof of identity, and do not approve requests without
independent owner verification. Provider enablement and production activation remain
separate gates.


## Reject and expire pending requests

A reviewer can reject a pending request with an explicit reason:

```cmd
python scripts/vbp.py multimodal reject-request --request-id REQUEST_ID --rejected-by reviewer --reason "scope not approved" --confirm
```

The requester cannot reject their own request. The reviewer identity, timestamp and
reason are persisted for audit. Existing SQLite ledgers are migrated additively to
include the decision-reason field. Rejection does not create a grant.
Expired pending requests can be marked in a bounded maintenance pass:

```cmd
python scripts/vbp.py multimodal expire-requests
```

The expiry sweep only changes PENDING requests whose expiry timestamp has passed.
It never creates grants, changes existing grants or initiates provider calls.


Grant requests require a strictly positive budget and a bounded call count
(1–1,000). Zero-cost or negative-budget requests are rejected before they enter
the approval queue. This workflow is for explicitly budgeted provider operations;
it is not a mechanism to authorize free local processing.
