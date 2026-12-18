# Cloudflare Image Adapter — integration contract

## Status

The governed adapter is implemented in `vbp.multimodal.cloudflare_images`.
It is an opt-in execution boundary, not a production provider activation.
The legacy `vbp.media.make_images` path is intentionally unchanged until
an owner-approved grant lifecycle and a verified provider quote are wired in.

## Required controls before live integration

1. **Provider catalog:** declare the exact Cloudflare account-scoped model,
   capability `image_generation`, operation `generate`, privacy class,
   adapter version and enabled state. Keep `enabled = false` until review.
2. **Verified price:** attach a complete `PriceQuote` using an official,
   current pricing source, a defined unit, currency, verification timestamp
   and expiry. Never represent an unknown tariff as zero.
3. **Commercial terms:** record the official terms source and a bounded
   verification window. A boolean alone is not sufficient evidence.
4. **Owner grant:** issue a scoped `AuthorizationGrant` for one provider,
   exact model, capability, operation and editorial profile, with an explicit
   USD ceiling, call limit, approver and expiry. Persist it through
   `AuthorizationLedger.add_grant`; do not create grants from environment
   variables or a generic CLI `--live` flag.
5. **Secrets:** load the account ID and API token from the configured
   environment variable names. Never store values in TOML, the registry,
   logs, manifests or receipts.
6. **Live gate:** require both the existing explicit live CLI consent and a
   valid, unrevoked, unexpired ledger grant. A missing control blocks before
   network I/O.

## Dispatch guarantees

- Exact manual provider/model selection; no fallback and no retry.
- SQLite `BEGIN IMMEDIATE` reservation before the transport starts.
- The grant enforces aggregate call count and spend ceiling across concurrent
  processes. Unknown outcomes retain their reservation.
- Idempotency keys cannot be reused for another payload or operation.
- Transport failures after `mark_started()` are recorded as UNKNOWN.
- PNG chunk framing, consecutive IDAT ordering, critical-chunk support, reserved
  chunk bits, PLTE uniqueness/position, IHDR dimensions, CRCs and terminal IEND
  are checked in the standard library even without Pillow; Pillow verification
  adds a deeper decode check when available.
- JPEG is rejected when Pillow is unavailable. SOI/EOI marker checks alone do
  not prove valid JPEG segment structure, so the adapter fails closed rather
  than accepting marker-only payloads.
- Successful dispatch is settled at the verified estimate until an authoritative
  provider usage record is reconciled.

## Remaining integration work

- Implement authenticated grant issuance backed by an operator-managed trust anchor and a proof bound to the immutable request; do not expose direct grant insertion as an operational command.
- Adapt `media.make_images` to create one stable idempotency key per episode
  and scene, resolve the catalog entry, load the ledger and call this adapter.
- Preserve the current cache/manifest behavior and keep local, placeholder and
  externally supplied image paths independent from the paid Cloudflare path.
- Add an end-to-end offline test proving the legacy pipeline makes zero network
  calls without a grant and that a grant is consumed only once across retries.
- Run the exact-SHA Linux, Windows and authority-worker CI matrix, then obtain
  independent security review before removing Draft status.

## Offline verification

From `video-biblico-pipeline`:

```cmd
python -m pytest tests/test_multimodal_cloudflare_images.py tests/test_multimodal_ledger.py -q
```

No live provider credentials or external requests are required by these tests.
