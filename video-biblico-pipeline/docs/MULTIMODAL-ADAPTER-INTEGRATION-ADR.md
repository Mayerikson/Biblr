# ADR-028 — Integração governada dos adapters multimodais

**Data:** 2026-12-17
**Base:** `main` (núcleo multimodal existente)
**Status:** proposta técnica para implementação incremental
**Escopo:** integração de adapters existentes; não habilita provedores nem autoriza chamadas externas.

## 1. Decisão arquitetural

O núcleo `vbp/multimodal/` será a fronteira comum de decisão, autorização, reserva e auditoria para novas operações multimodais. Os subsistemas existentes não serão substituídos em bloco.

Cada adapter deve declarar capacidade/operação, provider/model, perfil editorial, classe de privacidade, chave de idempotência e estimativa de custo com fonte e validade. O adapter só executa o efeito externo depois de receber uma decisão PASS e uma reserva válida. A callback `mark_started()` deve ser chamada imediatamente antes do primeiro efeito externo/faturável.

Falha antes de `mark_started()`: liberar a reserva. Falha depois do início: registrar UNKNOWN; nunca repetir automaticamente. Resposta concluída: liquidar custo real quando houver medição confiável; caso contrário, SETTLED_ESTIMATED e reconciliação posterior.

## 2. Inventário por subsistema e fronteira correta

| Subsistema atual | Gate já existente | Lacuna de integração | Decisão |
|---|---|---|---|
| Imagens placeholder | Execução local determinística | Nenhuma chamada externa; precisa preservar cache/manifests | Não criar reserva remota; manter offline |
| Imagens A1111/Forge | Endpoint local configurável | Não há prova de que o endpoint seja local confiável nem de que não haja cobrança indireta | Classificar como transporte local; exigir allowlist de loopback/host aprovado e política zero-cost explícita antes de qualquer chamada |
| Imagens Cloudflare | `allow_paid`, credenciais, limites diário/episódio e contador local | Não usa o ledger multimodal; contador JSON read/modify/write não é uma reserva transacional global | Integrar ao dispatcher antes de `_cloudflare_generate`; migrar a reserva de quota para transação atômica e manter o limite de segurança como teto adicional |
| TTS Gemini/ElevenLabs/Fish/Google Cloud | Voice Lab, estimativa, `State.plan_tts`, teto por episódio, cache e recibos | Não usa o ledger multimodal comum | Adotar integração em duas camadas: ledger multimodal autoriza provider/model/operação e o ledger TTS continua sendo o diário operacional por cena. Evitar contabilizar a mesma tarifa duas vezes no mesmo orçamento |
| Charon | Aprovação humana, texto autorizado, perfil bloqueado, autoridade externa e operação idempotente | Nenhuma integração pode contornar a autoridade ou substituir seu recibo | Charon permanece gate obrigatório e independente. Dispatcher multimodal será gate adicional antes do despacho, nunca alternativa ao Charon |
| FFmpeg/render | Renderer determinístico e validação FFprobe | Não é chamada de modelo | Não rotear FFmpeg por provedor multimodal. Manter proveniência e hashes de assets |
| Image Understanding / STT / Video Intelligence | Contratos de capacidade já declarados | Adapters de execução independentes ainda não comprovados | Implementar em módulos separados, começando por contratos de entrada/saída, limites de payload e testes offline |

## 3. Sequência de implementação

### P1-A — Imagem Cloudflare

1. Criar adapter isolado que recebe somente bytes/resultado validados e configuração já resolvida; não recebe nem registra secrets.
2. Antes da primeira requisição, validar registry, capability `image_generation`, operação, modelo, preço vigente, termos comerciais, perfil e grant exato.
3. Fazer reserva no ledger antes de abrir conexão.
4. Chamar `mark_started()` imediatamente antes de `urlopen`.
5. Em erro após início, manter UNKNOWN e bloquear retry automático; a quota local não pode ser liberada sem reconciliação.
6. Preservar limites diário/episódio como segunda barreira, mas tornar a reserva atômica entre processos.
7. Validar MIME, assinatura, dimensões, tamanho máximo, integridade e SHA-256 antes de gravar o asset/sidecar.
8. Testar somente com transporte fake; não chamar Cloudflare nos testes.

### P1-B — TTS governado

1. Resolver provider/model a partir da ficha versionada e comparar com o registry.
2. Revalidar consentimento, direitos, referência e perfil Charon sob os locks já existentes.
3. Criar uma autorização multimodal por operação/cena, com chave idempotente estável derivada de episódio, cena, hash do texto e identidade da voz.
4. Manter `State.plan_tts` como ledger de execução, teto por episódio, cache e status de cada cena.
5. Não marcar início no ledger multimodal antes de o controle Charon e as validações locais terminarem; marcar imediatamente antes do transporte real.
6. Falha de autoridade antes do transporte libera apenas a reserva multimodal; falha depois do início fica UNKNOWN e exige reconciliação.
7. Não duplicar a cobrança: definir um único ledger como fonte do teto monetário por operação, mantendo o outro com finalidade explícita de auditoria/execução.
8. Testar Gemini, ElevenLabs, Fish e Google Cloud com transporte fake; Charon com autoridade sintética e negativa.

### P2 — Image Understanding e Audio Intelligence

- Image Understanding: validar formato, dimensões, bytes, EXIF e classificação de privacidade; limitar imagens por tarefa; guardar hash do original e do derivado; separar OCR de interpretação semântica.
- Audio Intelligence: separar STT, diarização e análise semântica; validar duração, codec, canais, sample rate e limite de bytes; manter timestamp e hash do áudio original.
- Saídas de modelos são anotações não verificadas. Não podem ser promovidas a evidência factual, transcrição oficial ou citação sem revisão e fonte.

### P3 — Video Intelligence

- Extrair frames com FFmpeg determinístico; limitar quantidade, resolução e intervalo.
- Executar OCR/visão/STT por adapters separados e governados.
- Correlacionar timecodes, hashes de frame, áudio de origem e versão do modelo.
- Manter revisão humana e trilha de proveniência; não alterar o renderer final.

## 4. Invariantes de segurança

- Nenhuma chamada remota se `multimodal.enabled=false`, provider desativado, preço desconhecido/vencido, termos comerciais vencidos, grant ausente/revogado/expirado ou escopo divergente.
- Segredos são lidos no limite de transporte e nunca entram no registry, logs, exceptions, sidecars, manifests ou prompts de diagnóstico.
- Nenhum fallback para outro provider/model sem nova decisão e grant explícitos.
- Nenhum retry automático depois de início externo ou status UNKNOWN.
- Idempotência deve cobrir concorrência e reinício do processo; a chave não pode ser reutilizada para payload/escopo diferente.
- Arquivos temporários são removidos em falha; assets finais só são publicados após validação integral.
- Preço zero só é permitido quando verificado e explicitamente habilitado; ausência de preço nunca equivale a zero.
- Dados classificados como local-only não podem ser enviados a provider remoto.
- Direitos, consentimento e autorização editorial são gates independentes da autorização financeira.

## 5. Matriz mínima de testes

| Área | Casos obrigatórios | Resultado esperado |
|---|---|---|
| Registry/policy | provider disabled, capability mismatch, preço ausente/vencido, termos vencidos | BLOCKED sem transporte |
| Grant | ausente, escopo divergente, expirado, revogado, teto excedido | BLOCKED sem transporte |
| Dispatcher | cache hit, falha pré-início, falha pós-início, replay concorrente | RELEASED, RELEASED, UNKNOWN, uma única execução |
| Cloudflare | limite concorrente, timeout após envio, resposta Base64/MIME inválida, imagem truncada | quota atômica, UNKNOWN quando incerto, asset não publicado |
| TTS | provider/model mismatch, cache hit, texto fora da aprovação Charon, revogação, interrupção | nenhum bypass de gate; estado consistente nos dois ledgers |
| Privacidade | local-only com provider remoto, payload excessivo, metadata/secret em logs | bloqueio e redaction |
| Regressão | placeholders, Piper local, Voice Library, render FFmpeg, manifesto/hash | comportamento legado preservado |

## 6. Critérios de aceite e rollout

1. Cada adapter é entregue em PR separada, com testes unitários e integração fake/offline.
2. CI Linux e Windows aprovados no SHA exato; suíte offline sem credenciais e sem rede.
3. Revisão de segurança verifica o ponto exato de `mark_started()`, concorrência, idempotência, redaction e ausência de fallback.
4. Provedores permanecem desativados por padrão.
5. Habilitação de provider, chamada real, quota ou orçamento requer autorização específica posterior; autorização geral de desenvolvimento não equivale a autorização de consumo pago.
6. Nenhuma mudança em `main` por push direto; integrar somente PR homologada.

## 7. Fora do escopo

- Ativar Cloudflare, OpenRouter, Gemini, ElevenLabs, Fish Audio, Google Cloud TTS ou endpoints externos.
- Criar ou modificar credenciais, contas, subscriptions ou infraestrutura paga.
- Remover o ledger TTS, a autoridade Charon, os controles de direitos ou a revisão humana.
- Trocar FFmpeg como renderer final.
- Publicar vídeos, imagens, áudio ou conteúdo gerado.


## 8. Reviewer identity — signed decision contract (implementation gate)

Approval **and rejection** are privileged decisions. Both remain disabled until this
contract is implemented and independently reviewed. A CLI name, environment variable,
boolean flag, GitHub commit author field or self-declared email is not identity proof.

### 8.1 Cryptographic profile

- Use Ed25519 signatures over a deterministic UTF-8 canonical JSON payload (RFC 8785
  JCS, with duplicate keys rejected before canonicalization).
- Use a vetted, maintained cryptographic implementation; do not implement Ed25519,
  JSON canonicalization or constant-time primitives locally.
- Separate key generation/signing from the pipeline process. The private key must not
  be stored in the repository, workspace, SQLite database, CI variables or application
  host. Prefer an operator-controlled hardware-backed key or isolated signing device.
- The verifier receives only a public-key trust store provisioned out-of-band by an
  administrator. The same CLI invocation that submits a decision must not add, replace
  or trust a public key.
- Trust records bind `key_id`, reviewer subject, allowed role/scope, activation time,
  optional expiry and revocation state. Unknown, expired, revoked or out-of-scope keys
  fail closed.

### 8.2 Signed envelope

The signed payload must include all of the following fields, with a fixed schema and
version; unknown fields and duplicate JSON keys are rejected:

- `schema`: fixed version identifier (for example `biblr.multimodal.grant-decision.v1`);
- `decision_id`: cryptographically random unique identifier;
- `request_id` and `request_sha256`: digest of the immutable request snapshot;
- `decision`: exactly `APPROVE` or `REJECT`;
- `reviewer_subject`, `key_id`, and `reviewer_role`;
- `issued_at` and `expires_at` in UTC RFC 3339 format;
- `nonce`: at least 256 bits from an OS cryptographic random source;
- `reason`: mandatory for rejection; optional bounded rationale for approval.

The request digest is computed from a canonical snapshot containing provider, model,
capability, operation, maximum cost, currency, maximum calls, editorial profile,
requester identity, request creation time and requested expiry. The verifier reloads
the request from SQLite and recomputes this digest; it never trusts request fields
copied into the envelope.

Use domain separation: sign the UTF-8 bytes of a fixed prefix such as
`BIBLR-MULTIMODAL-DECISION-V1\\0` concatenated with the canonical payload bytes.
The signature is detached and encoded as strict base64url. The envelope itself is
not accepted as proof unless every schema, identity, scope, time and signature check
passes.

### 8.3 Atomic decision and replay protection

Inside one SQLite `BEGIN IMMEDIATE` transaction:

1. Load the request and require status PENDING and an unexpired request.
2. Recompute and compare `request_sha256`.
3. Resolve `key_id` against the externally provisioned trust store; verify Ed25519.
4. Require the signed reviewer subject to match the trusted key record and differ
   from the requester using stable subject IDs, not display names.
5. Require reviewer role/scope to authorize this exact provider/model/capability and
   budget ceiling.
6. Check signed issue/expiry times, bounded clock skew and nonce length.
7. Insert `decision_id`, signature digest and nonce into a table with UNIQUE
   constraints; reject any replay or duplicate decision.
8. Apply exactly one state transition. APPROVE may create the scoped grant in the
   same transaction; REJECT stores the signed reason. Commit atomically.

Any failure leaves the request unchanged and creates no grant. A failed or ambiguous
database commit must be reconciled by decision ID before any retry; never create a
second grant to recover from uncertainty.

### 8.4 Key lifecycle and audit

- Key enrollment, rotation and revocation are administrator-controlled operations
  outside the decision CLI, with their own immutable audit events.
- Revoking a key blocks future decisions. Define and document whether historical
  decisions remain valid for audit; revocation must not silently rewrite history.
- Persist the canonical payload hash, signature hash, key ID, reviewer subject,
  decision ID, request digest, verification timestamp and resulting grant ID.
  Do not persist private key material.
- Keep audit events append-only at the application layer; restrict SQLite file
  permissions and back up the ledger. Treat local database administrators as inside
  the host trust boundary.
- Test forged signatures, changed request fields, duplicate JSON keys, unknown or
  revoked keys, requester self-approval, wrong role/scope, expired proofs, future
  timestamps beyond allowed skew, nonce replay, decision replay, concurrent
  approvals/rejections and crash/commit ambiguity.

### 8.5 Delivery order

1. Define and review the canonical schema and test vectors.
2. Add trust-store parsing and signature verification only; no grant mutation.
3. Add negative tests and cross-platform deterministic test vectors.
4. Add atomic decision/replay tables and migration tests.
5. Add the signing workflow as a separate operator-controlled tool.
6. Keep both CLI decision commands blocked until all gates pass on exact Linux and
   Windows SHAs and an independent reviewer signs off.

This section is a design contract, not an implementation claim. Until the sequence is
complete, grant approval and rejection remain disabled, providers remain disabled,
and no live inference or spend is permitted.

### Implementation status — 2026-12-18

Phase 1 of section 8 is implemented in stacked PR #164:
- Side-effect-free Ed25519 proof verification using the vetted `cryptography` package.
- RFC 8785 canonical JSON, duplicate-key rejection, domain-separated signatures and strict base64url decoding.
- Immutable request-snapshot digest binding, trusted key/subject/role checks, key activation/expiry/revocation checks, requester separation, bounded proof lifetime, and provider/model/capability/operation/currency/budget scope checks.
- Positive and negative offline tests.

This is **verification only**. It does not mutate SQLite, consume/replay-protect nonces, persist decisions, approve/reject requests, issue grants, enroll keys, or activate providers. Those operations remain blocked pending the atomic transaction/replay implementation, out-of-band trust-store administration, exact-SHA CI, and security review. No production key or private key material is stored in the repository.

### Atomic signed-decision implementation — phase 2

The second implementation slice is implemented on the feature branch. Exact HEAD `65e7378f6dae98ca7a3bd158d900682954be4560` passed CI #2133 (push) and #2134 (pull request), with all three workflows passing in both runs and 1,076 Python tests passing.

- The ledger reads the reviewer trust store only from a host-configured `trust_store_path`; the decision API no longer accepts caller-supplied trust-store JSON. A missing or unavailable host trust store fails closed.
- `apply_signed_decision()` opens `BEGIN IMMEDIATE`, reloads the pending request, checks its expiry and immutable snapshot, verifies the signed envelope, and applies the decision inside the same SQLite transaction.
- Approval inserts the scoped grant, immutable decision record, and APPROVED request transition atomically. Rejection inserts the immutable decision record and REJECTED transition without creating a grant.
- Decision ID, request ID, and nonce digest have database uniqueness constraints. Replays and duplicate nonces are rejected.
- Reviewer decision records have SQLite triggers rejecting UPDATE and DELETE operations.
- Audit queries expose decision metadata and digests, never private keys or credentials.
- Tests cover approval, rejection, forged signatures, expired requests, replay, cross-request nonce reuse, concurrent duplicate approvals, missing host trust configuration, and append-only audit behavior.

The trust-store file and its parent directory remain part of the host administrator's trust boundary and must be provisioned and permissioned out-of-band. The later phase 3 section below documents the offline signing CLI; neither phase enrolls or rotates keys.

**Not yet enabled:** no provider activation, inference, publication, credential creation, quota use, or spend. Keep PR #164 in Draft until exact final-SHA CI passes and the repository owner completes the designated owner review. The repository owner has waived the separate-independent-review requirement in PR #147; do not describe this waiver as independent review. Host trust-store provisioning and key enrollment remain administrator-controlled.

### Offline reviewer signing utility — phase 3

Added the separate `vbp-reviewer` command (security extra required):

- `keygen` creates an Ed25519 keypair; private key is encrypted PKCS#8 PEM with an interactive passphrase and restrictive POSIX file mode. Existing key material is never overwritten. Public metadata is **not enrolled** and requires administrator review.
- `sign` signs a request snapshot with RFC 8785 + domain-separated Ed25519. It enforces reviewer/requester separation, exact snapshot fields, bounded proof lifetime (maximum 15 minutes), random 32-byte nonce, and signed rejection rationale.
- `verify` performs offline verification against the administrator trust store and request snapshot without applying the decision.
- `trust-check` validates the entire trust store (record shape, unique key IDs/public keys, key validity intervals, scope bounds, duplicate scopes and currency codes) without modifying it or exposing public-key bytes.
- `vbp multimodal snapshot` exports the persisted immutable request snapshot.
- `vbp multimodal apply-signed-decision` loads the externally provisioned trust store and atomically applies a verified proof. It does not call a provider.

The trust-store runbook documents the complete offline flow and the distinction between public-key metadata and administrator enrollment. Windows private-key ACLs remain a host setup responsibility; the tool does not attempt to modify Windows ACLs automatically.

**Current gate:** key generation and signing do not enroll reviewers or confer authority. The public key must be reviewed and enrolled by the designated repository owner/trust administrator under the owner-review policy recorded in PR #147. The latest branch commits are undergoing exact-SHA CI. PR #164 remains Draft pending final exact-SHA CI and owner sign-off. The separate Cloudflare/BFL commercial-rights decision in Issue #160 remains a distinct provider-activation gate.
