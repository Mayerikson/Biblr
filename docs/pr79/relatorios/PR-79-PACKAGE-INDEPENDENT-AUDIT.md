# PR #79 — Auditoria do pacote 580396c

**Recomendação: CHANGES REQUIRED.**  
**independent: false** — o agente participou da implementação e da organização anterior do pacote. Os ensaios desta rodada foram executados a partir da cópia extraída, sem editar o código. Revisão independente por terceiro permanece NOT_RUN.

## Matriz de resultados

| Controle | Resultado | Evidência |
|---|---|---|
| Integridade do ZIP | PASS | SHA-256 `846e89ce4eb5945ffdb74d991619269348ab226dff5eb44b4ce2296b2bd6b395`. Todos os checksums internos foram conferidos. |
| Correspondência com o commit | PASS | `git bundle verify` passou; o head é `580396c1e7213989d1daac46ddb941823876373e`, com pré-requisito `31512af`. Um novo `git archive` do SHA coincidiu byte a byte com o tar.gz do pacote. |
| Emissão, escopo e consumo | PASS no simulador de instância única | Suíte cobre voz, modelo, finalidade, referência, texto e revisor incompatíveis, pin divergente, expiração, revogação, indisponibilidade e ticket consumido. `vbp/voice_authority.py:99–145`, `tests/synthetic_voice_gateway.py:73–126`. |
| Revogação e rollback | PASS nos cenários locais da suíte; FAIL com instâncias persistentes sobrepostas | Backup local antigo é recusado com autoridade sintética atual. Uma segunda instância já aberta conseguiu enviar após revogação e sobrescrever a trilha. Veja achado 1. |
| Limite de 30.000.000 bytes | PASS offline | Casos no limite, acima dele, comprimento declarado incorreto, streaming, cache, render e limpeza passaram. `vbp/voice_authority.py:65–94`. |
| Integridade em streaming | FAIL | Um WAV incompleto sem `Content-Length` passou pelo fluxo e publicou master parcial local. Veja achado 2. |
| Reinício abrupto sequencial | PASS no simulador | Três processos separados abriram a mesma base. A suite verifica tickets pendentes, operações STARTED/COMPLETED e revogação persistida. `tests/test_pr79_eighth_round.py:163–221`. |
| Prevenção de reenvio | PASS em reinício sequencial e instância única; FAIL no teste entre instâncias persistentes | O mesmo ticket foi consumido por duas instâncias abertas antes da primeira confirmação. |
| Charon e DSS001 | PASS quanto ao escopo Git e regressões locais | Nenhum WAV/TXT original Charon ou arquivo editorial DSS001 consta no delta desde `31512af`. Arquivos externos originais não foram abertos. |
| Suíte | PASS, com lacunas | **567 passaram em 17,76 s**, sem rede, a partir do pacote. O JUnit registra resultados individuais. Os testes de concorrência em instância única e reinício sequencial não cobrem o caso sobreposto; os de streaming não cobrem truncamento estrutural de WAV. |

## 1. HIGH para homologação — Revogação e idempotência não sobrevivem a instâncias sobrepostas no simulador persistente

**Local:** `tests/synthetic_voice_gateway.py:20–52,61–70,100–126`.

**Ensaio executado:** um gateway de fixture emitiu tickets e persistiu o estado no SQLite. Abri duas novas instâncias sobre o mesmo arquivo antes de qualquer consumo. A primeira e depois a segunda usaram o mesmo ticket e ID. Ambas chamaram o transporte. Em seguida uma instância atual gravou revogação para um ticket ainda pendente; a instância antiga aceitou o ticket e enviou. Reabrir o SQLite mostrou que a última gravação havia sobrescrito o evento de revogação.

**Causa:** cada instância carrega um snapshot na inicialização e usa lock em memória. A persistência substitui a linha inteira sem comparar a revisão gravada. O teste de reinício original encerra uma instância antes de abrir a próxima. O backend real permanece inexistente neste pacote; o resultado não demonstra um envio real nem defeito de uma implementação externa.

**Critério para fechamento:** exercitar sobreposição de processos, leitura atual, CAS e transação única para consumo, revogação e registro de STARTED. Exigir um único envio e trilha preservada após corrida, failover ou reinício, antes de aceitar a evidência de recuperação do backend real.

## 2. MEDIUM — WAV truncado sem comprimento de transporte pode virar master publicado

**Local:** `vbp/voice_authority.py:65–94`, `vbp/voices.py:482–489`, `vbp/media.py:579–617`.

**Ensaio executado:** criei WAV PCM sintético mono 24 kHz com um segundo de quadros, mas RIFF e chunk de dados declarando dois segundos. O transporte sintético entregou o arquivo como `AudioStream` sem `Content-Length`, terminando em EOF. O cliente aceitou os bytes, a validação leu 48.000 quadros declarados com apenas 24.000 presentes, e o FFmpeg produziu master de 1 s. O caminho normal de narração gravou o master e o sidecar em diretório temporário de teste.

**Causa:** o verificador de stream conta bytes e sinaliza falhas de leitura. Sem comprimento declarado, EOF conclui o recebimento. A validação WAV verifica metadados, mas não confronta o fim do conteúdo com o comprimento do container. O limite superior continuou efetivo.

**Critério para fechamento:** validar a integridade estrutural do WAV antes do processamento, comparando frames ou tamanhos de chunks com os bytes recebidos. Acrescentar casos de EOF silencioso, RIFF malformado e PCM de tamanho fracionário, com verificação de que nenhum artefato parcial é publicado. Preservar o tratamento financeiro de operações já iniciadas.

## Pendências e decisão

**NOT_RUN:** backend e gateway reais, garantias de autenticação e linearização distribuída, CI do SHA candidato, Windows nativo, originais externos Charon/DSS001, capturas e faturas reais, licenciamento externo e revisão por terceiro independente. Os testes foram executados com `socket` e `connect` negados por seccomp, sem credenciais. Nenhum push, merge, consumo de créditos ou alteração do checkout ocorreu.

**CHANGES REQUIRED.** Manter o gate do PR fechado, corrigir a integridade do áudio e exigir evidência de revogação e idempotência em instâncias sobrepostas no backend real. A aprovação offline não cobre esses cenários.
