# PR #79 — Quarta rodada de correções

Base `a612fe2fe700e71154cfba768b6967d5a2eec7f9`, branch local `codex/pr79-high-fixes`. **independent: false**. O [relatório da terceira auditoria](PR-79-THIRD-INDEPENDENT-AUDIT.md) foi preservado integralmente.

## Reprodução na base

Antes de alterar o código, rodei seis casos de regressão com fixtures temporárias e rede bloqueada. Os quatro casos Charon aceitaram a publicação de WAV ou TXT por journal importado, inclusive quando o destino canônico estava ausente. Uma cena já `COMMITTED` e ainda em reconciliação aceitou nova reserva quando seu hash mudou. Um ledger SQLite corrompido lançou `DatabaseError` e interrompeu o benchmark antes da segunda captura. **6 falharam na base**, reproduzindo os três achados. O log está em `/workspace/scratch/pr79-fourth-round/baseline.txt`.

## Correções

### HIGH-01 — Referência canônica Charon

A recuperação verifica o ID da ficha contra a pasta fixada e impede journals com anexos WAV/TXT de publicar na pasta Charon, inclusive com grafia alternativa do nome em filesystem insensível a maiúsculas. O journal recusa caminhos de referência alternativos. Quando a ficha contém um selo, a recuperação exige que os bytes locais correspondam ao SHA-256 canônico. Um conflito reporta a causa e conserva o journal para inspeção. A validação ocorre antes da primeira escrita. Journals compatíveis de metadados continuam recuperáveis e idempotentes, inclusive após um processo reiniciar entre a gravação do JSON e do YAML. Os anexos autorizados de outros perfis continuam sujeitos às precondições transacionais e à proteção da pasta fixada.

As fixtures cobrem WAV/TXT existentes e ausentes, ID indevido, nome alternativo de referência, inicialização, interrupção, reinício e replay. Nenhum original Charon ou ativo DSS001 foi usado nos testes ou modificado no delta.

### HIGH-02 — Operação financeira por episódio e cena

A identidade lógica para decidir reenvio é o par episódio/cena, independente do hash e do provedor. A transação do SQLite mantém tentativas iniciadas e compromissos de execuções interrompidas vinculados à operação original. Outro hash ou a importação posterior de comprovante não transformam a operação interrompida em nova reserva. Os comprovantes continuam associados ao par execução/cena, com deduplicação e preservação do orçamento acumulado.

Uma revisão de uma execução **normalmente concluída** continua possível quando a mídia comprova o artefato mais recente da cena pelo nome, digest e entrada do manifesto, e a nova geração passa pela autorização paga existente. Com o artefato ausente ou danificado, a mudança de hash sozinha é bloqueada. Em DRY_RUN, a comprovação permite estimar a revisão sem criar jobs. A decisão e a inserção da reserva permanecem dentro de `BEGIN IMMEDIATE`.

Os testes cobrem reabertura antes/depois da reconciliação, hash original e alterado, comprovantes repetidos e conflitantes, concorrência e dano ao artefato anterior. A suíte anterior continua testando o rollback da inserção de comprovante quando a transição de estado falha.

### MEDIUM — Isolamento do ledger de procedência

O Voice Lab verifica o SQLite existente em modo somente leitura antes de gravar a procedência. A checagem de integridade, a validação do schema e a eventual inserção são serializadas por um lock local. Corrupção e indisponibilidade aparecem como `CAPTURE_LEDGER` somente na captura afetada. O benchmark lista capturas processadas e rejeitadas e sinaliza `completion: PARTIAL` enquanto houver captura incompleta ou sem procedência verificada. O ledger original é preservado e o aplicativo não tenta repará-lo ou reconstruí-lo.

Os testes cobrem ledger íntegro, schema incompatível, arquivo completamente corrompido, página de índice corrompida, erro de leitura simulado, integridade dos bytes, reexecução e continuidade com uma segunda captura processável.

## Regressão dos cinco grupos anteriores

| Grupo | Resultado offline |
|---|---|
| Tarifa Fish | PASS — validação por modelo, vigência e fonte, inclusive na transação de reserva. A alteração no planejamento manteve o snapshot de cotação. |
| Procedência Fish/Chirp | PASS — evidência externa fixada, SHA e unicidade continuam exigidos. O novo lock protege a verificação e a escrita concorrentes; o teste com ledger íntegro preserva a importação idempotente. |
| Contexto preparado | PASS — revalidação por despacho e revogação permanecem cobertas. A recuperação Charon agora veta escrita no canônico antes que o contexto possa ser preparado. |
| Benchmark | PASS — tipos e limites anteriores ficam preservados. Corrupção deixa um erro por captura e o relatório agregado é emitido. |
| Reservas interrompidas | PASS — lock, orçamento, recuperação e comprovantes persistem. Cenas já comprometidas em execução interrompida permanecem bloqueadas, inclusive depois de reconciliadas. |

## Arquivos e validação

**PASS** — 498 testes em 17,86 s. A comparação de IDs confirmou 480 anteriores preservados, 18 novos e zero removidos. Build offline e integridade do wheel: **PASS**.

- Código — `vbp/voices.py`, `vbp/state.py`, `vbp/media.py`, `vbp/voice_capture.py` e `vbp/voice_benchmark.py`.
- Testes — `tests/test_pr79_fourth_round.py`.
- Documentação — HANDOFF, CHANGELOG, este relatório e inclusão no histórico da terceira auditoria existente, sem editar seu conteúdo.
- Suíte executada com `python -B -m pytest -o addopts='' -p no:cacheprovider -q`. O launcher seccomp negou `socket` e `connect`; os testes não receberam credenciais. IDs foram comparados com `--collect-only` do commit-base extraído via `git archive`.
- Build executado em cópia temporária com `pip wheel --no-build-isolation --no-deps --no-index` e `ZipFile.testzip()`. Integridade de escopo verificada com `git diff --check`.

## Limites e pendências

**NOT_RUN** — CI do SHA local, Windows nativo, capturas reais, faturas reais, licenciamento externo e auditoria independente por terceiro. Falhas de integridade no ledger exigem inspeção ou restauração manual de backup. Uma operação interrompida e já comprometida permanece indisponível para nova síntese automática, mesmo reconciliada. A conectividade real, as cobranças e o licenciamento não são demonstrados pela suíte offline. A entrega permanece local, sem push, merge, consumo de créditos ou homologação.
