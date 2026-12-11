# PR #79 — Auditoria técnica da sexta rodada

**Veredito: CHANGES REQUIRED.**  
**independent: false.** O agente participou da implementação anterior. Esta rodada foi somente de auditoria. A revisão por terceiro permanece pendente.

## Escopo e resultados

HEAD verificado em `codex/pr79-high-fixes`, commit `afbd9d6002feac73fd4881c6cb5e62b2fbab6ff6`. O checkout permaneceu limpo e `git diff --check 069e802..HEAD` passou. Reexecutei `python -B -m pytest -o addopts='' -p no:cacheprovider -q` sob seccomp, sem credenciais, com `socket` e `connect` bloqueados. **528 testes passaram em 17,88 s**. Os 14 novos foram examinados em `tests/test_pr79_sixth_round.py`. A suíte inclui as regressões anteriores de tarifa, integridade e autorização Charon, benchmark, reservas e reconciliação. Testes adicionais foram executados em diretórios temporários.

| Verificação | Resultado | Evidência |
|---|---|---|
| Fish/Chirp, rollback local simples e conjunto | PASS com autoridade sintética | `vbp/voice_capture.py:132–263`. Os casos parametrizados restauram SQLite, marcador ou ambos. Checkpoint antigo diverge do estado sintético atual. ID conflitante continua bloqueado. |
| Fish/Chirp, concorrência | PASS com autoridade sintética | `vbp/voice_authority.py:78–90`; teste concorrente coordena duas cópias locais a partir do mesmo head. Uma operação vence o CAS. |
| Charon, revogação anterior à preparação ou à revalidação | PASS com autoridade sintética | `vbp/voice_authority.py:92–113`, `vbp/voices.py:927–963`. Restaurar TOML ou o backup completo da ficha e configuração não remove a revogação sintética. Contexto anterior e novo ficam bloqueados quando consultam o head atual. |
| Autoridade indisponível ou resposta truncada | PASS offline | `vbp/voice_authority.py:54–75`. O resolver padrão não oferece fallback local. Timeout, regressão de sequência e prefixo sem o head correspondente foram recusados nas fixtures. |
| Autoridade real independente e garantias em produção | NOT_RUN | O contrato existe. Nenhum adapter ou backend operacional foi provisionado. Não há prova de persistência externa, identidade autenticada ou frescor em produção. |

## HIGH — Revogação pode ser confirmada antes do despacho e ainda assim alcançar o adapter

**Local:** `vbp/voices.py:927–963` e `vbp/voice_authority.py:92–113`.

**Ensaio próprio:** preparei Charon com uma aprovação sintética. Pausei a operação na saída da validação de texto, após a revalidação da autoridade, mas antes da primeira entrada em `_dispatch_voice`. Em outra thread confirmei a revogação no stream. Verifiquei que o stub ainda não havia recebido nenhuma chamada e liberei a execução. O stub foi chamado. Testei também que uma tentativa posterior foi bloqueada.

**Consequência:** o lock da ficha local não serializa decisões da autoridade com o início do despacho externo. A corrida acontece antes de entrar no adapter, distinta do cancelamento de uma chamada já entregue ao provedor. Não houve tráfego real.

**Condição:** definir o instante em que a revogação passa a valer sobre uma autorização em trânsito. Se a exigência for impedir o início após a confirmação de revogação, o backend precisa oferecer autorização de uso consumida atomicamente no ponto de envio, com controle equivalente no gateway de despacho. Adicionar um teste concorrente que estabeleça essa ordem. Uma nova leitura seguida de um envio separado ainda deixa uma janela.

## Condição de homologação — A integridade da cadeia não prova frescor

**Local:** `vbp/voice_authority.py:27–75,105–113`.

**Ensaio próprio:** conservei um snapshot de Charon anterior à revogação, com a cadeia completa e o head correspondente. Após registrar a revogação no backend sintético, fiz o cliente devolver esse snapshot coerente, porém antigo. A preparação aceitou a voz. Isso reproduz uma violação do contrato de leitura atual, não um rollback apenas dos arquivos locais.

**Consequência:** a resistência ao rollback depende de uma leitura autenticada do head atual e de impedir a restauração conjunta do domínio externo. Um digest prova encadeamento. Um prefixo antigo com seu próprio head continua sendo uma cadeia válida.

**Condição:** escolher e provisionar um domínio administrativo separado, com leitura autenticada atual, CAS linearizável, autorização por operação e um namespace fixado fora dos backups Biblr. Validar autorização do aprovador, restauração/failover do próprio backend, respostas cacheadas, concorrência entre clientes e indisponibilidade. O contrato é uma interface verificável por fixtures. A implementação real e essas garantias continuam NOT_RUN.

## MEDIUM — Marcador local corrompido exige quarentena antes da recuperação

**Local:** `vbp/voice_capture.py:83–94,132–187`.

**Ensaio próprio:** mantive o SQLite e o head sintético coerentes e corrompi somente os bytes do marcador JSON. `verify-restored` levantou `JSONDecodeError`. Renomeei o marcador temporário para preservá-lo e repeti a recuperação. A mesma base SQLite foi aceita.

**Consequência:** a operação é segura quanto à identidade, mas o procedimento documentado não cobre a recuperação de marcador presente e ilegível.

**Condição:** documentar a quarentena autorizada e exercitá-la no runbook ou oferecer um procedimento explícito que preserve o arquivo defeituoso e reconstrua a projeção apenas após conferir o head independente.

## Parecer

A sexta rodada demonstra a proteção contra restauração local quando a autoridade sintética entrega o estado atual. O backend real, sua autenticação e sua independência ainda não foram verificados. A corrida de revogação antes do despacho é reproduzível mesmo com uma autoridade sintética que obedece ao contrato. Recomendo manter o transporte bloqueado até fechar essa janela, provisionar e validar o backend e obter uma revisão por terceiro.

**NOT_RUN:** backend real e sua segurança operacional, CI do SHA local, Windows nativo, captura ou fatura real, licenciamento externo, build nesta rodada e revisão independente por terceiro. Nenhum crédito foi consumido. Não houve síntese, alteração de código, commit, push ou merge.
