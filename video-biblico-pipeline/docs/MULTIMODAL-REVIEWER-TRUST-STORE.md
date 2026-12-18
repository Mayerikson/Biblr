# Multimodal reviewer trust-store operations

Status: implementation guidance only. No production reviewer key is enrolled by this document.

## Trust boundary

The trust store is provisioned out-of-band by the host administrator. The application reads it through the `trust_store_path` passed when constructing `AuthorizationLedger`. The decision envelope API deliberately does not accept a trust store from the caller.

The trust-store file and its parent directory are part of the host trust boundary:

- Store it outside the repository, application workspace, SQLite database, CI artifacts, and shared project folders.
- Make it readable by the pipeline service account and writable only by the designated trust administrator.
- Do not put private keys in this file. It contains raw Ed25519 public keys only.
- Do not commit production trust stores or public-key enrollment changes without a separate administrative review.
- Back up the trust store securely and retain an auditable change record outside the decision ledger.
- If the file is missing or unreadable, reviewer decisions must fail closed.

The repository does not yet provide a key-enrollment or rotation CLI. Do not invent one by editing the trust file from the same process that submits a decision.

## JSON format

The top-level object contains exactly `schema` and `keys`. Every key record contains exactly:

- `key_id`: unique stable key identifier.
- `subject`: stable reviewer identity, not a display name or email.
- `role`: role bound to the signature.
- `public_key`: 32 raw Ed25519 public-key bytes encoded as unpadded base64url.
- `scopes`: exact provider/model/capability/operation/currency and budget ceilings.
- `not_before`, `expires_at`: timezone-aware RFC 3339 timestamps.
- `revoked`: boolean; only literal `false` is accepted for an active key.

Example shape (the public key below is a zero-byte placeholder and MUST NOT be used):

```json
{
  "schema": "biblr.multimodal.trust-store.v1",
  "keys": [
    {
      "key_id": "REPLACE-WITH-ADMIN-ASSIGNED-KEY-ID",
      "subject": "REPLACE-WITH-STABLE-REVIEWER-SUBJECT",
      "role": "multimodal-reviewer",
      "public_key": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
      "scopes": [
        {
          "provider_id": "cloudflare",
          "model_id": "@cf/black-forest-labs/flux-2-klein-4b",
          "capability": "image_generation",
          "operation": "generate",
          "currency": "USD",
          "max_cost": "0.50",
          "max_calls": 2
        }
      ],
      "not_before": "2026-12-18T00:00:00Z",
      "expires_at": "2027-01-18T00:00:00Z",
      "revoked": false
    }
  ]
}
```

The sample provider scope is illustrative only. It does not assert commercial-use rights, enable Cloudflare, create a grant, or authorize a live request.

## Decision verification limits

- Ed25519 signatures are detached and encoded as strict, canonical, unpadded base64url.
- Nonces decode to 32 bytes and are consumed once by the SQLite ledger.
- Decision proofs have a maximum 15-minute lifetime and a ±5-minute clock-skew allowance.
- The request digest binds the persisted request snapshot; a signed payload cannot change provider, model, operation, budget, currency, call count, requester, or expiry.
- Reviewer and requester stable subjects must differ.
- Key ID, subject, role, active period, revocation state, and authority scope must match.
- Approval, rejection, decision audit insertion, and grant insertion (approval only) are committed in one SQLite transaction.
- Decision audit rows reject application-level UPDATE and DELETE operations.

## Key lifecycle procedure — not yet automated

Until a dedicated administrator workflow exists:

1. Generate the private key outside the pipeline host, preferably in hardware-backed or isolated signing storage.
2. Export only the raw public key to the administrator-controlled trust store.
3. Assign a unique key ID and stable reviewer subject; verify role and least-privilege scope.
4. Review the proposed trust-store diff with a second administrator before installation.
5. Install the file with restrictive filesystem permissions and record its hash, owner, timestamp, and change ticket in the organization's external audit system.
6. For revocation, set the key record's `revoked` field to `true` through the same controlled change process. Do not delete historical decision rows.
7. For rotation, enroll a new key under a new key ID, validate it, then revoke the old key in a separately reviewed change.

This is an operational checklist, not a cryptographic signing tool. Key generation, private-key custody, reviewer signing, enrollment approvals, rotation automation, and key-lifecycle audit events remain separate backlog items.

## Current release gate

PR #164 implements verification and atomic application of a signed decision, but remains Draft. Exact-SHA CI must pass and an independent security review must approve the implementation and trust-store operations before this mechanism is enabled in a production workflow.

Cloudflare FLUX remains disabled pending the separate commercial-terms decision in Issue #160. No live inference, provider activation, credentials, quota use, publication, or spend is authorized by this runbook.
