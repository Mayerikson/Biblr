# Evolução do PR #79

Lista completa com SHAs em [commits.txt](evidencias/commits.txt). Os relatórios preservam a sequência de achados e respostas, inclusive reprovações intermediárias.

| Commit | Evolução |
| --- | --- |
| `946bdfa` / `31512af` | Integração multiprovedor e orientações offline. `31512af` era o head público observado. |
| `b1a6713` | Tarifa Fish, identidade de voz e vínculos de evidência. |
| `a612fe2` | Revalidação de autorização, evidências e recuperação financeira. |
| `0020001` | Recuperação Charon e isolamento de falhas do ledger. |
| `069e802` | Autoridade de captura e aprovação separada para Charon. |
| `afbd9d6` | Contrato de autoridade monotônica fora do domínio de backup local. |
| `21c9404` | Ordenação entre revogação e início do despacho pelo gateway. |
| `580396c` | Escopo do ticket, limite de 30.000.000 bytes e recuperação do gateway sintético. A auditoria do pacote identificou concorrência entre instâncias e WAV truncado aceito. |
| `c2e2bc1` | Serialização compartilhada, revalidação da revogação, idempotência persistente e rejeição de truncamento. A auditoria identificou divergência do chunk fact. |
| `8dfcdc1` | Validação do fact contra quadros PCM reais e rejeição antes de master e sidecar. Parecer APPROVE offline com `independent: false`. |

| Marco | Resultado offline | Evidência |
| --- | --- | --- |
| `580396c` | 567 testes, 22 novos frente aos 545 anteriores. | [Log da suíte](evidencias/567/suite.txt) e IDs adicionados/removidos. |
| `c2e2bc1` | 580 testes, 13 novos. | [JUnit](evidencias/580/suite.xml) e [auditoria da nona rodada](relatorios/PR-79-NINTH-INDEPENDENT-AUDIT.md). |
| `8dfcdc1` | 586 testes na reexecução, 6 novos e zero removidos frente aos 580. 19 focados. | [JUnit](evidencias/586/suite.xml), [focados](evidencias/586/focados.log) e [parecer offline](relatorios/PR-79-8DFCDC1-OFFLINE-REVIEW.md). |

Os resultados distribuídos referem-se ao simulador executado offline. Revisão independente do candidato, CI no SHA congelado, Windows nativo e homologação operacional permanecem pendentes.
