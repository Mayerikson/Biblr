# PR #79 — Auditoria técnica do pacote c2e2bc1

**Recomendação: CHANGES REQUIRED.**  
**independent: false** — o agente participou da implementação e do empacotamento. A rodada atual foi somente de auditoria. A revisão por terceiro independente permanece NOT_RUN.

| Requisito | Resultado | Evidência |
|---|---|---|
| 1. Integridade e histórico Git | PASS | SHA-256 externo conferido (`9f78360834ff20439a3fe2f1ef329466ba25675ff31f90fcaca201ee29ad2ba3`); ZIP e 40 checksums internos íntegros. Bundle validado com head `c2e2bc1a819b4cb889fade1b8c5c1486d5b4c8d4` e pré-requisito `31512af`. O snapshot coincidiu byte a byte com `git archive` do commit. |
| 2. Os 580 resultados | PASS | Reexecutei a suíte extraída do pacote sob seccomp, sem credenciais, com `socket` e `connect` bloqueados. **580 passaram em 17,77 s**. Os IDs e estados coincidiram com o JUnit fornecido. |
| 3. Os 13 novos testes | PASS | Os 13 casos de `tests/test_pr79_ninth_round.py` aparecem individualmente no JUnit reproduzido. Cobrem concorrência, revogação, RIFF inválido, truncamento e resposta válida no teto. |
| 4. Instâncias simultâneas | PASS no simulador | Ensaio adicional com dois processos Linux sobre o mesmo SQLite, sincronizados antes do consumo, produziu `completed`, `duplicate blocked` e exatamente um `send`. `tests/synthetic_voice_gateway.py:51–66,109–129`. |
| 5. Revogação e idempotência persistente | PASS no simulador | Reexecutei os testes de head obsoleto, instância antiga, conclusão após revogação e consumo repetido. `tests/synthetic_voice_gateway.py:51–82,109–129` recarrega o estado sob transação compartilhada. |
| 6. Integridade estrutural WAV | FAIL | O truncamento original do bloco `data` é rejeitado. O ensaio adicional encontrou WAV aceito com contagem de quadros incompatível no chunk `fact`, conforme o achado abaixo. |
| 7. Teto de 30.000.000 bytes | PASS offline | WAV válido no teto passou; respostas acima do teto, cache e render foram recusados nos casos da suíte. `vbp/voice_authority.py:65–104`, `vbp/media.py:454,566,598–605,818`. |
| 8. Encerramento abrupto | PASS no simulador | O teste de três subprocessos foi reexecutado na suíte. Reinício não reenviou operações iniciadas/concluídas e preservou a revogação. Durabilidade em produção segue NOT_RUN. |
| 9. Regressões | PASS na suíte reproduzida | Os 580 resultados passaram. O achado estrutural é uma lacuna fora da cobertura, sem evidência de regressão dos casos anteriores. |
| 10. Preservação de Charon e DSS001 | PASS no escopo Git | O delta desde a base do PR não inclui os originais WAV/TXT do Charon nem arquivos editoriais DSS001. Checkout limpo. Verificação dos originais externos é NOT_RUN. |

## Achado — MEDIUM — Contagem de quadros contraditória no chunk fact passa pela validação

**Local:** `vbp/voice_authority.py:93–151`, `vbp/media.py:560–605`.

**Ensaio executado:** no código extraído, inseri um chunk `fact` de quatro bytes declarando 48.000 quadros num WAV PCM sintético cujo chunk `data` contém 24.000 quadros. Ajustei o tamanho RIFF para o comprimento real. Enviei o arquivo sem `Content-Length` com transporte simulado. O validador retornou 24.000 quadros a 24 kHz. O caminho de narração produziu e gravou um master local de um segundo acompanhado de sidecar.

**Causa:** o parser verifica os limites de chunks, `fmt`, `data` e `LIST`. Para `fact`, a consistência semântica da duração não é conferida. A tolerância do master é comparada somente aos quadros obtidos de `data`. Este cenário não declara mais bytes do que os recebidos no chunk `data`; é uma contradição entre metadados e PCM que não foi coberta pelo caso anterior de truncamento.

**Risco residual:** um container com duas durações declaradas pode ser aceito e seguir como artefato válido. O limite de tamanho e a rejeição de EOF que contradiga o comprimento RIFF permanecem efetivos.

**Critério para fechamento:** decidir explicitamente quais metadados de duração o pipeline aceita. Para `fact` suportado, validar formato e igualdade com os quadros PCM; alternativamente, recusar a variante fora do contrato. Acrescentar testes de tamanho inválido, contagem incompatível e controle válido. Confirmar ausência de master ou sidecar publicado para entrada rejeitada.

## Limitações e decisão

**NOT_RUN:** backend real, failover e autenticação distribuídos, CI do SHA candidato, Windows nativo, originais externos, faturamento e licenciamento reais, revisão por terceiro independente. O PASS offline de SQLite não comprova o comportamento de um serviço externo nem autoriza operação de produção.

O bloqueio original de WAV truncado e a correção de concorrência foram confirmados offline. **CHANGES REQUIRED** para fechar a lacuna de estrutura WAV e manter o gate até as validações externas e a revisão independente. Nenhum código foi modificado. Nenhum push, merge ou consumo de créditos ocorreu.
