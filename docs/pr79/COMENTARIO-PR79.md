## Rastreabilidade técnica do Voice Lab

O head público observado neste PR é `31512af44156f9e8239b5028ec1e6aacaa2a3fb8`. O candidato congelado para revisão é `8dfcdc164f8f3182334b209b6dcaedf2f49baca6`, preservado no pacote `PR79-8dfcdc1-review.zip`.

- `580396c` · 567 testes offline, escopo de ticket, limite de áudio e recuperação sintética.
- `c2e2bc1` · 580 testes offline, serialização entre instâncias, revogação, idempotência e rejeição de WAV truncado.
- `8dfcdc1` · 586 testes na reexecução offline, incluindo seis novos casos de validação do chunk `fact` e rejeição antes de gravar master e sidecar.

SHA-256 do pacote candidato · `288c3f81b37249e03406a0651aecc45f0d99c47ea0f39fb9d978f05eb2c2cdca`.

Parecer registrado · **APPROVE offline**, com `independent: false` por participação na implementação. A revisão independente do SHA, a homologação do backend real, a CI do candidato e o Windows nativo permanecem pendentes. O PR permanece bloqueado.

Revisão por terceiro, homologação do backend real, CI do SHA exato e Windows nativo estão **NOT_RUN**. O plano de validação e as decisões de orçamento serão vinculados no índice documental após a publicação autorizada.
