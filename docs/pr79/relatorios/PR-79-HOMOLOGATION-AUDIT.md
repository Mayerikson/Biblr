# PR #79 — Auditoria técnica de homologação

**Veredito: CHANGES REQUIRED.**  
**independent: false** — o agente participou da implementação. Esta rodada foi exclusivamente de revisão e ensaios. A revisão por terceiro permanece pendente.

HEAD confirmado em `codex/pr79-high-fixes`, commit `069e802f915a1f89d579cc1b7b34e53be5e0ed64`. Checkout limpo e `git diff --check 0020001..HEAD` sem diagnóstico. Nenhum original Charon ou arquivo DSS001 consta no delta desde `31512af`. Os originais externos não foram verificados. Os relatórios da quinta rodada e da auditoria anterior identificavam a necessidade de preservar a autoridade separadamente. A revisão a seguir confirmou o efeito operacional dessa condição.

## Escopo e resultados

| Controle | Resultado | Evidência |
|---|---|---|
| HIGH original de tarifa e grupo Fish | PASS offline | `vbp/voices.py:890–922`, `vbp/state.py:273–285`. A suíte repetida cobre fonte, versão, modelo, vigência, piso e revalidação da cotação na transação. |
| HIGH original de procedência e grupo de identidade Fish/Chirp | PARTIAL | `vbp/voice_capture.py:155–199`. Os hashes ligam registros e áudio às evidências fixadas pelo responsável. Com o histórico atual, colisões são recusadas. A perda isolada do SQLite bloqueia, assim como corrupção ou histórico divergente. A restauração de ambos os arquivos antigos foi aceita, conforme o achado A. |
| HIGH original legado e grupo de contexto | PASS no fluxo testado | `vbp/voices.py:749–840,925–963`. A suíte cobre comparação de identidade, referência, ficha e configuração, mudança de voz/modelo e revogação após preparo. O contexto anterior também falhou no ensaio de rollback do TOML. |
| Grupo de métricas e isolamento do ledger | PASS offline | `vbp/voice_benchmark.py:30–36,137–161`. A suíte cobre métricas fora de faixa, NaN, Infinity, erro SQLite e emissão de relatório parcial, sem reparar o ledger corrompido. |
| Grupo de recuperação financeira e correção de reserva duplicada | PASS offline | `vbp/state.py:273–425`. Ensaio novo levou um job até `COMMITTED`, reabriu a base e recuperou a execução. Um hash novo ficou bloqueado antes e depois da conciliação. A reimportação idêntica foi idempotente. A suíte também cobre interrupção, concorrência, conflito de recibos, rollback da transação e orçamento. |
| Correções de journal Charon | PASS para anexos e promoção por journal | `vbp/voices.py:241–287,640–687,947–963`. Os testes rejeitam anexos canônicos e promoção de direitos com ou sem aprovação declarada no journal. A autorização externa ao journal é exigida e limita voz, modelo, referência, finalidade e texto. A revogação funciona enquanto a configuração ativa representa o estado atual. O achado B demonstra o que ocorre se essa configuração for restaurada para uma versão anterior. |

Os três achados da terceira auditoria e suas correções da quarta rodada passaram nos cenários offline originais. Os dois achados da quinta rodada foram mitigados contra perda isolada do banco e promoção por journal, mas os controles ainda dependem da atualidade dos arquivos de autoridade. Hashes verificam correspondência de bytes. A autenticidade da evidência externa e a identidade do aprovador dependem do processo operacional.

## Achado A — HIGH — Restauração conjunta reverte a autoridade Fish/Chirp

- **Local:** `vbp/voice_capture.py:83–104,106–150,179–200`. A autoridade é `.capture-ledger-authority.json` na raiz da biblioteca. O SQLite fica em `capture-evidence/capture-ledger.sqlite3`. São arquivos distintos, dentro da mesma árvore copiável.
- **Ensaio:** com pins sintéticos, registrei uma captura inicial e salvei o par SQLite/autoridade. Depois registrei um segundo ID. Um terceiro registro, com o mesmo segundo ID e outro áudio, foi recusado no estado atual. Restaurar apenas o SQLite antigo resultou em divergência e bloqueio. Restaurar também a autoridade antiga, sem alterar os pins disponíveis, fez `verify-restored` devolver PASS. O registro conflitante então recebeu `verified_external`.
- **Risco:** a trilha local registra a restauração contra o digest apresentado, mas não demonstra que ele representa a versão mais recente. Um backup conjunto pode apagar histórico e checkpoint de recuperação. O caso exige uma restauração incompleta no tempo e dois registros sintéticos previamente fixados; não demonstra capacidade de produzir os pins sem acesso ao processo de confiança.
- **Condição proposta:** vincular a validação de restauração a um checkpoint monotônico protegido fora do conjunto restaurável, ou exigir conferência operacional mandatória contra fonte independente e recente. Verificar rollback conjunto, perda total, recuperação e conflito após reinício.

## Achado B — HIGH — Restaurar TOML antigo pode reativar autorização Charon revogada

- **Local:** `vbp/voices.py:166–174,640–687,925–963`. O estado ativo vem do pin no TOML. O contexto inclui a revisão do arquivo, mas a emissão de um contexto novo não consulta um histórico de revogações posterior ao documento restaurado.
- **Ensaio:** preparei uma voz sintética com aprovação fixada e anotei o conteúdo do TOML. Troquei o status para `revoked` e a preparação foi bloqueada. Restaurei o TOML aprovado anterior. O contexto antigo continuou bloqueado. Um novo contexto aceitou o mesmo texto e chegou ao stub de despacho.
- **Risco:** restaurar configuração antiga enquanto o registro histórico ainda está disponível reativa uma autorização revogada no plano local. O ensaio usou somente um substituto de despacho; não houve síntese. A revogação local e a resistência a journals permanecem efetivas fora desse cenário.
- **Condição proposta:** registrar revogação em uma autoridade que sobreviva à restauração do TOML e consultar esse estado na preparação e no despacho. Testar revogação, restauração, reinício e reemissão de contexto.

## Verificação executada e pendências

**514 testes passaram em 17,11 s**, com `python -B -m pytest -o addopts='' -p no:cacheprovider -q`, sem credenciais e com seccomp negando `socket` e `connect`. Os três ensaios adicionais foram executados em diretórios temporários, sem editar código. Não consultei o GitHub porque esta rodada foi offline.

**NOT_RUN:** CI do commit final, Windows nativo, capturas reais, faturas reais, licenciamento externo, build nesta rodada e revisão por terceiro independente. Nenhum crédito foi consumido. Nenhum arquivo do checkout foi alterado.

A pergunta final é se o PR está pronto para homologação. **Ainda não.** A recuperação offline funciona diante das falhas isoladas testadas. A restauração conjunta do histórico de procedência e a restauração do TOML de autorização ainda permitem regressão de estado verificável.
