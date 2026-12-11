# PR #79 — Terceira auditoria técnica

**Veredito: CHANGES REQUIRED**  
**independent: false**. O agente participou das duas rodadas de correções. Os novos ensaios foram executados sobre o código auditado, mas a revisão independente por terceiro continua pendente.

Commits examinados: original `31512af44156f9e8239b5028ec1e6aacaa2a3fb8`, primeira correção `b1a671321422efd9d446202171bf630f9656823f`, segunda correção `a612fe2fe700e71154cfba768b6967d5a2eec7f9`. HEAD confirmado em `codex/pr79-high-fixes`. Checkout limpo antes da auditoria. O diff dos commits não contém os arquivos editoriais DSS001 nem os originais Charon. O teste de escrita descrito abaixo usou uma referência sintética em diretório temporário.

## Resultado dos cinco grupos

| Grupo | Resultado | Evidência executada ou limitação |
|---|---|---|
| Tarifa Fish | PASS no cenário offline | Drama 3 dentro da janela aceitou a tarifa de tabela. No limite exclusivo de 01/01/2027 UTC, rejeitou a cotação. Versão anterior, fonte diferente e tarifa de S3 Pro aplicada a Drama 3 foram recusadas. A suíte cobre revalidação dentro da transação e persistência da cotação. |
| Procedência Fish/Chirp | PASS no escopo da biblioteca local | Sem pin externo, a captura foi recusada. Duas conexões aceitaram a reimportação idêntica. Mesmo ID com áudio diferente e mesmo SHA em outro ID foram recusados. Capturas distintas da mesma voz podem coexistir com evidências distintas. A confiança no pin é administrativa; a autenticidade no provedor segue NOT_RUN. |
| Contexto preparado | PARTIAL | Despacho de fixture chegou ao stub com ficha válida. Depois da revogação persistida, o mesmo contexto parou antes do stub. A suíte confirma o lock e a comparação de configuração, referência e revisão. A recuperação de fichas introduziu a regressão de integridade descrita adiante. |
| Benchmark | PARTIAL | NaN, infinitos, inteiro de 401 dígitos e negativo foram recusados; ausência permaneceu `null`. A suíte confirma continuidade após métrica inválida. Um erro SQLite no ledger de captura ainda encerra o relatório inteiro. |
| Reservas interrompidas | PARTIAL | O lock impediu recuperação enquanto o episódio estava bloqueado; o job não iniciado foi liberado. A reconciliação simultânea do mesmo comprovante ficou idempotente, o uso em outra tentativa foi recusado e o estado persistiu ao reabrir SQLite. Uma tentativa confirmada sem comprovante ainda pode ser replanejada com outro hash durante a recuperação. |

## Achados reproduzidos

### HIGH — Recuperação de fichas pode substituir originais Charon

- **Local:** `vbp/voices.py:238–268,291–297,909–924`. A recuperação aplica `assets` antes da leitura da ficha e sem validar a política do perfil. A lista aceita `referencia.wav` e `referencia.txt`. Ela é aplicada inclusive na entrada de `voice bind`.
- **Cenário:** em biblioteca temporária criei o perfil Charon com ficha mínima, um WAV sintético e um journal pendente de importação contendo os hashes correspondentes. O journal indicava a troca do WAV. Executei `bind_provider_voice(..., "m-documentario-charon", "gemini", voice_name="Charon")`, sem mexer em nenhum original.
- **Resultado:** o bind concluiu, consumiu o journal e substituiu a referência sintética. A proteção aplicada pela seleção Charon não interceptou a recuperação. O hash anterior verificou o ponto de partida, sem autorizar a escrita.
- **Risco residual:** uma pasta restaurada ou importada com journal não confiável pode perder o WAV ou a transcrição original antes de qualquer inspeção do Charon. O efeito requer acesso ao estado local da biblioteca e não depende de liberar transporte.
- **Correção recomendada:** negar publicação de assets no perfil Charon antes de qualquer escrita e validar a política do perfil na recuperação. Testar bind, inicialização e recuperação com journal pendente, sentinelas para WAV/TXT e verificação de hash antes/depois.

### HIGH — Recuperação permite nova reserva para cena já confirmada e sem comprovante

- **Local:** `vbp/state.py:284–308,343–374`; `vbp/media.py:528–539`. O planejamento bloqueia hash novo para `STARTED` sem comprovante. A recuperação trata também `COMMITTED` sem comprovante como pendente. O pipeline marca `COMMITTED` após o retorno do provedor e antes de concluir a publicação do artefato.
- **Cenário:** em SQLite temporário, reservei uma cena, avancei `RESERVED → STARTED → COMMITTED` e encerrei o ensaio sem finalizar a execução nem inserir comprovante. Reabri o banco e recuperei a execução. Em seguida planejei a mesma cena com o hash anterior e com outro hash, sem reconciliar.
- **Resultado:** a execução original ficou `RECOVERY_REQUIRED`. O pedido com o hash anterior retornou `BLOCKED`, mas o pedido com hash novo retornou `RESERVED`. O teto ainda considerou a estimativa anterior. Com comprovante posteriormente importado em paralelo, ambos os imports idênticos convergiram para uma única linha e a execução original avançou para `RECOVERED`.
- **Risco residual:** a janela entre confirmação do provedor e publicação do artefato pode permitir nova cobrança para a mesma cena antes da reconciliação. Nenhuma cobrança real foi produzida nesta execução offline.
- **Correção recomendada:** incluir a execução de origem na avaliação do bloqueio. Impedir replanejamento da cena enquanto a execução recuperada tiver job confirmado sem comprovante, sem bloquear revisões legítimas de cenas concluídas em execuções normais.

### MEDIUM — Falha no ledger de procedência interrompe o benchmark

- **Local:** `vbp/voice_capture.py:52–80`, `vbp/voice_benchmark.py:137–152`. A consulta ao ledger SQLite ocorre dentro da leitura da amostra. O isolamento por amostra não trata `sqlite3.Error`.
- **Cenário:** preparei duas capturas WAV sintéticas com metadados válidos. A primeira tinha pin externo válido e ledger sintético corrompido. A segunda era tecnicamente válida e tinha origem desconhecida, portanto não precisava consultar o ledger.
- **Resultado:** a primeira levantou `sqlite3.DatabaseError: file is not a database`. A segunda não foi processada, e o relatório agregado não foi escrito. O teste de métricas fora de faixa passou separadamente.
- **Risco residual:** uma falha de persistência na procedência elimina a comparação e as informações por amostra mesmo quando as outras entradas são processáveis.
- **Correção recomendada:** deixar a captura afetada como FAIL com diagnóstico seguro do ledger e prosseguir com as demais; isolar testes de SQLite corrompido e indisponível.

## Regressão e alcance das evidências

- **PASS** — 449 testes na primeira correção em 16,38 s e 480 no HEAD em 17,39 s. A coleta por ID confirmou **31 adições e zero remoções**. Rodei a base extraída com `git archive` e o head com `python -B -m pytest -o addopts='' -p no:cacheprovider -q`. O launcher seccomp negou `socket` e `connect`, com ambiente sem credenciais.
- **PASS** — build do wheel em diretório temporário com `pip wheel --no-index --no-deps --no-build-isolation` sob o mesmo bloqueio. O ZIP interno abriu e passou `ZipFile.testzip()`.
- **PASS** — `git diff --check 31512af..a612fe2`. O escopo Git preserva os arquivos editoriais e os originais que não integram esse delta. A preservação **em execução** teve FAIL no ensaio do journal Charon.
- **PARTIAL** — as migrações aditivas e as fichas antigas foram exercitadas na suíte. Fichas Fish/Chirp com apenas atestação local requerem reapresentação de evidência. Reservas legadas sem modelo persistido não podem ser reconciliadas pelo procedimento atual. SQLite reaberto e concorrência local foram exercitados; o ensaio não consiste em teste de desligamento físico nem validação de recuperação do filesystem Windows.

## Pendências externas

| Verificação | Resultado |
|---|---|
| CI do SHA corrigido | NOT_RUN nesta rodada offline |
| Windows nativo e originais fora do checkout | NOT_RUN |
| Capturas reais e autenticação da procedência pelo fornecedor | NOT_RUN |
| Faturas reais e reconciliação com o faturamento externo | NOT_RUN |
| Validação externa de licenciamento | NOT_RUN |
| Auditoria independente por terceiro | NOT_RUN |

## Conclusão

1. Os três HIGH originais tiveram suas reproduções específicas bloqueadas no fluxo offline revisado. O novo caminho de recuperação, contudo, quebra uma garantia de integridade que o Voice Lab precisa preservar.
2. Os cinco grupos da segunda auditoria não foram encerrados. Benchmark e reconciliação mantêm falhas reproduzíveis.
3. Existem riscos residuais de integridade de arquivos, continuação do benchmark e reenvio de uma cena com cobrança ainda não conciliada.
4. A escrita na referência Charon pela recuperação é regressão introduzida nesta rodada, apesar de a suíte passar.
5. O PR não está tecnicamente apto para homologação. Mantenha o transporte desabilitado e o PR sem merge até corrigir os achados e submeter o resultado a terceiro.
6. A liberação completa também depende de CI do SHA efetivamente entregue, Windows nativo, evidências reais de captura e fatura e validação externa de licenciamento.

Nenhum crédito, commit, push ou merge foi realizado. Este relatório é o único arquivo novo no checkout.
