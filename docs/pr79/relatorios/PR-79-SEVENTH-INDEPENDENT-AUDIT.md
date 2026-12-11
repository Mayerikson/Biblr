# PR #79 — Auditoria técnica da sétima rodada

**Veredito: CHANGES REQUIRED para homologação.** A correção da corrida passou com o gateway sintético. A validação do escopo pelo gateway está incompleta nas fixtures, e o novo caminho de resposta tem uma regressão no limite de tamanho de áudio.

**independent: false** — o agente participou da implementação anterior. Esta rodada foi exclusivamente de auditoria. A revisão por terceiro permanece pendente.

## Escopo e ambiente

HEAD `21c94046d879aa6dcc737c3ea23d6a3e5e5458fd`, branch `codex/pr79-high-fixes`. Checkout limpo antes e depois. `git diff --check afbd9d6..HEAD` passou. Nenhum WAV/TXT Charon original nem arquivo DSS001 aparece no delta desde `31512af`. Os originais externos não foram inspecionados. Nenhum código foi modificado.

Rodei `python -B -m pytest -o addopts='' -p no:cacheprovider -q` sob seccomp, sem credenciais e com `socket` e `connect` bloqueados. **545 testes passaram em 17,06 s**. A comparação por ID com a base extraída via `git archive` confirmou **528 anteriores preservados, 17 adições e zero remoções**. Os 17 casos também passaram em execução focada.

## Testes exigidos

| Caso | Resultado em ambiente sintético | Evidência |
|---|---|---|
| Revogação confirmada antes do início | PASS | `tests/test_pr79_seventh_round.py:31–51` reproduz a pausa da corrida original. Revogação confirmada, zero chamadas simuladas. |
| Início anterior à revogação | PASS | `tests/test_pr79_seventh_round.py:89–113` observa STARTED, revoga, deixa concluir aquele envio e bloqueia a próxima tentativa. |
| Concorrência revogação/início | PASS | Os ensaios usam barreiras para impor as duas ordens. `tests/conftest.py:88–126` usa o mesmo lock para append da revogação e consumo do ticket. |
| Ticket emitido antes da revogação | PASS | `tests/test_pr79_seventh_round.py:66–86`. A emissão pendente não iniciou envio e a revogação venceu no consumo. |
| Resposta incerta | PASS | `vbp/voice_authority.py:164–186` e testes de falha na emissão e após STARTED. A integração de mídia deixou o job STARTED após timeout de transporte; recusa definitiva deixou RELEASED. |
| Reenvio após resposta incerta | PASS no cliente e fixture | A reinicialização de contexto manteve o ID da operação; o gateway sintético já o tinha reivindicado e não voltou a chamar o transporte. |
| Reinicialização durante operação | PARTIAL | A suíte reconstrói o contexto do cliente e conserva a mesma instância de autoridade em memória. Reinicialização do backend, perda da resposta e recuperação a partir de dados duráveis seguem sem validação operacional. |
| Duas tentativas concorrentes | PASS | Duas submissões da mesma operação e mesmo ticket produziram uma única chamada simulada. |
| Ticket expirado ou reutilizado | PASS | Expiração recusada no gateway; reúso da mesma operação não enviou pela segunda vez. O teste de mutação de escopo usa um ticket **já emitido**. |
| Autoridade indisponível | PASS offline | O resolver padrão recusa, timeout na emissão não chama o método de despacho e o cliente Charon não tem fallback para `_dispatch_voice` (`vbp/voices.py:955–986`). |

Fish/Chirp, rollback do ledger, gates Charon, orçamento, reservas, benchmark e recuperação SQLite passaram nas regressões Linux. O resultado local não testa a indelebilidade do histórico, autenticação ou cobrança externa.

## Achados e condições

### HIGH para homologação — A fixture verifica o vínculo do ticket, mas não o escopo da aprovação ao emiti-lo

**Local:** `tests/conftest.py:94–126`, `tests/test_pr79_seventh_round.py:124–131`, `vbp/voice_authority.py:88–98,164–186` e `vbp/voices.py:949–975`.

**Ensaio:** usei um pin ativo de fixture para pedir **um novo ticket** diretamente ao gateway sintético, com voz Kore, modelo diferente, finalidade benchmark e texto fora do conjunto aprovado. O gateway emitiu o ticket para esse pedido e chamou o transporte simulado quando apresentei o mesmo pedido. Pela entrada normal do pipeline, o texto não autorizado foi bloqueado.

**Consequência:** os testes atuais demonstram resistência à alteração de um ticket emitido e à revogação concorrente. Eles não demonstram que o gateway derive o escopo do documento aprovado em vez de aceitar o escopo solicitado na emissão. O protocolo exige essa defesa no gateway. O ensaio não reproduz evasão do gate local, acesso ao backend real ou envio a um provedor.

**Condição:** validar por contrato o pin, o ator e o conteúdo do registro aprovado na emissão e no início. Incluir pedidos iniciais inválidos e teste de isolamento entre sujeitos no backend provisionado. Autenticação do aprovador e integridade/frescor da fonte continuam NOT_RUN.

### MEDIUM — A resposta do gateway pode exceder o limite de áudio do caminho anterior

**Local:** `vbp/voice_authority.py:177–186`, `vbp/voices.py:373–381` e consumo em `vbp/media.py:559–575`.

**Ensaio:** o gateway de fixture devolveu 30.000.001 bytes com MIME `audio/pcm`. O adaptador aceitou o retorno. O caminho HTTP anterior tinha limite de 30.000.000 bytes. O novo verificador confere tipo, vazio e MIME, sem limite superior.

**Consequência:** um resultado fora do limite segue para o caminho de processamento e pode aumentar uso de memória e disco. A fixture não gerou áudio real.

**Condição:** impor limite durante o recebimento no backend e no cliente, acrescentar testes no limite e acima dele e preservar o estado financeiro incerto se a solicitação já tiver iniciado.

### Condição operacional — Falta validar a resolução de operação incerta após reinício do gateway

**Local:** `vbp/voice_authority.py:83–104,164–186`, `vbp/media.py:542–559`, `vbp/state.py:386–425`.

**Evidência:** o cliente envia ID estável por episódio, cena e hash e conserva a reserva se o resultado de despacho for incerto. O protocolo oferece emissão e despacho. A persistência da operação, a consulta posterior de estado e o comprovante do provedor ainda dependem do adapter futuro. O teste de reinício recria o contexto cliente; o registro do gateway fica na mesma instância sintética.

**Condição:** documentar e exercitar consulta autenticada do estado por ID, deduplicação persistente, recuperação após falha antes/depois de STARTED e correlação com comprovante. O gateway precisa distinguir recusa definitivamente anterior ao início de resultado desconhecido. Uma nova tentativa não deve ser usada para descobrir se houve cobrança.

## Pendências e parecer

**NOT_RUN:** adapter/backend reais, segurança e consistência em produção, recuperação durável do gateway, CI do SHA local, Windows nativo, captura/fatura real, licenciamento externo, build nesta rodada e auditoria independente por terceiro. O contrato de atomicidade e a precedência entre revogação e início foram demonstrados apenas com gateway sintético.

Manter transporte bloqueado até fechar as lacunas de escopo, limite e operação, e validar o backend real com terceiro. Nenhum código do checkout foi alterado. Nenhum commit, push, merge, crédito ou síntese real ocorreu.
