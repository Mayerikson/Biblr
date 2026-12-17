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
