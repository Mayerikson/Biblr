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


## Grant approval gate

Grant issuance is **disabled** until authenticated reviewer identity is implemented.

The former CLI accepted a free-form `--approved-by` name. That value is not identity proof and must not be used to issue a grant. The public ledger methods also fail closed. The private persistence helper is only for test fixtures and is not a security boundary against code running with the same process or database permissions.

Do not use the former `approve-request` command to authorize a provider. A pending request remains pending until a future, separately reviewed identity-verification workflow is deployed.

See [multimodal grant approval security gate](../multimodal-grant-approval-security-gate.md) for the required re-enablement criteria.

## Reject and expire pending requests

Manual rejection is **disabled** until reviewer identity is authenticated. A free-form
`--rejected-by` value is not proof of identity; the public ledger API and CLI fail
closed even when `--confirm` is supplied. Pending requests remain pending until the
signed reviewer-decision workflow is implemented and independently reviewed.

Expired pending requests can still be marked in a bounded maintenance pass:

```cmd
python scripts/vbp.py multimodal expire-requests
```

The expiry sweep only changes PENDING requests whose expiry timestamp has passed.
It never creates grants, changes existing grants or initiates provider calls.


Grant requests require a finite non-negative budget and a bounded call count
(1–1,000). A signed zero-ceiling grant permits only a current zero-cost quote
within its exact scope; a positive quote is refused, and an unexpected charge
is recorded as an overrun and exhausts that zero ceiling. This does not confirm
an account's free-tier eligibility or prevent charges on the provider side.
Never enter a zero quote unless the actual access route and quota have been
verified to reject billable usage. Commercial rights, provider activation,
reviewer identity and all existing dispatch gates remain mandatory. Pending
requests and signed grants do not activate providers.
