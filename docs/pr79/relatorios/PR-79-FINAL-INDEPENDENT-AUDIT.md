# PR #79 — Auditoria técnica final

**Veredito: CHANGES REQUIRED. O PR #79 ainda não está pronto para homologação.**

**independent: false.** O agente participou da implementação. Os ensaios foram novos e repetidos no SHA solicitado. A validação por terceiro independente permanece pendente.

## Escopo e validação local

O HEAD limpo em `codex/pr79-high-fixes` era `00200016769c346305b6add26970a2c2efde4ac4`. A revisão confrontou o delta desde `31512af`, os relatórios das rodadas e os pontos de entrada de recuperação, despacho, reserva e benchmark. A primeira auditoria e a segunda revisão estavam em cópias externas ao checkout. O delta não lista arquivos editoriais DSS001 nem os originais Charon. A validação física desses originais, fora do ambiente, é NOT_RUN. Os ensaios usaram somente cópias sintéticas em diretórios temporários.

**498 testes passaram em 17,44 s**, com `python -B -m pytest -o addopts='' -p no:cacheprovider -q` sob o launcher seccomp que negou `socket` e `connect`. A revisão concentrou a análise de cobertura nos casos que exercitam contratos e efeitos persistentes. A suíte verifica replay de metadados e rejeição de anexos Charon, mas não testa promoção de direitos por journal importado. Verifica idempotência com ledger íntegro e isolamento de corrupção, mas não perda do ledger. Os dois casos abaixo foram executados à parte. `git diff --check` do último delta passou com a exclusão do relatório histórico, que contém uma quebra Markdown intencional.

## Matriz das rodadas

| Controle | Resultado | Evidência |
|---|---|---|
| HIGH original 01 e grupo de tarifa Fish | PASS offline | `vbp/voices.py:831–863`, `vbp/media.py:473–486`, `vbp/state.py:283–285`. A cotação exige modelo, janela, fonte e versão reconhecidos. A reserva revalida a cotação na transação. Os testes cobrem tarifa vencida, versão antiga, piso abaixo da tabela e mudança durante o planejamento. |
| HIGH original 02 e grupo de procedência Fish/Chirp | PARTIAL | `vbp/voice_capture.py:66–104`, `vbp/state.py:340–352`. Pin externo e SHA são exigidos. Confirmação idêntica é idempotente e colisão é recusada com ledger presente. O ensaio A comprovou perda silenciosa da unicidade após restauração incompleta. |
| HIGH original 03 e grupo de contexto legado | PASS no fluxo normal | `vbp/voices.py:694–785,866–900`. A ficha, identidade, direitos, hash e configuração são comparados sob lock antes do despacho. A regressão cobre contexto válido e revogações ou alterações posteriores. A confiança na origem das mudanças da ficha permanece sujeita ao achado B. |
| Grupo de métricas do benchmark | PASS offline | `vbp/voice_benchmark.py:30–36,137–161`. A suíte verifica rejeição de NaN, Infinity, inteiros fora da faixa e continuidade após falha de uma amostra. |
| Grupo de recuperação de reservas | PASS offline | `vbp/state.py:273–334,353–425`. A suíte cobre lock, reinício, tentativa incerta, concorrência, idempotência e rollback do comprovante em caso de falha na transição. |
| Terceira auditoria e quarta rodada — integridade do WAV/TXT Charon | PASS quanto aos bytes; PARTIAL quanto à governança | `vbp/voices.py:238–285,918–944`. O veto a anexos canônicos é aplicado antes da escrita e o replay parcial de metadados continua funcional. O ensaio B preservou o WAV e constatou elevação indevida de autorização por metadados. |
| Terceira auditoria e quarta rodada — reserva duplicada de cena comprometida | PASS offline | `vbp/state.py:284–318`, `vbp/media.py:424–443`. O caso `COMMITTED` em execução interrompida permanece bloqueado com hash novo, inclusive após reconciliação. Revisões de execução que terminou normalmente exigem prova do artefato anterior. |
| Terceira auditoria e quarta rodada — isolamento de corrupção SQLite | PASS offline no cenário original | `vbp/voice_capture.py:58–63,93–104`, `vbp/voice_benchmark.py:137–161`. Ledger corrompido, schema incompatível e erro de leitura produziram falha por captura. A suíte confirma continuidade e relatório parcial sem escrita no banco corrompido. Isso não cobre ledger ausente. |

## Achado A — HIGH — Unicidade da captura pode ser perdida após restauração incompleta

- **Local:** `vbp/voice_capture.py:93–103` cria o estado quando o ledger está ausente. `vbp/state.py:340–352` aplica unicidade apenas ao conteúdo do banco aberto.
- **Ensaio executado:** biblioteca temporária com dois registros externos sintéticos fixados para o mesmo ID e hashes de áudio diferentes. Importei o primeiro. O segundo foi recusado enquanto o ledger existia. Renomeei o SQLite para preservar a cópia e simular uma restauração sem o ledger, mantendo os mesmos pins. Reimportei o segundo.
- **Resultado:** o aplicativo criou outro SQLite e aceitou o segundo áudio como `verified_external`. A captura já registrada no primeiro banco não foi considerada. O uso de dois pins sintéticos testa a proteção contra registros conflitantes; não demonstra que um importador sem acesso administrativo consiga criar um pin real.
- **Consequência:** uma cópia incompleta da biblioteca pode perder a trilha de unicidade e voltar a aceitar uma associação conflitante. A aplicação não diferencia ausência de banco previamente utilizado de primeira instalação.
- **Correção recomendada:** exigir inicialização explícita ou marcador persistente independente do SQLite. Quando o ledger faltar depois de provisionado, bloquear a verificação até restaurar e validar o banco. Testar cópia parcial e conflitos após reinício.

## Achado B — HIGH — Journal importado pode promover direitos Charon

- **Local:** `vbp/voices.py:238–285` compara o estado anterior e a referência, mas grava o JSON e YAML do journal sem autenticar a alteração de direitos. `vbp/voices.py:918–944` recupera o journal antes de tratar o bind e só invalida direitos se o vínculo mudar. `vbp/voices.py:621–630,694–742` usa os direitos persistidos como gate.
- **Ensaio executado:** biblioteca temporária com WAV PCM sintético e digest correspondente fixado em memória. A ficha tinha voz Charon e auditoria de fixture, com direitos pendentes. A preparação falhou por direitos ausentes. Coloquei um journal de metadados que mantinha o hash e a voz e declarava direitos confirmados, com revisor e evidência de fixture. O bind para a mesma voz recuperou o journal. Repeti a preparação.
- **Resultado:** a preparação passou com Charon e o digest do WAV permaneceu idêntico. Nenhuma síntese foi chamada. A consequência depende de aceitar um journal importado ou restaurado como entrada.
- **Consequência:** as precondições transacionais comprovam sobre qual versão o journal opera. Elas não comprovam autorização humana para conceder direitos. O bloqueio de transporte impede gasto agora, mas o gate de preparação aceitou a elevação.
- **Correção recomendada:** impedir recuperação de journals importados de promover direitos, aceite ou aprovação. Separar o journal local confiável da importação, exigir revisão humana de alterações privilegiadas e testar essa fronteira com a referência canônica íntegra.

## Validações externas

| Validação | Resultado |
|---|---|
| CI do commit `0020001` | NOT_RUN — auditoria offline |
| Windows nativo | NOT_RUN |
| Capturas reais Fish/Chirp | NOT_RUN |
| Faturas e reconciliação com provedor | NOT_RUN |
| Licenciamento externo | NOT_RUN |
| Auditoria por terceiro independente | NOT_RUN |

O build não foi reexecutado nesta rodada. Não houve crédito consumido, síntese, commit, push ou merge. O relatório foi salvo fora do checkout para preservar os arquivos do repositório.
