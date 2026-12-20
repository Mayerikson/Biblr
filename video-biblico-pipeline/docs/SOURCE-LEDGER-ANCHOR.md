# Source pilot ledger continuity witness (offline)

## Contract

A valid `LedgerAnchor` is a canonical, bounded JSON record containing four fields:
schema version, revision, current ledger SHA-256 and previous anchor SHA-256
(null for revision zero). It contains no raw capture, database, credentials,
request IDs, topic names or approval record.

- `pin_snapshot` requires an independently trusted digest of an existing
  consumed round. It proposes a root witness; it cannot establish trust or
  authorize a new round.
- `advance_anchor` checks that the predecessor snapshot matches the pinned
  digest, the immutable round is identical, and exactly one reservation or
  settlement was appended without rewriting the prior history. It returns a
  successor with the predecessor's anchor digest.
- `verify_snapshot` compares a stable snapshot against a caller-supplied
  trusted current witness. Older, competing and modified snapshots fail.
- State and PilotQuota remain authoritative for local writes, quotas, grants
  and no-retry policy. An anchor is not a grant or a distributed reservation.

## Reproducible isolated test

```sh
python -m unittest discover -s tests -p 'test_source_ledger_anchor.py' -v
```

The Git integration test creates a disposable bare repository configured
to deny non-fast-forward updates and branch deletion. Two independently
cloned writers propose different successors of the same predecessor. Only
one fast-forward is accepted. A fresh clone reads the winner, checks its
SQLite fingerprint, and rejects the losing and old snapshots. The committed
tree contains only the hash witness. All paths are local temporary paths;
Git's protocol allowlist is file-only. The test also exercises failed
settlements, invalid encodings, omitted events and rollback attempts.

## Deployment boundary

This is an offline contract and local Git transport proof, not remote storage
homologation. A real integration must establish private access, a trusted
initial checkpoint, atomic compare-and-swap and durable retention independent
of backup recovery, effective no-overage controls, and protection from
branch deletion, history rewrites and unauthorized writers. The current
anchor must be obtained from that independently trusted store before any
future recovery; never infer it from the backup being verified.

A competing or ambiguous storage result must stop work. A successful
anchor operation is not proof that capture bytes were durably stored, or
that an HTTP request was made. The future workflow must bind the ledger
reservation and durable witness before network dispatch; an interruption
between these operations must fail closed. Rollback of the entire trusted
store, malicious authorized writers and remote distributed coordination
are not covered by this demonstration. No remote adapter, workflow,
credentials, source grants, network transport, or provider activation are
included. The change has no state migration; it can be reverted as code.
