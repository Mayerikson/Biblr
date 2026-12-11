# PR #79 — Estado técnico e decisões de publicação

**Candidato congelado** `8dfcdc164f8f3182334b209b6dcaedf2f49baca6`.  
**Head público** `31512af44156f9e8239b5028ec1e6aacaa2a3fb8`, conforme a última consulta registrada. Reconferir antes da publicação.  
**Pacote candidato** `PR79-8dfcdc1-review.zip`, SHA-256 `288c3f81b37249e03406a0651aecc45f0d99c47ea0f39fb9d978f05eb2c2cdca`.

| Evidência | Estado | Escopo |
| --- | --- | --- |
| 567 → 580 → 586 | PASS nos três marcos documentados | Suíte local offline. No candidato, reexecução com os mesmos 586 IDs e resultados do JUnit do pacote. |
| Concorrência, revogação e idempotência | PASS offline | Gateway sintético com SQLite compartilhado. A ordem entre revogação e início atômico foi exercitada. |
| WAV | PASS offline | Truncamento, divergência do chunk fact, rejeição antes de master e sidecar e limite de 30.000.000 bytes. |
| Parecer técnico | APPROVE offline, `independent: false` | O autor participou da implementação e da montagem do pacote. |
| Revisão por terceiro | NOT_RUN | Parecer próprio no SHA exato, com autoria, evidências e limitações. |
| Backend real | NOT_RUN | Requer adapter de autoridade, gateway isolado, identidade, persistência distribuída, recuperação/failover e comprovação de custo zero. |
| CI GitHub no SHA exato | NOT_RUN | O objeto precisa estar disponível ao GitHub em ref autorizada. CI local pelo bundle é evidência auxiliar. Registrar SHA realmente testado. |
| Windows nativo | NOT_RUN | Validar clone descartável, filesystem e links, SQLite, recuperação e WAV com rede bloqueada e fixtures sintéticas. |

## Segurança e créditos

Usar dados sintéticos, preservar as proteções e manter sem egress de síntese. O ensaio real exige autorização de ambiente, identidades de menor privilégio, coletor sem faturamento e evidência financeira antes/depois. Síntese real, créditos e infraestrutura tarifada exigem autorização expressa. O dossiê mantém revisão independente e homologação operacional como decisões separadas do parecer offline.

## Destinos no GitHub

| Arquivos desta entrega | Destino proposto |
| --- | --- |
| `COMENTARIO-PR79.md` | Corpo de um comentário na aba Conversation do PR #79, após autorização. Atualizar a observação do head e acrescentar permalinks somente quando existirem. |
| `README.md`, `HISTORICO-E-TESTES.md`, `ESTADO-E-DECISOES.md`, `PR79-8dfcdc1-INTEGRIDADE.md` | `docs/pr79/` em branch documental proposta `docs/pr79-rastreabilidade`, criada a partir de uma ref pública autorizada. |
| `relatorios/`, `evidencias/`, `homologacao/` | Subpastas de `docs/pr79/`, referenciadas pelo índice. Revisar dados sensíveis antes da publicação. |
| ZIP do candidato e digest externo | Armazenamento de artefatos autorizado. Inserir URL estável e hash no índice e no comentário. |
| Futuras decisões em `docs/pr79/decisoes/` | Parecer do terceiro, CI, Windows e relatório operacional quando houver evidência. |

A branch documental fica separada da branch de código. No PR #79, o registro proposto aparece na conversa e aponta para os arquivos por permalink. Os arquivos documentais ficam em sua própria ref e a aba Files changed do PR #79 permanece vinculada ao diff de código existente. Não criar a branch remota, subir artefatos ou postar o comentário antes da autorização.
