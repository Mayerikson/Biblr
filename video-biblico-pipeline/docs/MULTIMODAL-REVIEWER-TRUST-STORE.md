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

The repository provides an offline key-generation/signing/verification utility (`vbp-reviewer`), but it deliberately does not enroll or rotate keys. Do not edit the trust file from the same process that submits a decision.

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

This is an operational checklist, not a cryptographic signing tool. Offline key generation and reviewer signing are implemented below. Production private-key custody, administrative enrollment, rotation automation, and key-lifecycle audit events remain separate operational gates/backlog items.

## Current release gate

PR #164 implements verification and atomic application of a signed decision, but remains Draft. Exact-SHA CI must pass and the designated owner must complete the documented owner sign-off (PR #147); this is not an independent security review before this mechanism is enabled in a production workflow.

Cloudflare FLUX remains disabled pending the separate commercial-terms decision in Issue #160. No live inference, provider activation, credentials, quota use, publication, or spend is authorized by this runbook.

## Offline reviewer utility

Install the project security extra, then use the separate executable:

```text
pip install -e ".[security]"
vbp-reviewer --help
```

Generate a local encrypted Ed25519 private key and a public metadata file:

```text
vbp-reviewer keygen --private-key reviewer-private.pem --public-metadata reviewer-public.json --key-id reviewer-2027-01 --subject reviewer-alice
```

The passphrase is entered interactively twice and is never accepted as a command-line argument. The private key is encrypted PKCS#8 PEM; on POSIX systems its file mode is restricted to owner read/write. Windows file permissions must be restricted separately using the host's ACL tooling. Key generation refuses to overwrite existing key material. Keep the private key outside the repository and never upload it to GitHub, CI, the workspace, or the trust store.

The generated public metadata is **not a trust-store record and is not enrolled**. It includes an explanatory `note` field and intentionally omits scopes, validity dates, and revocation state. A trust administrator must create a valid trust-store record from the public key fields only, assign least-privilege scopes and validity dates, then install it through the controlled process above.

Export a persisted request snapshot from the Biblr ledger:

```text
vbp multimodal snapshot --request-id REQUEST_UUID --output request-snapshot.json
```

Sign an approval or rejection offline:

```text
vbp-reviewer sign --request-snapshot request-snapshot.json --private-key reviewer-private.pem --key-id reviewer-2027-01 --subject reviewer-alice --decision APPROVE --output decision-envelope.json
```

For a rejection, add `--reason "specific review rationale"`. The default proof lifetime is five minutes and the utility enforces a maximum of fifteen minutes. The signer refuses self-approval and binds the signature to the exact persisted request snapshot. The output is only a signed envelope; it does not change the ledger.


Validate the entire trust store (including duplicate key IDs/public keys, scope bounds, field shape and key validity intervals) without changing it:

```text
vbp-reviewer trust-check --trust-store reviewer-trust.json
```

Optionally verify the envelope offline before submission:

```text
vbp-reviewer verify --request-snapshot request-snapshot.json --trust-store reviewer-trust.json --envelope decision-envelope.json
```

Apply the proof to the ledger only from the host configured with the administrator-controlled trust store:

```text
vbp multimodal apply-signed-decision --request-id REQUEST_UUID --envelope decision-envelope.json --trust-store C:\\secure\\biblr\\reviewer-trust.json
```

The command reloads the request and applies the signed decision transactionally. A replay, expired request, missing trust store, invalid signature, duplicate nonce, or scope mismatch fails closed. Approval creates a scoped grant; rejection creates no grant. Neither command invokes a provider.

These commands are a cryptographic mechanism, not a substitute for organizational reviewer authorization. Only an independently approved public key enrolled by an administrator is trusted.

## Recovery after an interrupted or failed decision

- Stop dispatch and inspect the persisted request status, grant list and reviewer decision audit using the same host database. Do not manually edit ledger rows or issue an unsigned replacement grant.
- If the request remains PENDING and no decision or grant was committed, correct the database/disk issue and verify the original envelope against the current trust store and clock; retry only while its proof, request and key remain valid. Otherwise export the persisted snapshot and obtain a new signed decision.
- If a terminal request and audit row already exist, treat their persisted result as the outcome even if the CLI response was lost; do not retry or duplicate the grant. Inconsistency requires disabling dispatch and investigation.
- A revoked key blocks new decisions using that key. Revocation does not automatically invalidate grants previously issued by that key: identify those grants from the audit and explicitly revoke them when required. Coordinate revocation and decision submission under the administrator-controlled operational boundary; replacing a filesystem trust store is not atomic with a SQLite transaction.
- A permitted host operator must choose the administrator-owned trust-store path; this CLI is not a multi-user authorization boundary and must not expose arbitrary path selection to untrusted callers.
- Test only with ephemeral keys and isolated SQLite; do not create a production key or enable any provider during homologation.
