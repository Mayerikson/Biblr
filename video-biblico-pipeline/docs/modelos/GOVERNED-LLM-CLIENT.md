# Governed LLM client — controlled text execution

**Status:** opt-in integration layer. Existing pipeline callers continue to use the legacy LLMClient until explicitly migrated.

## Execution path

GovernedLLMClient combines:
- the multimodal provider registry and deterministic route policy;
- one explicit provider built through build_provider;
- the existing LLMClient cache, structured JSON extraction, observation and run budget;
- the shared SQLite authorization/reservation ledger;
- the generic dispatch boundary.

The selected provider/model must match the registry exactly. The governed client constructs an LLMClient with a single provider, cross-provider fallback disabled, and automatic JSON repair retries disabled. This ensures the reservation represents one bounded provider operation.

The provider wrapper calls the dispatch start callback immediately before the actual provider request. A cache hit or local budget block does not start a remote operation and releases the reservation. A failure after dispatch is marked UNKNOWN. Successful operations without provider-reported usage are SETTLED_ESTIMATED pending reconciliation.

## Usage

Construct a CapabilityRequest for capability text and operation complete, load the provider catalog, and pass a current scoped AuthorizationGrant. The provider must be enabled in both the multimodal registry and transport configuration. The grant must match provider, model, capability, operation, currency, profile, expiry and cost ceiling.

## Boundaries

- This is opt-in; the existing documentary pipeline is not silently switched to the new client.
- No live provider request is made by the implementation tests.
- The configured operation estimate must conservatively cover the request; actual usage reconciliation remains necessary when a provider exposes it.
- No paid fallback or JSON-repair retry is performed.
- Charon, voice authority, image budgets, media manifests, FFmpeg, editorial evidence and publication approvals remain separate gates.
