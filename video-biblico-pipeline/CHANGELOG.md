## 2027-01-01 — MVP11: channel calendar

- Added `scripts/calendario.py`, `config/calendario.toml` and `medir-procura.yml`: thirteen planned weeks, deadline moments first, then seasonal and steady questions, plus a two-topic reserve. The daily topic page reads the same queue. Plans only; no production or publishing.

## 2027-01-01 — MVP11: the system also suggests channels

- Added `scripts/sugerir_canal.py`, `config/canais_ideias.toml` and `sugerir-canal.yml`: once a month, shows widely viewed videos from small channels for each channel idea, in three languages, as raw official numbers outside the score. Each market (Brazil, United States, Spain and Argentina) gets its own table: ten years of Wikipedia visits by language, with steady, seasonal and one-off demand told apart, plus Google Trends by country, with proposed weights. It opens no channel.

## 2027-01-01 — MVP11: one daily page, hot topic first

- Added `scripts/tema_da_semana.py`, `config/epocas.toml` and `tema-da-semana.yml`: FAZER, TESTAR and RESERVA. Trending topics that fit the channel come first, then seasonal moments, then Radar 2 ideas. Shows widely viewed videos from small channels in three languages, as raw official API numbers that never change the order. Hot mode is now on for Turma do Polvo.

## 2027-01-01 — MVP13: the same Approve schedules the Instagram Reel

- Added `vbp/divulgar.py`: after a correct YouTube upload, schedules `reel.mp4` and `reel.txt` in Buffer 15 minutes after the video. Optional key `BUFFER_CHAVE`; no immediate posting, edit or delete; one attempt per video. Tested with a fake Buffer only.

## 2027-01-01 — MVP12: posting time follows a study of similar children's channels

- Added `config/horarios.toml`: days and hours per channel and video length. The package uses it; channels without a study keep the general table. The weekly similar-channels page now shows when each channel posts and flags the rule for review when it no longer matches.

## 2027-01-01 — MVP11: similar channels, every Sunday

- Added `scripts/comparar_canais.py`, `config/canais-parecidos.toml` and `canais-parecidos.yml`: most and least viewed videos inside each listed channel, read from the official API. No score, no ranking across channels, no stored figures in Git.

## 2027-01-01 — MVP13: captions uploaded with the video, when the key allows it (in review)

- `vbp/envio.py` now accepts a second permission set and uploads the package captions after the video. With today's key nothing changes. No edit or delete call exists; tests enforce it. The connection guide was rewritten for the External app, and number reading gets a schedule in AVP.

## 2027-01-01 — MVP11 hot mode, switched off per channel (in review)

- Added `scripts/radar_quente.py`, `config/quente.toml`, channel profiles in `config/quente/` and the manual `quente.yml`: suggests up to five rising topics or judges a typed one, with an estimated 0–100 score shown in four parts. Missing data reads "não sei", never zero. No AI, no YouTube data, no schedule; Radar 2 is untouched.

## 2027-01-01 — MVP13 task 4: approved package to scheduled private upload, switched off (in review)

- Added `scripts/automatico.py`, `vbp/envio.py` and `enviar-video.yml`: rebuilds the package from the private repository after the Founder's Approve, compares it with the page that was reviewed, and uploads it private and scheduled. Duplicate marks are written before the upload; an interrupted upload is never retried.
- Added `scripts/numeros.py`: read-only channel numbers, kept in a draft of the private repository.

## 2027-01-01 — MVP12 task 5: posting folder without AI (in review)

- Added `scripts/postar.py` and `vbp/postagem.py`: one `video.json` per video, enlarged eyes and arms for the Founder to judge, score floor of 4, and a POSTAR folder created only after APROVO and never over an existing one. Covers are ordered by what the code can measure; already posted videos raise a warning.
- Added `postar-windows/`, `scripts/montar_zip_postar.py` and the `pacote.yml` Windows check: a double-click launcher that explains how to get Python and FFmpeg and installs nothing.

## 2026-12-29 — M4-05 phase and occlusion observation QA (in review)

- Added optional offline phase-aware wrapper around the unchanged v1 observation gate, with exact pairing and explicit transition witness; checks declared projected descent, premature absence and reappearance. 94 focused tests PASS (24 new + 70 baseline); no media, pixel/physics inference, runtime changes, artistic acceptance or milestone advance. See [checkpoint](docs/mvp4/M4-05-CINEMATIC-CONTROL-CHECKPOINT-2026-12-28.md).

## 2026-12-29 — M4-05 grounded roll previs (in review)

- Added opt-in offline circular/elliptical ground support constraints, matching travel and rotation, synthetic numerical contact/slip audit and counterexamples. Reuses the existing cinematic plan and trajectory. H5 rejected artistically (3.8); R5 remains approved editorially. 70 focused tests PASS, no actual media, runtime change or milestone advance. See [checkpoint](docs/mvp4/M4-05-CINEMATIC-CONTROL-CHECKPOINT-2026-12-28.md).

## 2026-12-29 — M4-05 observed action gate (in review)

- Added opt-in offline annotated evidence checks paired with #407 trajectory/anchors; rejects duplicate objects, observed focus failure and incomplete evidence. No actual pixel detector, new provider, render or automatic artistic approval. 47 focused tests PASS; retrospective contact sheet BLOCKED; see [checkpoint](docs/mvp4/M4-05-CINEMATIC-CONTROL-CHECKPOINT-2026-12-28.md). No milestone advance.

## 28/12/2026 — R5 real: gate técnico PASS, aceite editorial pendente (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE checkpoint documental. [Evidências, limites e continuidade](docs/mvp4/M4-05-TASK-FAILOVER-QUALIFICATION.md). Biblr #404 integrada `f2e9d34ad3167030f2e4bef97f261233c036b507`, CI main 52333680809 SUCCESS; AVP #129 integrada `15ae0134f4fe85c269cb01aa94c1b73a5ce7d784`, CI main 52330390494 SUCCESS. Founder relatou R5 real, gpt-6-luna/openai_1, TECHNICAL_PASS/COMPLETED, 76 palavras (45–94), 32,57s estimados a 140 ppm, zero checks falhos, prefixo exato false, zero frases repetidas; 680+222=902 tokens, cap 1024, SETTLED_ESTIMATED, caixa incremental estimado R$0, estimativa econômica R$0,00338175724/teto R$0,01, fatura real UNKNOWN; independent: false. Permissão R5 consumida; editorial PENDING/promoção NOT_APPROVED. Sem publicação do original, nova chamada, render, GPU, runtime ou trabalho MVP1–3/ICS/PIA. R1–R3 negativas, R4 geração PASS/duração FAIL 132/94, hipótese 102 não verificada; P2 artístico pendente, storyboard real NOT_RUN; M4-05 OPEN, 5/12 por contagem, 0/4 vídeos aceitos. AVP canônico ainda anterior ao resultado; reconciliar após integração/CI verde. WIP=1/R$0, stop rule original cinco horas cumulativas ou 30/12/2026, saldo confirmado antes de R5 e total efetivo UNKNOWN. **Próxima ação única:** review/CI e merge deste checkpoint pelo Founder; sem merge automático.

## 2026-12-28 — MVP4 M4-05 · reservas OpenAI e benchmark offline (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE, autorização Founder delimitada. [Especificação, contraprovas, evidências e prompt portátil](docs/mvp4/M4-05-TASK-FAILOVER-QUALIFICATION.md). AVP #127 integrada `9cfe05b2a44d608a0ea79f972fd1cb110a34165b`, CI 52304822972 SUCCESS; Biblr #402 integrada `9af662fc0133012c135bcdfb715a5c92b7311a87`, CI 52303445273 SUCCESS. Inventário 6/10 credenciais presentes, duas OpenAI distintas; duas consultas de catálogo manuais HTTP 200/95 modelos cada (relato Founder, independent: false; IDs, créditos independentes e fatura UNKNOWN). Qualificação exclusivamente sintética, reutiliza benchmark/parser, Budget, planner e gate #401; catálogo exato vigente, limite de conclusão, JSON, comparação por tarefa, custo/uso incerto bloqueiam. 50/50 unittest focados PASS (34 baseline + 16 novos), snapshot parcial; pytest integral local NOT_RUN, CI desta PR pendente. Nenhum modelo promovido, nenhuma inferência/novo roteiro/runtime/GPU/render nesta PR. R1–R3 negativas; R4 geração PASS relatado/duração FAIL, 132→102/94 hipótese não verificada sem original; R5 NOT_RUN; M4-05 OPEN, 5/12 por contagem, 0/4 completos, P2 artístico pendente. WIP=1/R$0, saldo declarado 40% interpretado como saldo nominal de 120 min, cumulativo real UNKNOWN; sem prorrogar cinco horas cumulativas ou 30/12/2026. Hub CAPTURE-ONLY. **Próxima ação única:** Founder revisar diff/CI do head desta PR e decidir merge; sem nova chamada, merge automático ou mudança de prioridade.

## 2026-12-28 — MVP4 M4-05 · seleção por tarefa e failover offline (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · WIP=1 · R$0 incremental · stop rule original (5h cumulativas ou 30/12/2026). [Evidências e limites](docs/mvp4/M4-05-TASK-FAILOVER-QUALIFICATION.md). Proposta isolada: identificação explícita da tarefa, seleção SLM/LLM por benchmark específico, free tiers qualificados antes das duas reservas OpenAI desativadas; inventário de Anthropic sem adaptador e modalidades futuras HOLD. 34/34 testes offline (21 anteriores + 13 novos); failover demonstrado exclusivamente com fixtures, sem chamadas reais, R5, GPU ou render. R1–R3 negativos e R4 geração positiva/duração negativa preservados; roteiro original não recuperado, hipótese 132→102/94 ainda sem verificação. Founder declarou 80% de saldo nominal de horas; real cumulativo UNKNOWN. Aceite/CI/integração pendentes; M4-05 aberto. Próxima ação: revisão desta PR pelo Founder com CI/diff; sem merge automático.

## 2026-12-27 — MVP4 M4-05 · R4 Cloudflare real e revisão offline de roteiro curto (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE, PR isolada autorizada pelo Founder. [Evidência, código e limites](docs/mvp4/M4-05-SHORT-SCRIPT-R4-REVIEW.md). #400 integrada em b12873722a4bb62dd080cdcb6f7c0fa90526bded, CI main 52170982904 SUCCESS; AVP #120 integrada/main CI SUCCESS, canônicos ainda anteriores a R4. R1–R3 negativos preservados; R4 autorizada e consumida, geração real PASS (Cloudflare GPT-OSS-20B, HTTP PASS, 1.802 tokens, 6,36 s relatados, custo estimado R$0), validação FAIL apenas duração (132 palavras/56,6 s estimados; alvo 70, teto 94), storyboard/microdireção/render NOT_RUN. Gancho duplicado de 30 palavras; remoção literal isolada prevê 102, ainda BLOCKED. Novo helper de prompt curto, orçamento e revisão determinística em cópia, sem alteração de tolerância ou legado; storyboard offline apenas após PASS técnico, sem aprovação editorial. 14/14 novos + 25/25 regressão unittest PASS; pytest completo local NOT_RUN (módulo ausente), CI desta PR a verificar; independent: false. Sem novo gasto, chamada, GPU, render, mídia ou mudança MVP1–3. 5/12 por contagem, 0/4 integrais, M4-05 OPEN; saldo confirmado antes de R4, consumo acumulado e fatura efetiva UNKNOWN; WIP=1/R$0 e limite original intactos. Próxima ação única: Founder revisa PR/CI e decide merge, depois reconciliação AVP antes de nova execução. Histórico abaixo preservado.

## 2026-12-27 — MVP4 M4-05 · prontidão offline dos provedores (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE implementação isolada autorizada pelo Founder. [Checkpoint e comando de prontidão](docs/mvp4/M4-05-PROVIDER-READINESS.md). #399 integrada em 48617003e45757220d094c2f8a4e50866247c7a9, main CI 52169314938 SUCCESS; Founder reportou Cloudflare GET catálogo HTTP 400, causa UNKNOWN, sem inferência. R1/R2/R3 consumidas, roteiro real BLOCKED, validação/storyboard real NOT_RUN. Laboratório novo declara oito candidatos, nenhum habilitado, preço UNKNOWN, cadeia vazia; reutiliza Config, registro, roteador e construção de adaptadores; OpenAI reserva potencialmente paga bloqueada, JSON2Video composição apenas, OmniRouters endpoint não verificado. 7/7 testes offline novos + 18/18 regressão PASS, CLI 8 candidatos/2 rotas BLOCKED; pytest completo local NOT_RUN (não instalado), CI desta PR a verificar; independent: false. Sem gasto, chamada, render, GPU ou alterações nos MVP1–3. 5/12 por contagem, 0/4 integrais, M4-05 aberto, saldo acumulado UNKNOWN; limite original e WIP=1/R$0 preservados. Divergência AVP #118 reportada, sem alterar canônicos nesta PR. Próxima ação única: Founder revisa PR/CI e decide merge; reconciliação AVP antes de preflight/qualquer nova geração.

## 2026-12-27 — MVP4 M4-05 · R3 Gemini indisponível e contingência (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE documental. [Checkpoint de roteiro](docs/mvp4/M4-05-REAL-SCRIPT-PROVIDER-CHECKPOINT.md). #398 e AVP #118 integradas/main CI verde. Founder reportou preflight Gemini PASS e uma tentativa expressamente autorizada de texto R$0 sem retry/fallback: HTTP 503, sem roteiro; validação e storyboard real NOT_RUN. R1/R2/R3 consumidas, 3 tentativas/2 provedores, sem mídia, cota/fatura pós-R3 UNKNOWN. DSS001 histórico: 86,594 s/4 cenas, voz, imagens e legendas; reuso sem repetir montagem básica, não prova cinema MVP4. Founder autorizou registro e preflight Cloudflare somente metadados, confirmou saldo; consumo cumulativo UNKNOWN, WIP=1/R$0, limite original intacto. 5/12 por contagem, 0/4 integrais. Próxima ação: Founder revisa PR/CI e decide merge; preflight Cloudflare sem inferência, reconciliação AVP e autorização específica antes de nova geração. Nenhuma mudança de código/legado, gasto ou render.

## 2026-12-27 — MVP4 M4-05 · resiliência de provedores e reuso cinematográfico (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE documental. [Matriz, evidências, limites e sequência de aceite](docs/mvp4/M4-05-PROVIDER-RESILIENCE-AND-REUSE.md). Biblr #397 integrada em a847b025d78e447a333ce93f0e1e4a440beb9c7f, CI main 52137936892 SUCCESS; AVP #117 integrada em 69c97c84e75829a68f9b6f758e12a1c66270b552, CI 52166225639 SUCCESS. Founder aceitou consolidar matriz Biblr/AVP, declarou saldo atual 100%; consumo acumulado UNKNOWN, sem extensão do teto original ou prazo. R1/R2 negativas, roteiro real BLOCKED, 5/12 por contagem, 0/4 integrais; P2 artístico pendente. Reutilizar LLMClient, Budget, roteiro, storyboard e microdireção MVP2; Gemini preflight primeiro, Cloudflare/Groq e outros HOLD até elegibilidade/custo/autorização; JSON2Video HOLD composição M4-06. Nenhuma chamada, render, GPU, gasto ou mudança de código/legado; CI desta PR a verificar. Próxima ação única: Founder revisa e integra após CI verde; depois reconciliação sanitizada AVP antes de preflight/inferência autorizada. Histórico abaixo preservado.

## 2026-12-26 — MVP4 M4-03 · lote 7: revisão offline de recuperação (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE, IN-SCOPE. #385 integrada em `2adec2b7551ace042cd337b97efcafd2d2bda0b8`, [CI do head 52043583331 SUCCESS](https://github.com/Mayerikson/Biblr/actions/runs/52043583331). [Evidências, origem, contraprovas e limites](docs/mvp4/M4-03-RECOVERY-REVIEW.md), [matriz de recuperação](docs/mvp4/M4-03-REUSO-E-EVIDENCIAS.md), AVP #104/#105 consultados. Reconciliação offline de checkpoint/receipt/fila/histórico; ausência ou conflito não permite retry/reuso. 3/3 equivalências e 4/4 contraprovas de falso sucesso tratadas; 17 testes novos, 58 focados PASS local com helpers reduzidos; pytest BLOCKED, CI desta PR a conferir. 14/35 candidatos ADAPT abordados na main, 18/35 após este merge (17 restantes); G0 pendente. WIP=1, R$0, janela cumulativa preservada; sem rede/runtime novo, GPU, instalação, modelo, novo benchmark ou publicação. Próxima ação única: Founder revisar lote e CI e decidir merge. Após integração e revalidação FD-017, retomar M4-03 por evidências de armazenamento/capacidade/modelos offline. Histórico abaixo preservado.

## 2026-12-26 — MVP4 M4-03 · lote 6: revisão estática de grafo Wan (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE, IN-SCOPE. #384 integrada em `2c7a51c0e84aae6af6b3f7a2a746131a9cd70792`, CI [52042939522 SUCCESS](https://github.com/Mayerikson/Biblr/actions/runs/52042939522). [Evidências, origem, contraprovas e limites](docs/mvp4/M4-03-WORKFLOW-REVIEW.md), [matriz de recuperação](docs/mvp4/M4-03-REUSO-E-EVIDENCIAS.md) e AVP #104/#105 consultados. Verificador isolado de perfil histórico API: 11 nós/12 links, sem acesso a runtime/pesos; 4/4 mutações que o original aceitava foram recusadas; 12 novos testes, 41 focados PASS local com helpers reduzidos. pytest local BLOCKED, CI desta PR a conferir. Após integração, 14/35 candidatos ADAPT originais abordados (incluindo referências), 21 ainda não abordados; até merge, 10/35 na main. G0 pendente. WIP=1, R$0, janela cumulativa preservada; MVP1–3 intactos, sem modelo, instalação, ativação, GPU, novo benchmark ou publicação. Próxima ação única: Founder revisar o lote e CI e decidir merge. Depois integrar sob autorização vigente, retomar análise de recuperação offline de execução. Histórico abaixo preservado.

## 2026-12-26 — MVP4 · esclarecimento temático e recuperação AVP por fase (documental)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE · IN-SCOPE documental explícito do Founder, CAPTURE-ONLY para ideias. Motor audiovisual híbrido independente de tema; Bíblia é caso histórico opcional, fidelidade quando aplicável. Legado MVP1–3 intacto. [Kickoff](docs/mvp4/BIBLR-MVP4-KICKOFF.md), [escopo](docs/mvp4/MVP4-PRODUCT-SCOPE.md), [roadmap v1.2](docs/mvp4/M4-02-ROADMAP-v1.2.md) e [matriz por marco e prompt vigente](docs/mvp4/M4-03-REUSO-E-EVIDENCIAS.md) vinculam [Biblr #382](https://github.com/Mayerikson/Biblr/pull/382), [AVP #104](https://github.com/Mayerikson/ai-venture-powerhouse/pull/104) e [#105](https://github.com/Mayerikson/ai-venture-powerhouse/pull/105) ao ciclo existente, com gatilhos, contraprovas, direitos e HOLD/REJECT; AVP continua registro central. Ler matriz e deltas a cada sessão e antes de fechar cada marco; M4-11 transfere aprendizado aos MVPs futuros. Sem tarefa, provedor, gate ou expansão automática.

Estado confirmado: Biblr #383 integrada em `14be8f82794e4f3b831ca6412cc2fe53a3b52c75`, [CI 52041023384 SUCCESS](https://github.com/Mayerikson/Biblr/actions/runs/52041023384); AVP #105 em `838f81310b2e1e4473f9dc628e9482e765006470`, [CI 52041627913 SUCCESS](https://github.com/Mayerikson/ai-venture-powerhouse/actions/runs/52041627913). M4-00/01/02 integrados (3/12 etapas, não esforço); M4-03 parcial, 25 de 35 candidatos ADAPT originais não abordados. #383 reportou 29 testes locais e paridade sintética; mídia real NOT_RUN na sessão do lote 5, Wan004 histórico 3/3 técnicos, 0/3 movimento integral. G0 pendente; sem vídeo integral MVP4 homologado. WIP=1, R$0, até 30/12/2026 ou cinco horas cumulativas; saldo e direitos sobre código OI confirmados anteriormente, consumo exato UNKNOWN. Sem geração, instalação, testes de runtime novos, ativação externa, gasto, arquivamento OI ou merge automático. Revisão documental própria; CI desta PR a conferir.

**Próxima ação única:** Founder revisar esta PR documental e seus checks antes de decidir merge. Depois da integração, revalidar autoridade/janela e retomar M4-03 com triagem de candidatos restantes e evidências/direitos/segurança antes de G0. As entradas abaixo são históricas; este registro reconcilia seus estados anteriores.

## 2026-12-26 — MVP4 · recuperação de ideias por marco (documental)

BIBLR-MVP4-GENERATIVE-001 · [Matriz de reutilização e evidências](docs/mvp4/M4-03-REUSO-E-EVIDENCIAS.md) · [AVP #104](https://github.com/Mayerikson/ai-venture-powerhouse/pull/104) integrada. #381 integrada, CI 52023778849 verde; G0 pendente. Ler o recorte na retomada e antes de fechar o marco pertinente, consultar deltas AVP, conservar contraprovas e transferir aprendizado a MVP5. Sem alteração do runtime, escopo ou WIP. Próxima ação — Founder revisar esta PR documental e seus checks. Prompt e limites no recorte.

## 2026-12-26 — MVP4 M4-03 · lote 4 em revisão

BIBLR-MVP4-GENERATIVE-001 · [Diagnóstico temporal e evidência](docs/mvp4/M4-03-MOTION.md). #380 integrado. FD-017, saldo e direitos confirmados na sessão. 22 testes locais passaram. G0 pendente. Próxima ação — Founder revisar o lote após CI.

## 2026-12-26 — MVP4 M4-03 · lote 5 em revisão

BIBLR-MVP4-GENERATIVE-001 · [Validação técnica Wan004 e evidência](docs/mvp4/M4-03-WAN004-EVIDENCE.md). #381 integrado, AVP #104 e Biblr #382 consultados. 29 testes locais passaram, paridade em três clipes sintéticos. G0 pendente. Próxima ação — Founder revisar o lote após CI.

## 2026-12-26 — MVP4 M4-03 · lote 3 em revisão

BIBLR-MVP4-GENERATIVE-001 · [Comparação técnica de mídia e evidência](docs/mvp4/M4-03-MEDIA-QC.md). #379 integrado. FD-017, saldo e direitos confirmados na sessão. 16 testes locais passaram. G0 pendente. Próxima ação — Founder revisar o lote após CI.

## 2026-12-26 — MVP4 M4-03 · lote 2 em revisão

BIBLR-MVP4-GENERATIVE-001 · [Referências de personagens e evidência](docs/mvp4/M4-03-CHARACTERS.md). #378 integrado. FD-017, saldo e direitos confirmados na sessão. 11 testes locais passaram. G0 pendente. Próxima ação — Founder revisar o lote após CI.

## 2026-12-26 — MVP4 M4-03 · lote 1 em revisão

BIBLR-MVP4-GENERATIVE-001 · [Planejador de cenas, evidência e retomada](docs/mvp4/M4-03-SCENES.md). #377 integrado. Founder confirmou direitos, adaptação pública e saldo FD-017. Cinco testes locais passaram. G0 pendente. Próxima ação — Founder revisar o lote após CI.

## 2026-12-26 — MVP4 M4-02 em revisão

BIBLR-MVP4-GENERATIVE-001 · [Roadmap v1.2 reconstruído e matriz transversal](docs/mvp4/M4-02-ROADMAP-v1.2.md). M4-01 integrado. G0 pendente, horas UNKNOWN, sem migração ou alteração do MVP3. Próxima ação do Founder após CI — revisar M4-02 e confirmar saldo FD-017.

## 2026-12-26 — MVP4 M4-01: inventário documental para revisão

Entrega canônica BIBLR-MVP4-GENERATIVE-001 ACTIVE (AVP FD-017); histórico MVP3 abaixo está pausado para Claude, não é instrução ativa. [Inventário M4-01](docs/mvp4/M4-01-INVENTORY.md) e manifesto: 126 blobs conferidos, 35 ADAPT, 45 REFERENCE, 46 BLOCK; nenhum ativo autorizado para cópia/execução. R$0, sem runtime, GPU, publicação ou migração; G0 não aprovado. CI desta PR a confirmar. Próxima ação única: Founder revisar e integrar a PR documental antes de M4-02.

## 2026-12-25 — MVP3: checkpoint do fim da sessão 08

[Checkpoint](docs/mvp3/sessions/CHECKPOINT-SESSAO-08.md), com prompt de retomada. Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. #370 e #371 integradas; `main` em `ae67599`. Os vídeos não estão no GitHub. Só documentos mudaram. NOT_RUN: render, voz, som, celular real. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner integrar esta PR; depois, em conversa nova, atualizar o manifesto antes da sessão 09.

## 2026-12-25 — MVP3 sessão 08: nove cenas com nota 4, PASS

[Relatório](docs/mvp3/sessions/SESSION-08-VIDEO.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. O owner deu nota 4 à revisão 2 da cena 6. As nove cenas somam 55,0 s, todas com nota 4, sem som. Roteiro, manifesto e `vbp/` não mudaram; as diferenças das cenas 2 a 9 serão propostas em PR separada. NOT_RUN: celular real, voz, som, montagem final, Windows. `independent: false`. Rollback: reverter o PR. Sessão 09 não iniciada. Próxima ação única: owner integrar as PRs dos lotes 3 e 4, nessa ordem.

## 2026-12-25 — MVP3 sessão 08: cena 5 com nota 4; cena 6 na revisão 2, PARTIAL

[Relatório](docs/mvp3/sessions/SESSION-08-VIDEO.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Notas do owner: cena 5, 4; cena 6, 3,8 ("personagens anda de lado"). Revisão 2 da cena 6: vista de três quartos, como na cena 7, descendo de Harã na diagonal. 48,2 s de 55,0 s aprovados. Roteiro, manifesto e `vbp/` não mudaram. As outras oito cenas foram refeitas e saíram idênticas. Suíte completa PASS, 2.224 testes. NOT_RUN: nota da revisão 2, celular real, voz, som, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner dar a nota da revisão 2 da cena 6.

## 2026-12-25 — MVP3 sessão 08: lote 4, cenas 5 e 6, PARTIAL

[Relatório](docs/mvp3/sessions/SESSION-08-VIDEO.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Cena 5 (8,1 s): contornos de famílias iguais, sem cor, riscados em volta de Abrão até as bordas. Cena 6 (6,8 s): Abrão, Sarai e Ló partem de Harã. As nove cenas estão feitas e somam 55,0 s; 40,1 s já têm nota 4. Roteiro, manifesto e `vbp/` não mudaram. Medido: 31 a 36 s de render por cena e mapa com pico de 1,24 GB. Cenas 1 a 4 e 7 a 9 refeitas, idênticas às aprovadas. Suíte completa PASS, 2.224 testes. NOT_RUN: notas das cenas 5 e 6, celular real, voz, som, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner assistir às cenas 5 e 6 e dar uma nota a cada uma.

## 2026-12-25 — MVP3 sessão 08: lote 3, cenas 2, 3 e 4, PARTIAL

[Relatório](docs/mvp3/sessions/SESSION-08-VIDEO.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Cena 2 (3,5 s): os quatro chegam a Harã, com o aviso do nome continuando da cena 1. Cena 3 (3,2 s): Terá perde a cor e some. Cena 4 (9,7 s): Abrão diante dos parentes e, depois de um corte, voltado para o terreno aberto. O fim da rota chega a Harã pelo leste. O owner deu **3,5** pelo movimento dos pés (cenas 2 e 4); a revisão 2 traz passada inteira e giro novo. A cena 4 recebeu **3,9**, porque o giro parece papel recortado. Parado pela regra do AVP; o owner autorizou a revisão 3, com giro em volume, e a recusou em comentário, sem número: parece um boneco girando. A revisão 4, autorizada, troca o giro por um corte. **Nota 4** para as cenas 2, 3 e 4. Roteiro, manifesto e `vbp/` não mudaram. Medido: mapa de Harã com pico de 1,07 GB, contra 1,4 GB estimados. Cenas 1, 7, 8 e 9 refeitas, idênticas às aprovadas. Suíte completa PASS, 2.220 testes. NOT_RUN: celular real, voz, som, cenas 5 e 6, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner integrar a PR do lote 3.

## 2026-12-25 — MVP3 sessão 08: lote 2, cenas 8 e 9, PARTIAL

[Relatório](docs/mvp3/sessions/SESSION-08-VIDEO.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Cena 8 (6,6 s): o quadro clareia por inteiro, sem forma nem fonte, com vento crescente. Cena 9 (4,9 s): Abrão pega, carrega e assenta as últimas de 11 pedras; altar com 60% da altura dele. O owner deu **3,8** à revisão 1 da cena 9, pela transição ao pegar e colocar a pedra; a revisão 2 refaz o gesto. **Nota 4** para a cena 8 e para a revisão 2 da cena 9. Mesmo mapa, árvore e ponto da cena 7. Roteiro, manifesto e `vbp/` não mudaram; os ajustes ficam em `cena-8.json` e `cena-9.json`. Medido: 43 a 46 s e 37 s de render. Cenas 1 e 7 refeitas, idênticas às aprovadas. Suíte completa PASS, 2.214 testes. NOT_RUN: celular real, voz, som, cenas 2 a 6, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner integrar as PRs dos lotes 1 e 2.

## 2026-12-25 — MVP3 sessão 08: lote 1, cena 7, PARTIAL

[Relatório](docs/mvp3/sessions/SESSION-08-VIDEO.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Plano em quatro lotes; feito só o primeiro. Cena 7 (chegada a Siquém): 4,8 s, 1920x1080, sem áudio, com o carvalho, o mapa de perto e três figuras que andam, freiam e param. O carvalho passou para oeste do ponto; ponto e árvore ficam fora da zona da legenda. O owner deu **nota 3,5** à revisão 1, porque as figuras andavam de lado; a revisão 2 as desenha em três quartos, no rumo da rota, e recebeu **3,8**, porque o rosto ficou estranho. Parado pela regra do AVP; o owner autorizou a revisão 3, com traços simples no rosto, que recebeu **nota 4**. Roteiro, manifesto e `vbp/` não mudaram; os ajustes ficam em `docs/mvp3/evidence/s08-video/cena-7.json`. Medido: 24 a 25 s de render e mapa de Siquém com pico de 1,24 GB, contra 1,6 GB estimados. O clipe da cena 1 refeito é idêntico ao avaliado. Suíte completa PASS, 2.205 testes. NOT_RUN: celular real, voz, som, cenas 2 a 6, 8 e 9, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner integrar a PR do lote 1.

## 2026-12-25 — MVP3 sessão 07: ajustes da cena 1 no manifesto

[Relatório](docs/mvp3/sessions/SESSION-07-VISUAL.md). Com a nota 4 na cena 1, os ajustes do teste entram no manifesto: etiqueta com o nome da pessoa, aviso do nome junto com "Abrão", faixa mais baixa com uma linha, câmera, espaço entre figuras e área do mapa largo. Só a cena 1 e o começo da cena 2 mudam. O clipe refeito é idêntico ao avaliado. Roteiro e `vbp/` não mudaram. Suíte completa PASS, 2.194 testes. NOT_RUN: celular real, voz, som, outras cenas. R$0. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner aprovar ou recusar o PR do manifesto.

## 2026-12-25 — MVP3 sessão 07, revisão 2: etiquetas maiores

[Relatório](docs/mvp3/sessions/SESSION-07-VISUAL.md). O owner integrou a PR #365 e pediu etiquetas maiores para o celular; depois de receber a revisão 2, deu **nota 4** à cena 1. Letra das etiquetas de 46 para 66 px, com um fio até a figura; nada mais mudou na cena. Áudio, citado como ponto fraco, fica para a sessão 09. Suíte completa PASS, 2.193 testes. A nota não vale para altar, carvalho, contornos nem mapas de perto. NOT_RUN: celular real, voz, som. R$0. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner integrar a PR #366 e decidir a PR do manifesto.

## 2026-12-25 — MVP3 sessão 07: cena de teste do Atlas, PARTIAL

[Relatório](docs/mvp3/sessions/SESSION-07-VISUAL.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Clipe da cena 1 (Ur rumo a Harã): 10,4 s, 1920x1080, sem áudio, desenhado a partir de dados por `scripts/mvp3_atlas.py`. As quatro figuras dão passos, com o pé apoiado preso ao mapa; o aviso do nome entra junto com "Abrão" na legenda; "Ur" não é mais cortado. Roteiro e manifesto não mudaram; os ajustes ficam em `docs/mvp3/evidence/s07-visual/cena-1.json`, e as etiquetas com nome de pessoa dependem do owner. Medido: 39 a 41 s de render; mapa largo com pico de 1,28 GB, contra 1,72 GB no código do G0. Nada em `vbp/` mudou. Suíte completa PASS, 2.192 testes. NOT_RUN: nota artística, celular real, voz, som, outras cenas, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner assistir ao clipe e dar a nota.

## 2026-12-25 — MVP3 sessão 06: storyboard de Abraão

[Relatório](docs/mvp3/sessions/SESSION-06-STORYBOARD.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Manifesto com nove cenas para F1 a F9, sem mudar o roteiro: 55,0 s estimados, 59,5 s no ritmo lento. Contratos do que cada cena mostra e não mostra, dois avisos com tempo de leitura, fichas de Terá, Abrão, Sarai e Ló, um mapa largo e dois de perto, rota e câmera como dados. Conferência em `scripts/mvp3_storyboard.py`; nada em `vbp/` mudou. Medido: desenhar os mapas do G0 gasta 1,9 e 2,3 GB, não os 505 MB do render. Suíte completa PASS, 2.182 testes. NOT_RUN: cena no estilo Atlas, voz, som, vídeo, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner revisar o PR da sessão 06 e decidir os cinco pontos do relatório.

## 2026-12-25 — MVP3 sessão 05: roteiro de Abraão aprovado com ajustes

[Relatório](docs/mvp3/sessions/SESSION-05-SCRIPT.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Com um `fatos.json` no episódio, o motor passa a exigir todos os fatos, na ordem, e recusa o que não vem da lista (`vbp/story_facts.py`). Provados e corrigidos: frase de ligação sem exame, fato pela metade, volta a fato já contado e a história da garrafa aprovada com omissões e invenções. F1 a F9 de Abraão conferem com Gênesis em duas traduções de uso livre, guardadas para teste sem rede. Roteiro de Abraão pelo Gemma 4 12B, aprovado pelo owner com três ajustes: 98 palavras, "Terá" com acento, sem divergência com os fatos. Garrafa com o modelo real recusada 2 de 2 por três verbos neutros, sem omissão nem invenção; correção da regra PENDENTE por decisão do owner. O verificador exige robots.txt lido antes e rota permitida. Suíte completa PASS, 2.168 testes. NOT_RUN: Charon, revisão teológica independente. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner ler a versão final e integrar a PR dos ajustes (a #362 entrou sem eles).

## 2026-12-25 — MVP3 sessão 04: brief editorial

[Relatório](docs/mvp3/sessions/SESSION-04-EDITORIAL.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Tema do owner: Abraão, de Ur a Siquém (Gênesis 11:31 a 12:7). Brief com quatro títulos, três capas descritas, gancho, fatos com passagem, pontos de divergência entre igrejas e teto de 105 palavras em até 60 s. Embalagem é hipótese, sem teste com público. O Atlas ainda não tem mapa para Ur, Harã e Siquém. Só documentos mudaram.

## 2026-12-25 — MVP3 sessão 03: decisão de oportunidade, PARTIAL

[Relatório](docs/mvp3/sessions/SESSION-03-OPPORTUNITIES.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Dois modos com a mesma regra em `scripts/theme_opportunities.py`: recomendar temas e avaliar um tema do owner. Reusa `editorial_opportunity.py` e os sinais guardados, sem nova coleta. Proposta: testar Paulo de Tarso; depois Moisés e Abraão, empatados. Temas do owner: Jó, não no Atlas; Apocalipse e Neemias, sem dado válido. Demanda por vídeo e público não medidos: nota geral não calculada e nenhum "produzir". YouTube lido por título, em quadro separado, fora do Git.

## 2026-12-25 — MVP3 sessão 02: complemento YouTube

[Relatório](docs/mvp3/sessions/SESSION-02-YOUTUBE.md). Leitura pública autorizada pelo owner: 60 de 60 buscas, 794 vídeos, R$ 0. Dados isolados, sem alteração, fora do Git e temporários (até 19/01/2027), pela política da API. Não entram em nota calculada. Pertinência dos vídeos NOT_RUN. A sessão 02 segue PARTIAL.

## 2026-12-25 — MVP3 sessão 02: sinais do mercado, PARTIAL

[Relatório](docs/mvp3/sessions/SESSION-02-MARKET.md). Mercado aprovado: YouTube horizontal, Brasil, pt-BR, evangélicos adultos. Sinais reais da Wikimedia e do Google Trends guardados em `data/mercados/`, reutilizáveis sem rede por `scripts/market_signals.py`. GDELT recusou (HTTP 429); YouTube fora por exigir chave; público não medido. Corrigida a leitura da lista por país com dados reais.

## 2026-12-25 — MVP3 sessão 01: rotas qualificadas

[Relatório](docs/mvp3/sessions/SESSION-01-HYBRID-ENGINE.md). O motor atual montou dois clipes Atlas com legenda e som, com narração silenciosa. Tarefas qualificadas em `config/rotas-mvp3.toml`; demonstração em `scripts/mvp3_routes.py`. Roteiro: Gemma 4 12B, com leitura obrigatória do Founder. Cenas, mapa, legenda, som e montagem: código. Tema para fatos: não qualificado. Voz Charon: aguarda autorização.

## 2026-12-25 — MVP3 G0: estilo Atlas com nota 4

[Decisão](docs/mvp3/G0-DECISION-2026-12-25.md). O Founder deu nota 4 ao Atlas, animado por código, e 3 à pintura. Voz preferida: Charon. Protótipo guardado como evidência; nada foi ligado ao motor. R$0.

## 2026-12-24 — Encerramento do MVP 2

[Registro completo](docs/checkpoints/MVP2-CLOSURE-2026-12-24.md). Decisão do owner, efetiva ao integrar esta PR: o MVP 2 termina sem o resultado desejado, porque entrega imagens com movimento de câmera e não vídeo. O roteiro fiel à história aprovada fica como defeito documentado, sem correção agora.

## 2026-12-24 — B5: narração longa demais é cortada por frases

[Guia](docs/STUDIO.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001, IN-SCOPE, R$0. Quando uma ficção passa do tempo, o modelo ordena as frases por importância e o código corta frases inteiras até caber. Antes, a segunda tentativa podia devolver o mesmo texto e o episódio parava.

## 2026-12-24 — B4: Estúdio vertical, com parada para revisar o roteiro

[Guia](docs/STUDIO.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001, IN-SCOPE, R$0. O fluxo Estúdio aceita formato vertical 9:16 de até 60 s, com legenda na imagem, e pode parar no roteiro. As imagens podem partir de um roteiro já aprovado em outra execução.

## 2026-12-24 — B3: rota gratuita da Charon para um episódio

[Guia](docs/vozes/VOICE-PROFILE-CHARON.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001, IN-SCOPE, R$0. Trazida da PR #164 só a parte de voz: rota `developer-free` com teto zero, autorização por episódio presa aos textos exatos e uma nova tentativa revisada por cena. Desligada por padrão.

## 2026-12-24 — B2: legenda visível e enquadramento

[Guia](docs/editorial/EPISODE-QUALITY.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001, IN-SCOPE, R$0. Novas opções em `[video]`, desligadas por padrão: `legenda_gravada` põe o texto na imagem e `enquadramento = "inteira"` mostra a foto toda sobre cor lisa.

## 2026-12-24 — B1: licença e relatório bloqueiam o envio LIVE

[Guia](docs/editorial/EPISODE-QUALITY.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001 (AVP #73), IN-SCOPE, R$0. O `--live` agora recusa mídia gerada sem licença do modelo registrada para aquele arquivo, licença que proíbe uso comercial, e vídeo sem relatório próprio aprovado. O DRY_RUN lista as pendências.

## 2026-12-24 — Estúdio autônomo, autonomia com limites e auditoria do MVP 2

[Auditoria](docs/auditoria-mvp2/README.md), [autonomia](docs/AUTONOMY.md), [estúdio](docs/STUDIO.md). O motor produz um curta original sozinho no GitHub Actions, sem chaves e a R$ 0: Gemma 4 12B, FLUX.2 klein, Kokoro e FFmpeg. Novos: tipo `ficcao`, política permanente, aprovação técnica separada da humana, inspetor de quadros, som ambiente, voz por tom, dicionário pt-BR, bloqueio de conteúdo com ferimento e legendas por frase. Desligado por padrão; publicação continua exigindo o owner. NOT_RUN: avaliação artística, escuta humana, Windows local, vídeo por IA em GPU (#338).

## 2026-12-23 — Relatório por episódio, thumbnail, títulos e acentuação

[Guia](docs/editorial/EPISODE-QUALITY.md). Todo render gera `relatorio.json/.md` (qualidade, custo estimado, procedência, desempenho). Thumbnail com ajuste de texto e até 3 candidatas; títulos alternativos opcionais; repetibilidade com `episode-report`; roteiro sem acento volta ao LLM. Corrigido: erro da Cloudflare perdia o motivo. Linux: regressão PASS (contagem no PR). NOT_RUN: Windows local, provedores reais, avaliação artística, CTR. `independent: false`. R$0. Próxima ação: owner roda um episódio real e confere `relatorio.md`.

## 2026-12-23 — Piloto automático e voz local

[Guia](docs/AUTOPILOT.md). `vbp autopilot` retoma cada episódio, espera o OK do owner e para no vídeo pronto; nunca publica. Voz local gratuita Kokoro (`voice setup-kokoro`), adaptador Azure Speech (atrás do bloqueio de TTS remoto), direção cinematográfica por LLM e câmera suave (desligadas por padrão) e `config/pipeline.autopilot.example.toml`. O motor gera toda a mídia; arte feita à mão foi rejeitada pelo owner. Medido no Linux: testes completos PASS (contagem no PR); prova com voz real, LLM de demonstração e imagens provisórias: 40,08 s, 1920x1080, decodificação integral, -17,2 LUFS. NOT_RUN: Windows, Gemini, Cloudflare, Telegram e Azure reais; revisão auditiva e artística. `independent: false`. R$0. O quadro AVP ainda marca BIBLR como pausado; reconciliar. Próxima ação: owner roda `doctor` e um episódio real com `autopilot --images-live`.

## A1 — sequência original recuperada e explicitada (22/12/2026)

Fonte: conversa original recuperada pelo owner, roadmap Sandeco/Antares aprovado. Bonecos são protótipos de engenharia, não identidade do produto. A1.1 Character Bible: identidade independente de técnica, dois personagens originais, IDs estáveis, atributos e figurino versionados. A1.2 Character Sheet: referências consistentes de rosto/corpo, vistas e expressões, hashes e direitos, três planos com revisão humana. A1.3 Engenharia automatizada de assets: avaliar e implementar preparação de imagens geradas por IA para técnicas aplicáveis (máscaras, transparência, segmentação, profundidade, reconstrução de áreas ocultas, pivôs e articulações); reutilizar registry e rigging, não exigir rigging para vídeo generativo. Validar integridade, compatibilidade, qualidade visual e custo zero; automação ainda NOT_RUN. Não prometer segmentação universal; registrar limites e fallback manual. A2 compara 2D/2.5D/3D/image-to-video e IA generativa elegível; A3 seletor por cena e Acting Director independente da técnica; A4 voz, expressões e sincronização labial quando aplicável; A5 piloto 60–120s; A6 homologação. Sem nova auditoria geral. Próxima ação após merge: implementar A1.1, não apenas documentar. Tema e estilo comerciais indefinidos.

## 2026-12-22 — A0 encerramento operacional / A1 liberação técnica

Decisão explícita do owner em 22/12/2026: separar homologação técnica neutra da editorial, encerrar A0 operacionalmente e iniciar A1 sem tema comercial. A regra anterior M2-01 antes de M2-02 permanece para seleção editorial/comercial, mas não bloqueia A1–A5 técnicos neutros. M2-01B PARTIAL/BLOCKED e M2-01C NOT_RUN permanecem requisitos de homologação final; publicação real exige autorização separada. WIP=1, R$0, MVP1 congelado. A0 encerrada no escopo focal, não auditoria exaustiva ou independente; Adventures/Randy não recuperados, licenças externas condicionadas à adoção. Nenhuma nova auditoria geral sem mudança material.

PR #224 MERGED e13f6d56, CI #2621 PASS. Próxima entrega A1: reutilizar Visual Bible, Asset Registry, storyboard e rigging; dois personagens originais, IDs estáveis, fichas versionadas, referências com hash/direitos, três planos, revisão humana e testes negativos de duplicidade, referência ausente, hash alterado, direitos inválidos e legado. Sem novo banco, gerador ou dependência. Implementação A1 ainda NOT_RUN; aguardar integração desta decisão.

## 2026-12-22 — Auditoria-mestra e entrega MVP2

PR #222 MERGED, baseline edf1749, conforme log do owner. Registros anteriores de merge pendente são históricos. [Plano de auditoria-mestra e entrega](docs/checkpoints/MVP2-MASTER-AUDIT-DELIVERY.md): proposta documental, meta 21/01/2027, 60–100h estimadas, auditoria parcial. Próxima ação A0: inventário histórico MVP1 e conciliação AVP/PRs; depois identidade visual. WIP=1, R$0, M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN; tema indefinido, gates preservados. Sem novos testes ou homologação artística nesta atualização.

## 2026-12-22 - PR 222: Multi Character Acting

Motor multi-rig integrado ao renderer oficial. Dois personagens articulados, identidade independente, cache deterministico e limites globais. 123 testes locais PASS e CI inicial 9/9 PASS. Benchmark da camada Full HD: 6.872s para 100 frames. Piloto integrado: 300 frames, tres cenas, 12.024s de video em 36.412s de processamento. Script reproduzivel registrado. Homologacao artistica NOT_ASSESSED. Auditoria transversal complementar pendente. CI final e merge pendentes. WIP=1, R$0, MVP1 preservado, tema comercial indefinido.

## 2026-12-22 - PR 221: fechamento tecnico local

Rigging hierarquico integrado ao renderer oficial. Benchmark Full HD: 33.725s para 4.863s, ganho de 6.93x, reducao de 85.58 por cento e pixels decodificados identicos. Protecoes operacionais validadas. Regressao inicial: 1554 PASS, 2 FAIL e 183 subtestes PASS. Corrigido isolamento dos testes OpenRouter e autoridade de voz, sem alterar seguranca de producao. Regressao direcionada final: 108 PASS em 20.84s; modulos corrigidos: 23 PASS em 8.69s. CI geral e merge pendentes. Homologacao artistica NOT_ASSESSED. WIP=1, R$0, MVP1 preservado, tema comercial indefinido.

## 2026-12-22 - Character rigging foundation

Hierarquia corporal e pivos implementados. 64 testes locais PASS. Piloto e integracao operacional pendentes. WIP=1, R$0, MVP1 preservado.

## 2026-12-22 - Character motion Full HD qualification

PR #220: benchmark FFV1 Full HD PASS, 250 frames em 12.327s, 10785202 bytes, 20.28 FPS. Integracao tecnica validada. Limites operacionais globais e homologacao artistica permanecem pendentes. Proxima etapa proposta: articulacao corporal modular. WIP=1, R$0, MVP1 preservado.

## 2026-12-22 - Character motion integration

PR #220: 131 testes locais PASS. Movimento independente integrado ao FFmpegRenderer, composicao multicamadas, oclusao, audio, legendas e cache. Piloto tecnico aprovado. Homologacao artistica e qualificacao operacional FFV1 pendentes. Proxima etapa proposta: articulacao corporal modular. R$0, WIP=1, MVP1 preservado, tema comercial indefinido.

## 2026-12-22 - Character motion pilot

106 testes PASS. Piloto Full HD com dois personagens independentes: 4 segundos renderizados em 4.277 segundos. Proxima etapa: integracao ao FFmpegRenderer e cache. Homologacao artistica pendente. R$0, WIP=1.

## 2026-12-22 - Layered motion: fechamento tecnico

104 testes locais PASS. Auditoria do pipeline confirma execucao de RENDER e preservacao dos gates. Cache multicamadas integrado. Homologacao artistica pendente. Proxima frente: movimento independente de personagens. WIP=1, R$0, tema indefinido.

## 2026-12-22 - Integracao layered motion

104 testes locais PASS. Compositor integrado ao FFmpegRenderer, cache interno e audio preservados. Pendente invalidacao do pipeline superior e homologacao artistica. PR #219, WIP=1, R$0.

## 2026-12-22 - Layered motion

Compositor multicamadas validado em render Full HD sintetico. Validacao de assets e identidade adicionadas. Consulte docs/checkpoints/MVP2-LAYERED-MOTION.md. Proxima etapa: integrar ao FFmpeg oficial e ao cache existente. WIP=1, R$0, tema indefinido.

## 2026-12-22 - Parallax experimental

Piloto Full HD de 8 segundos e 200 frames concluido. CI PR 218: 9 checks PASS antes da atualizacao documental. Proxima etapa: integrar composicao multicamadas ao FFmpeg existente, preservando cache, manifesto de audio e gates. MVP1 congelado, WIP=1, R$0, tema indefinido.

## Unreleased — M2-01 integration consolidation (2026-12-21)

- Owner explicitly approved a freeze on architectural extensions, consolidating
  the existing PR #181–#196 stack without rewriting history or changing code.
- Previous exact head 15ddf2e: CI #2466/#2467 SUCCESS (1,313 tests and 151
  subtests, local synthetic workerd window PASS). Preserve main's documentary
  #197/#198 changes and verify consolidated main-targeting CI before merge.
- No source activation, scheduled runtime, new provider, actual database,
  model, scoring logic, cost or publication; source/demand gates unchanged.

## Unreleased — M2-01 bounded periodic capture protocol (2026-12-21)

- Previous official local runtime job PASS after Miniflare v5 adapter and
  explicit module definitions (CI #2462/#2463, 1,312 tests + 151 subtests).
- Isolated plan/ledger for fourteen fixed UTC days, BR/US, 28 total
  possible attempts, no retry, exact request and plan pin, 256 KiB per
  payload. Explicit missing/unresolved/failed/raw states. No live
  transport/default handler, actual DB, deploy configuration or grant.
- Offline raw export verifier reuses canonical Python RSS replay;
  after-readback fingerprint is not a pre-write payload or transport
  attestation. Test-only workerd window harness, no actual scheduler.
- Local 24 Node, 3 Python integration and 12 capture-review tests PASS.
  New-head CI pending; full local pytest NOT_RUN. Demand UNKNOWN.

## Unreleased — M2-01 official local Worker runtime smoke (2026-12-21)

- Add discrete CI job for Miniflare/workerd using repository-pinned
  Wrangler package; loopback-only test namespace, no real binding,
  secrets, deploy configuration or cloud requests.
- Test disabled/wrong scheduled slot, concurrent invocations,
  D1 batch rollback, persistent reservation after restart, and exact
  readback via existing reconciliation. Hosted smoke pending.
- Local syntax, 14 Node unit and 2 Python integration tests PASS.

## Unreleased — M2-01 scheduler qualification/readback (2026-12-21)

- Non-deployable disabled example, explicit no public/preview route or cron,
  dummy isolated D1 binding; offline preflight pins synthetic manifest.
- Single data-only ledger readback: reservation, captures and outcome
  reconciled against exact pre-write pin; incomplete/empty or invalid
  evidence never authorizes retry. Existing Python capture replay reused.
- Local 14 Node tests + 2 Python integration + 12 capture-review tests PASS.
  New-head CI pending. Real deployment NOT_RUN; no cloud mutation.

## Unreleased — M2-01 isolated scheduler rehearsal (2026-12-21)

- One-shot scheduled handler, fixed atomic reservation, two synthetic
  captures and an outcome committed in a single batch; no source transport,
  deploy configuration, public endpoint, Charon or operational State.
- Eight Node SQLite contract tests and two Python integration tests PASS;
  canonical data-only capture replay reused; local full pytest NOT_RUN.
- Actual scheduled execution, account/CPU/route isolation, D1 batch
  behavior and billing verification NOT_RUN. Exact-head CI pending.

## Unreleased — M2-01 data-only hexadecimal capture readback (2026-12-21)

- Optional `--hex-rows` for `rss-capture-review`: bounded JSON SQL-result
  rows, exact metadata and bytes matched against the previously pinned
  manifest; no SQL execution, cloud client, credentials or State changes.
- Manual isolated synthetic storage/readback/replay checked against a
  prior fingerprint. No source transport, scheduler or provider homology.
- 12 RSS review tests (4 new), 94 focused unittest total PASS, including
  maximum-sized replay in both formats; compileall/diff PASS. Hosted CI
  pending; full local pytest unavailable.

## Unreleased — M2-01 portable capture replay review (2026-12-21)

- `sources rss-capture-review` verifies a pinned local manifest and bounded
  raw RSS bytes; rebuilds an isolated temporary State in capture order with
  the existing canonical projection and market report. No network grant,
  operational State write, provider adoption or source promotion.
- BR/US technical scope, up to 14 UTC days, one capture per market/day,
  256 KiB per raw payload. Missing days remain unknown. Raw digest checks
  are not live transport attestation.
- 8 new synthetic tests, 90 focused unittest cases total PASS, including
  full 28-capture/7 MiB replay; compileall/diff PASS. Full local pytest
  unavailable; exact-head hosted CI pending.

## Unreleased — M2-01 historical trend discovery (2026-12-21)

- Optional `--include-historical` for the read-only market report. Include
  validated history-only identities after latest persisted candidates, using
  the shared card/evidence pipeline and one combined limit, no ranking.
- Historical-only signals retain separate latest-in-window representatives
  per market; missing/invalid days remain unknown, no automatic topic link
  for unresolved terms. No collector, migration or source activation.
- 70 focused unittest PASS; compileall/diff PASS; local full pytest
  unavailable, hosted new-head CI pending.
- Provider benchmark updated: Cloudflare Workers/D1 candidate only;
  Python/SQLite remains the canonical implementation.

## Unreleased — M2-01 free-owner historical query review (2026-12-21)

- An unresolved or ambiguous owner proposal can inspect literal historical
  search-query series separately from canonical evidence in both briefs.
  Exact locale, market, source/metric and bundle identity; no future
  captures, inferred topic identity, demand, ranking or promotion.
- Clarified official historical-source decision and access gate; no
  new provider, dependency, schema or live collection.
- 67 focused unittest PASS (3 new synthetic cases), compileall/diff PASS;
  full local pytest unavailable, hosted CI pending.

## Unreleased — M2-01 experimental published monthly estimates (2026-12-21)

- Opt-in offline adapter for a fixed-vocabulary published estimate snapshot,
  with exact raw digest, country and language metadata, 12 completed months.
- Reused exact-series opportunity cards; separate 6+6 estimate profile,
  source unverified, unknown coverage and no demand/ranking or production
  source activation. No raw data or acquisition client included.
- 64 focused unittest PASS (6 additional synthetic cases), compileall/diff
  PASS; local full pytest unavailable, hosted CI pending.

## Unreleased — M2-01 strict local historical CSV context (2026-12-21)

- Optional `--export-context` for the existing daily single-query CSV converter;
  bind exact input bytes, explicit country, query, declared settings and full
  completed date coverage. Reject gaps, duplicate rows and missing cells.
- Audit includes context and canonical output-bundle hashes, preserves censored
  values, and explicitly denies transport/settings attestation and ranking.
  No new collector, data request, dependency, or schema; legacy use preserved.
- 58 focused unittest cases PASS (seven additional tests), compileall/diff
  check PASS; full local pytest unavailable, hosted new-head CI pending.

## Unreleased — M2-01 unified research evidence in market cards (2026-12-21)

- Reused the existing evidence index and receipt verifier in
  `sources market-opportunities`, with explicit local observation bundle
  and consumed pilot date/optional State opt-in. Discovery and proposal
  use the same curated identity and research evidence without ranking.
- 20 market + 13 country unittest cases PASS; added end-to-end synthetic
  receipt/RSS integration test for hosted CI. No real collection,
  dependency or new editorial/source approval.

## Unreleased — M2-01 bounded temporal listing evidence (2026-12-21)

- Extended existing read-only market opportunity reports with a bounded
  1–30-day window, per-country date coverage, same-vs-distinct feed
  payload listing days, and curated historical owner-proposal review.
- No missing-day interpolation, cross-market identity guess, normalized
  score, consistent-demand conclusion, new collector or live request.
- 14 market and 13 country unittest cases PASS; hosted exact-head CI pending.

## Unreleased — M2-01 incremental audit and bounded RSS rehearsal (2026-12-21)

- Reconciled documentary references Biblr #197/#198 and AVP #41/#42
  within the existing MVP2 roadmap and gates.
- Two additional simulated transport tests verify BR/US-only GETs, no
  retries and partial failure handling with the existing collector.
  8 market and 13 country unittest cases PASS; no real capture, no
  dependency or production change. Hosted CI pending.

## Unreleased — M2-01 persisted market trends (2026-12-21)

- Added read-only market opportunity cards from existing Trends RSS
  observations, using the same canonical topic aliases and editorial evaluator.
- Up to two markets; deterministic identity ordering, latest exact snapshot
  per market, bounded rows, no inferred absolute demand or score.
- Six new and 13 existing focused unittest cases PASS. Full pytest not
  available locally; hosted CI pending. No live provider request.

## Unreleased — M2-01 receipt-only editorial review (2026-12-21)

- Added an offline summary for the existing one-shot receipt without geographic
  fixtures; uses the same editorial opportunity evaluator and distinguishes
  test subjects, curated links, missing signals and market uncertainty.
- No new collection, score, source homologation, dependency or publication.
  13 focused opportunity tests PASS; hosted full suite pending.

## Unreleased — M2-01 evidence projection (2026-12-21)

- Optional verified pilot receipt and local observation bundle in the existing
  country opportunity brief; canonical identity, exact-series comparability,
  explicit unknowns and bibliography separate from demand.
- No score, source approval, live collection or new dependency. Nine focused
  opportunity tests PASS; hosted full-suite CI pending.

## Unreleased — Source Ingestion Engine V1 and transversal audit (2026-12-19)

- PR #181 adds read-only orchestration for Google Trends RSS, registered Alerts RSS/Atom, GDELT DOC JSON and Wikimedia Pageviews REST.
- Restores Biblr's original seven-market Trends RSS default, including India and Japan; adds `ja` to the intelligence-query locale registry only.
- Uses the existing canonical `intelligence_registry.Observation` contract, append-only run/observation ledger and existing SourceRegistry/CanonicalTopicRegistry readiness.
- Removes GitHub repository search as irrelevant to Biblr editorial demand. No new dependency or cross-repository code copied.
- Adds India BigQuery Sandbox Top/Rising and region-inventory SQL; no live query/export performed.
- SIRO-001 was audited as an ICS documentation-only architecture reference, not a running search engine. ICS remains paused; PIA frozen/read-only; AVP governance-only.
- PR #181 CI runs #2365/#2366 stopped at `git diff --check` due trailing whitespace in new Markdown docs; no test assertion failure was reported. Docs cleaned; exact-head CI rerun pending. No scheduler, OAuth, cloud storage, deployment, live source collection, provider promotion, ranking or cost.

## Unreleased — BigQuery Sandbox read-only evaluation pack (2026-12-19)

- PR #178 MERGED at `fae707da4f96f08eccfb9c10ca7d80b3c710bd2d`; branch `docs/bigquery-trends-sandbox-readonly-001`, tested head `d9eafcb8ba5b8ebf0fb34c6efe33be0ce32eebbf`; PR CI #2352 SUCCESS (1,018 tests + 26 subtests; Authority Worker and Charon Windows PASS); post-merge CI #2353 SUCCESS.
- Checkpoint reconciliation PR #179 MERGED at `760db4eca7b005128063e77063d8966ea1193a82`; PR CI #2357 SUCCESS (1,018 tests + 26 subtests; all three jobs PASS); post-merge CI #2358 SUCCESS.
- Added Brazil-scoped, partition-filtered SELECT queries for region inventory, country-level Top/Rising terms and one-region Top/Rising terms, plus a no-card Sandbox runbook and provenance checklist.
- No live query/export or billing activation; no code, runtime, dependency, credential, database or cloud resource change. M2-01B remains blocked on real owner-run data; M2-01C NOT_RUN.

## Unreleased — real Wikimedia evidence replay (2026-12-19)

- Actual public CC0 response with capture metadata, exact SHA-256 and offline regression. Seven days processed; governed readiness denies all seven. No source promotion, score, provider activation or ranking.
- 43 focused tests PASS; compileall PASS; full local suite NOT_RUN; PR CI pending.

## Unreleased — offline GDELT media coverage bridge (2026-12-19)

- Local GDELT DOC 2.0 TimelineVolRaw daily importer, strict fixed request context and attribution, matching/monitored counts as distinct metrics, non-market ZZ, unknown coverage. No network, source promotion or ranking.
- 42 focused synthetic tests PASS; compileall PASS; full CI pending preparation.

## Unreleased — multi-source catalog and Wikimedia bridge (2026-12-19)

- Ten unverified candidate source rows; YouTube isolated. Offline per-article Wikimedia Pageviews daily adapter, request-window and provenance validation, missing-day counts and ZZ non-market sentinel blocked for scoring eligibility.
- 35 focused tests PASS and compile/catalog load PASS. Full CI pending; source access not homologated.

## Unreleased — offline Alerts observation bridge (2026-12-19)

- Shared bounded RSS/Atom parser, full XML DTD rejection and no silent truncation; local converter emits capture-day title membership with payload/series provenance and unknown coverage. No feed URL, entry key, article URL or summary fields emitted. Shared observation encoder.
- 28 focused tests PASS; compileall PASS; full CI pending preparation. Real sources unhomologated.

## Unreleased — offline Trends provenance bridge (2026-12-19)

- Shared CSV parser and local RSS/CSV converter to version 1 observations, with payload hash and export-scoped series. Missing/censored values and unknown coverage remain non-promotable. No new provider or state mutation.
- 21 focused tests PASS, compile and CLI smoke PASS; full CI pending at preparation.

## Unreleased — registry manifest preflight (2026-12-19)

- Carregamento local de manifestos versionados, limites, rejeição de chaves duplicadas, hash de entrada e preflight de observações; opção `topics report --registry-manifest` separa triagem legada não governada, não autoriza ranking.
- Protocolo transversal obrigatório documentado; 14 testes focados PASS, CI integral pendente.

## Unreleased — P0 Intelligence Registry (2026-12-19)

- Contratos offline para fontes, aliases canônicos em cinco idiomas e observações com proveniência; ausência de dados e ambiguidades explícitas. Nenhuma coleta, dependência adicional ou promoção automática.
- Sete testes unitários PASS; CI integral pendente.

## Atualização — Charon CLI e baseline CI (2026-12-17)

- Corrigida a ordem dos argumentos da decisão Charon no CLI; testes de regressão cobrem aprovação e revogação.
- PR #103 integrada à main (`6da4b1663219303078ff849592626859ebfa11cf`).
- CI do HEAD `bbe3b09b955059fad9888ce1ba41564ca39497ee`: 740 testes PASS em 28,00 s; duas demos sintéticas PASS, com gate humano e publicação DRY_RUN.
- Ambiente medido: Ubuntu 24.04.5, Python 3.12.16, FFmpeg/FFprobe 6.1.1.
- `compileall`, `doctor` e homologação Windows permanecem NOT_RUN; não representam homologação local completa.
- Autoridade externa Charon permanece fail-closed e depende da Issue #104; nenhuma chamada TTS ou serviço pago foi ativado.



## Atualização — revisão humana de fontes (2026-12-17)

- Adicionado ledger append-only `research_source_reviews`, separado da avaliação automática de suporte textual.
- Cada decisão humana (`VERIFIED`, `REJECTED`, `REVIEW_REQUIRED`, `INACCESSIBLE`) registra revisor, justificativa, timestamp, perfil e hash do conteúdo da fonte.
- A revisão não altera o registro de ingestão nem promove automaticamente `verification_status`; a proveniência original permanece preservada.
- O contexto e o manifesto do roteiro passam a expor `source_review_gate` e a decisão de revisão por fonte. Fontes cuja decisão humana mais recente seja `REJECTED` deixam de fornecer claims ao roteiro.
- Ausência de revisão mantém o gate em `PENDING`; avaliações `DIRECT` continuam significando apenas suporte textual, não autoridade da fonte.
- Cobertura automatizada adicionada para decisões, histórico append-only, rejeição de fontes e manifesto de rastreabilidade. Homologação depende da CI do novo HEAD.

# Changelog

## Unreleased — Research Intelligence e perfis editoriais

- Adiciona `research ingest-url` para capturar uma URL pública curada com confirmação explícita de rede, proteção SSRF/redirecionamentos/bytes, hash SHA-256, chunks determinísticos e estado inicial `UNVERIFIED`, sem chamadas LLM.
- Adiciona `research ingest-manifest` para capturar até 20 URLs curadas de um JSON validado integralmente antes da rede; inclui chave de fonte, SHA-256 do manifesto, IDs determinísticos, falhas isoladas e relatório JSON com proteção contra sobrescrita acidental.
- Corrige o limite HTTP para contar todos os redirecionamentos, inclusive repetições do mesmo destino; adiciona testes de regressão para captura em lote, validação prévia, confirmação de rede e relatório persistido.
- Documenta a captura curada das seis fontes iniciais do DSS001, os limites de acesso dos capítulos Oxford e o runbook de revisão humana.
- CI push/pull-request no HEAD `06d4dd92f2fdde9c7d428a4755ac4072062d7fdc`: **673 testes PASS em 16,80 s**, ambos SUCCESS, incluindo changelog e runbook atualizados.
- CI do HEAD de código `a0ff048ac22ead6f9f8d37c8d04f88b8cf8ff528`: **667 testes PASS em 26,13 s**; HEADs documentais posteriores ainda exigem CI própria.
- Adiciona perfis editoriais versionados e isolamento persistente de fontes/evidências no Research Store.
- Adiciona descoberta web limitada e o comando research run, que orquestra planejamento LLM, captura HTTP(S), ingestão, extração e avaliação; fontes permanecem UNVERIFIED.
- Conecta claims com suporte DIRECT ao roteiro segmentado e gera manifesto de rastreabilidade por seção.
- Permite pesquisa automática dentro do estágio ROTEIRO somente com auto_run, allow_network e allow_llm explicitamente habilitados; tentativas são persistidas para evitar repetição inadvertida.
- Adiciona ingestão local/web de PDF com dependência opcional `pypdf`, validação de assinatura, limite de 500 páginas/2 milhões de caracteres e rejeição de PDFs criptografados ou sem camada textual.
- Preserva marcadores de página nos chunks de evidência com locadores PAGE; PDFs digitalizados ainda exigem OCR externo futuro.
- Mantém perfis History/Science em draft e revisão humana obrigatória. CI anterior: 608 testes PASS no SHA `1a4cca5`; commits posteriores aguardam nova execução.


## Unreleased — Integridade WAV do PR #79

- Bloqueia WAV PCM com contagem `fact` divergente, incompleta ou duplicada antes da publicação do master e do sidecar.

## Unreleased — Nona rodada do PR #79

- Serializa emissão, revogação e início no SQLite compartilhado do gateway sintético.
- Recusa WAV Charon truncado ou inconsistente antes de gerar e publicar o master.

## Unreleased — Oitava rodada do PR #79

- Confere escopo e vigência da aprovação Charon na emissão e no uso do ticket do gateway.
- Limita o áudio Charon a 30.000.000 bytes na recepção, persistência e processamento.
- Valida reinício do gateway sintético em processos separados com estado SQLite persistente.

## Unreleased — Sétima rodada do PR #79

- Charon exige que a autoridade ordene atomicamente o início do envio e a revogação. Tickets ficam vinculados à operação e ao escopo.
- Respostas incertas do gateway preservam a tentativa financeira para reconciliação, sem reenvio automático.

## Unreleased — Sexta rodada do PR #79

- Verifica a continuidade da procedência Fish/Chirp em uma autoridade independente do backup local.
- Exige decisão Charon ativa na mesma autoridade, com revogação terminal por pin. Operações ficam bloqueadas sem um adapter provisionado.

## Unreleased — Quinta rodada do PR #79

- Bloqueia capturas quando o histórico SQLite falta ou diverge da autoridade da biblioteca.
- Exige autorização humana Charon separada da ficha e veta promoção de direitos por journal.

## Unreleased — Quarta rodada do PR #79

- Protege o WAV e a transcrição canônicos do Charon durante recuperação de journals.
- Impede nova reserva de uma cena já comprometida em execução interrompida, mesmo se o hash mudar.
- Reporta falhas de integridade do ledger de procedência por captura e preserva relatórios parciais.

## Unreleased — Segunda rodada do PR #79

- Valida e registra a versão da tarifa Fish na reserva e revalida o contexto de voz antes de cada despacho.
- Exige evidência externa aprovada para procedência e registra vínculos imutáveis de captura.
- Isola métricas inválidas no benchmark e registra a recuperação manual de reservas interrompidas.

## Unreleased — Correções HIGH do PR #79

- Vincula a tarifa Fish vigente ao modelo efetivo e preserva a reserva conservadora por episódio.
- Exige evidência local revisada para capturas Fish e Chirp e vincula auditoria e direitos do perfil m-documentario-45 à identidade e à referência.
- Limita e normaliza as cópias do benchmark, separa origem revisada de origem desconhecida e registra comprovantes TTS idempotentes no SQLite.

## Unreleased — Voice Lab multiprovedor

- Integra Fish Audio e Google Cloud Chirp ao pipeline condicionado aos gates de voz, com credenciais, cache, custos estimados e origem dos artefatos registrados.
- Mantém transporte remoto bloqueado e adiciona benchmark offline de capturas autorizadas.

## Unreleased — Proteções de integridade do Voice Lab

- Serializa e recupera a atualização das fichas JSON/YAML, com substituição segura de arquivos e rejeição de destinos redirecionados.
- Vincula o render ao áudio verificado no manifesto e bloqueia execuções concorrentes do mesmo episódio, inclusive com cache integral.

## Unreleased — Auditoria final Charon

- Protege a referência e a transcrição contra substituição durante a seleção Charon; atrela a auditoria ao digest da referência.
- Integra o orçamento cumulativo existente em SQLite e documenta a evidência Windows do proprietário.

## Unreleased — Configuração e homologação Charon

- Adiciona inspeção somente leitura das fichas e do WAV Charon por SHA-256, contrato PCM e compatibilidade de encoding.
- Adiciona configuração explícita e valida o vínculo Charon sem substituir o perfil documental independente.

## Unreleased — Integridade do Voice Lab

- Sela a referência vocal por SHA-256 na seleção e verifica o arquivo antes da preparação. Perfis legados sem digest exigem revisão explícita.
- Invalida cache de narração por referência e parâmetros efetivos. Preserva arquivos anteriores e registra falhas do provedor sem propagar conteúdo sensível.
- Bloqueia o transporte TTS remoto do Voice Lab enquanto não houver autorização de produção.

## Unreleased — Matriz de rastreabilidade do CVI-19

- Criada matriz provisória das 19 cenas para orientar a substituição dos placeholders por referências específicas.
- Registradas ressalvas de que a matriz ainda exige verificação frase a frase e não altera/revalida a aprovação humana do storyboard revisado.

## Unreleased — Auditoria factual e documental do DSS001

- Corrigida a URL do jarro de Qumran do Metropolitan Museum em quatro artefatos documentais.
- Adicionado relatório de auditoria preliminar com ressalvas sobre o relato da pedra, identificação de papiro nos prompts CVI-19, rastreabilidade das fontes e procedimentos de conservação.
- Preservada sem alteração a cópia CVI-19 já submetida à decisão humana; correções de prompt e referências exigem nova versão e revisão humana.
- Nenhuma mídia ou alteração de runtime foi executada.

## Unreleased — Revisão editorial do recorte CVI do DSS001

- Registrada a decisão humana REQUER AJUSTE para as cenas 1, 8, 10, 11 e 19.
- Versionada uma cópia do recorte de 19 cenas com cinco composições e prompts revisados, preservando os originais e o gate de aprovação.

## Unreleased — CI sintético isolado

- O check obrigatório `testes` executa a suíte completa e duas demos sintéticas em namespace sem rede, com verificação do gate humano e dos arquivos rastreados.

## Unreleased — Triagem do Diretor de Arte

- Adicionado `review-art`, inspeção offline de storyboard para repetição, conflito de plano, risco histórico e dependência de referência visual.
- A triagem identifica recorrências distantes e campos incompletos separadamente, com relatório em DRY_RUN e hash da entrada.

## Unreleased — CVI híbrido V1.2 e estabilidade

- Recuperado o classificador contextual, o resolver semântico auditável e o fixture DSS001 de 19 cenas.
- Endurecida a validação de descrições, o fallback visual e o isolamento de respostas brutas do cache do storyboard.
- A reconstrução exige episódio explícito, preserva o roteiro e respeita o gate humano.
- Ctrl+C registra CANCELLED e encerra o lote. A reinicialização de compliance invalida revisões antigas após alterações de conteúdo.

## Unreleased — Referência de voz para produção

- O Voice Lab valida que o áudio de referência pertence à pasta do perfil antes de preparar a narração.
- O guia de produção registra Gemini Charon e os pré-requisitos da simulação de custo.

## Unreleased — CVI V1.2 local status and Charon voice profile documentation (2026-12-10)

- Atualizado HANDOFF com o estado observado do CVI Híbrido V1.2 no worktree local, distinguindo explicitamente código ainda não publicado de conteúdo já versionado.
- Registrados os resultados locais apresentados: suíte `uv run pytest -q` PASS; reconstrução do storyboard DSS001 PASS; roteiro preservado pelo mesmo SHA-256; 19 cenas, 14 descrições aceitas e 5 rejeitadas.
- Documentado o perfil `m-documentario-charon` (Gemini/Charon), preset, formato master e parâmetros de pós-processamento em `docs/VOICE-PROFILE-CHARON.md`.
- Preservada a distinção entre aceite das condições do Gemini API Free Tier e direitos de uso da voz (`pending_verification`).
- Ficha JSON integral, WAVs, amostras e workspace não foram adicionados ao Git. Nenhuma chamada TTS real, geração paga, aprovação de DSS001 ou publicação foi executada.
- Versão do pacote permanece 0.3.0; esta atualização é documental.


## Unreleased — Voice Lab consent and rights separation (2026-12-10)

- Separados os gates de aceite de tratamento de dados do Gemini API Free Tier e comprovação de direitos de uso da voz.
- A preparação de voz Gemini exige registro documental de aceite; esse registro não libera nem substitui direitos de voz.
- Direitos de uso continuam exigindo confirmação explícita, evidência e revisor.
- Adicionados testes offline para aceite ausente, independência entre gates e validação de evidência.
- Nenhuma chamada TTS, geração paga ou alteração no perfil local Charon foi executada.

## Unreleased — DSS001 source consolidation (2026-12-10)

- Propagadas para `roteiro.json` as referências específicas do storyboard ao gancho, às seis seções e à conclusão.
- Adicionada ao `roteiro.md` uma seção de fontes editoriais organizada por trecho.
- Regenerada `AUDITORIA-STORYBOARD.txt` diretamente dos 27 registros atuais de `storyboard.json`, removendo referências genéricas obsoletas.
- Alterações exclusivamente documentais; nenhuma geração de imagem, chamada paga, aprovação de episódio ou publicação foi executada.

## Unreleased — Repository Governance (2026-12-07)

- Adicionada política de versionamento SemVer; versão declarada do pacote permanece 0.3.0, sem tag ou release criada.
- Adicionado roadmap geral de engenharia para separar backlog do plano histórico SDD do MVP.
- Registrada auditoria de branches: 24 branches sem commits exclusivos em relação à main e uma branch divergente com dois documentos exclusivos.
- Documentada política recomendada de PR/CI e proteção da main; proteção remota permanece pendente (protected=false).
- Atualizado HANDOFF com o estado do CI na main após o PR #23. A contagem exata de testes não foi recuperada e não é presumida.
- Alterações exclusivamente documentais; nenhum código de runtime ou dependência alterado.


## Unreleased — Audio Post-Production Engine

- Documentada a arquitetura do Audio Post-Production Engine.
- Definida a separação entre Voice Lab, processamento de áudio e Audio Quality Gate.
- Planejados análise, equalização, compressão, de-essing, loudness e comparação A/B.
- Definida integração com Observer/Budget.
- Preservação obrigatória do áudio original.
- Implementação ainda não iniciada.




## Proposta arquitetural 0.4.0 — RAG, qualidade editorial e segurança (2026-12-02)

- Documentada extensão arquitetural para fontes rastreáveis, citações por afirmação e recuperação local avaliável.
- Definido Content Quality Gate com dimensões independentes: qualidade, credibilidade e ética.
- Especificada ampliação de métricas reutilizando `vbp/obs.py` e `vbp/budget.py`.
- Especificada fronteira de filesystem/sandbox para ingestão, extração e gestão de artefatos.
- Auditoria identificou capacidades já existentes em observabilidade, orçamento, procedência de assets, compliance, aprovação humana e bundles de evidência; a proposta evita duplicá-las.
- Esta é uma entrega documental: nenhum código de produção foi alterado e nenhuma integração RAG foi declarada implementada.

## Baseline de auditoria — 2026-12-02 (sem alteração de versão)

- Reexecutada a suíte do ZIP recebido: 85 testes PASS.
- `vbp doctor`: FFmpeg, FFprobe, Pillow, workspace e renderer builtin PASS; Gemini sem chave; configuração local e endpoint LLM local NOT_RUN.
- Demo E2E: gate humano bloqueou a primeira execução como esperado; aprovação simulada no ambiente isolado da demo permitiu renderização e conclusão DRY_RUN.
- Nenhuma integração externa paga, OAuth ou publicação real foi executada.
- HANDOFF e README atualizados para refletir o baseline observado; nenhuma funcionalidade de produção foi alterada.

## 0.3.0 — Engine Registry e plugins de renderização (2026-12-02)

- Criado contrato versionado de renderer (`vbp.renderers` API 1) com `validate`, `estimate`, `render` e `probe`.
- FFmpeg permanece como renderer nativo e padrão; a implementação de renderização existente foi preservada.
- Adicionada descoberta de plugins Python por entry points (`vbp.renderers`) com allowlist explícita.
- Adicionado `vbp renderers` para listar engines nativas e plugins instalados.
- A etapa RENDER agora executa preflight, registra engine/versão/estimativa e valida o MP4 por probe antes de marcar PASS.
- Artefatos retornados fora da pasta do episódio são bloqueados.
- Three.js, HyperFrames e Blender documentados como alvos de integração; não são apresentados como plugins instalados.
- Verificação: 75 testes offline PASS; demo ponta a ponta PASS após parar no gate humano e aprovar somente no fluxo isolado da demo; `vbp renderers` lista FFmpeg como engine builtin; `vbp doctor` confirma FFmpeg/FFprobe/renderer (chave Gemini ausente, integração externa NOT_RUN).

## 0.2.4 — Estimativa de custo TTS por unidade real (2026-12-02)

- Gemini 3.8 Flash TTS agora estima áudio por duração aproximada e inclui o componente de tokens de texto, em vez de tratar a cobrança como caracteres.
- Atualizados os preços configuráveis de referência para Gemini, Fish Audio Drama 3 e ElevenLabs v4 conforme páginas oficiais consultadas em 02/12/2026; preços permanecem configuráveis e sujeitos a alteração.
- Adicionado teste para o lote de 10 perfis × 3 provedores: 30 chamadas DRY_RUN, teto de US$ 5 e bloqueio quando o limite de chamadas é 29.
- Verificação: 69 testes offline PASS; Voice Lab DRY_RUN com 30 chamadas planejadas e estimativa US$ 0,246084; nenhuma chamada paga executada.


## 0.2.3 — Demo, compliance e validação operacional (2026-12-02)

- Corrigido o gerador determinístico da demo para respeitar a tolerância de duração do roteiro de um minuto.
- Adicionado teste de regressão para validar a duração do roteiro de demonstração.
- Atualizado o preflight com exemplos oficiais de divulgação de conteúdo sintético do YouTube e rotulagem da Meta.
- Verificadas 67 rotinas de teste offline; demo E2E concluída com gate humano na primeira execução e render PASS após aprovação simulada apenas no ambiente de demo.
- Voice Lab validado em DRY_RUN com 30 chamadas planejadas; nenhuma chamada paga executada.


## 0.2.0 — 2026-11-27
Correções:
- Áudio e imagem antigos eram reaproveitados depois de o roteiro mudar; agora o cache é por conteúdo (o velho vai para `_antigos/`).
- Clipes eram reaproveitados mesmo mudando resolução ou movimento.
- Rodar `--live` de novo podia reenviar o mesmo vídeo.
- Resposta de LLM reprovada ficava no cache e travava as execuções seguintes.
- `demo` falhava na segunda execução; `init` quebrava sem `.env.example`.
- JSON do LLM em formato inesperado derrubava a etapa; Telegram aceitava episódio inexistente.
- CI ficava em subpasta (e fora do repositório); agora está em `.github/` na raiz.
- Restaurados `.gitignore` e `.env.example`.

Novidades:
- Dicionário `[pronuncia]` e campo `pronuncia` por cena (só para a voz).
- `licencas.csv` por episódio; `--live` bloqueia mídia externa sem licença ou com NC/ND.
- Referências e créditos entram na descrição por código; `--publicar-em` é validado.
- Trava de tema repetido (`--forcar` para ignorar).
- Provedor de voz opcional `edge` (NOT_RUN).
- 50 testes offline.

## 0.1.0 — 2026-11-26 (protótipo)
- Pipeline completo pauta → roteiro → storyboard → gate humano → imagens → narração → render → publicação (DRY_RUN).
- Camada de LLM portátil com fallback, circuit breaker, cache e orçamento.
- Validação determinística de roteiro e de referências bíblicas (66 livros).
- Storyboard por regras de enquadramento com explicação por cena e ficha de personagens.
- Aprovação selada por SHA-256; ajuste humano vira feedback; Telegram opcional.
- Render ffmpeg com movimento por plano, legenda embutida e thumbnail.
- Observabilidade (run_id, eventos JSONL/SQLite, run_summary, explain, doctor) e documentação SDD/handoff.
- 34 testes offline + CI no GitHub Actions.

## 0.2.1 — 2026-12-02

- O limite de tempo agora é conferido antes e depois de cada etapa, inclusive operações locais sem LLM.
- A configuração do orçamento rejeita valores negativos, tipos inválidos e custos não finitos.
- Respostas HTTP de provedores LLM são limitadas a 2 MB.
- A documentação explicita que explainability registra critérios e evidências, não cadeia de pensamento privada.
- Adicionados testes para limites inválidos e orçamento de tempo fora de chamadas LLM.


## 0.2.2 — Governança editorial, Voice Lab e evidências

- Adicionado contrato `biblr.event.v1` validado antes da persistência de eventos.
- Adicionado checklist de compliance com evidências e aprovação vinculada ao hash.
- Publicação LIVE bloqueada sem aprovação de compliance quando a opção está habilitada.
- Adicionada biblioteca de dez perfis PT-BR e adaptadores TTS Gemini, Fish Audio e ElevenLabs.
- Geração de amostras é DRY_RUN por padrão; chamadas reais exigem preço configurado, chave e `--live`.
- Adicionados contratos e testes para os novos fluxos.

- Adicionado check obrigatório de atualização de políticas na revisão de compliance.
- Adicionados prompts de pesquisa de políticas e sistema visual anti-slop com POV/CTA contextual.

- Adicionado registro de procedência de ativos com hash, licença, origem e validação antes da aprovação de compliance.


## Unreleased — Voice Lab / pipeline

- Integra ElevenLabs ao estágio NARRACAO usando um perfil Voice Lab auditado, selecionado e com evidência de direitos.
- Adiciona `--tts-live` separado de `--live`, para que autorização de TTS pago não implique autorização de publicação.
- Aplica teto de custo estimado e limite de chamadas antes de qualquer requisição; cache por hash evita cobranças repetidas.
- Invalida auditoria, referência e confirmação de direitos quando o voice ID de um perfil é alterado.
- Registra sidecar de proveniência por cena; custo permanece marcado como estimado/não confirmado.

## BIBLR ENTERPRISE ARCHITECTURE

- Adicionada documentacao da arquitetura empresarial.
- Definidos departamentos e governanca de agentes.
- Documentadas permissoes, infraestrutura hibrida e seguranca.
- Adicionado roadmap empresarial.
- Nenhum codigo de producao alterado.

## Unreleased — Qualidade editorial e cinematográfica (2026-12-04)

- Planejadas extensões para avaliação anti-slop, Design System operacional e direção cinematográfica estruturada.
- Definidas ADRs 013–016 como diretrizes aprovadas; implementação permanece pendente.
- Criado `CINEMATIC-QUALITY-STANDARD.md` como padrão proposto.
- Preservados o orquestrador supervisionado, os gates humanos, Bounded Efficiency e Explain Observability existentes.
- Nenhuma alteração de código, stack, configuração de produção ou dependência foi incluída.


## Unreleased — PR #79 Voice Lab multiprovedor (2026-12-16)

- Sincronizada a branch com `main`; CI de push e pull request aprovados no HEAD final `8bbae4e` (**586 testes PASS**).
- Registradas as correções e regressões dos achados da terceira auditoria nas rodadas posteriores, incluindo integridade da recuperação Charon, bloqueio de reenvio de cena comprometida e isolamento de falhas do ledger no benchmark.
- PR permanece sem merge até revisão independente por terceiro. Backend externo de autoridade, TTS real, Windows nativo, faturamento e licenciamento permanecem NOT_RUN; nenhum transporte pago foi liberado.


## Unreleased — Trend Intelligence rebased sobre Research Intelligence

- Recupera o módulo Trend Intelligence da PR #56 sobre a main atual, sem mesclar a branch divergente antiga.
- Integra coleta Google Trends RSS por mercado, importação de histórico CSV, ranking editorial transparente e comandos CLI `trends collect/import-history/report/status`.
- Reutiliza o SQLite `State` existente; não cria banco paralelo, não chama LLM, não cria episódios e não publica conteúdo.
- Mantém limitações do RSS e da série histórica explícitas; ranking é sinal preliminar e exige revisão editorial.
- Validação desta revisão depende da CI da branch rebased; RSS real permanece sujeito a homologação de rede.


## Unreleased — Alert Intelligence V1

- Adiciona intake curado de RSS 2.0/Atom para monitoramento de sinais editoriais, reutilizando SafeWebFetcher e SQLite existentes.
- Registra execuções, entradas e importações de forma append-only; deduplica por feed e GUID/ID/URL; redige URLs dos feeds.
- Importação explícita captura artigo para Research Store e mantém fonte `UNVERIFIED`; revisão humana continua obrigatória.
- Sem LLM, serviço pago, publicação ou agendamento automático. CI pendente.


## Unreleased — Charon external authority (2026-12-17)

- Added Cloudflare Worker + SQLite-backed Durable Object reference backend for monotonic authority, append-only streams, CAS, pinned approval evidence, one-use dispatch tickets and durable operation states.
- Added fail-closed Python HTTPS adapter, exact approval/evidence byte pinning, local-only credential generation and read-only operation status CLI.
- Added synthetic Node/pytest coverage, Windows-native adapter tests and Wrangler dry-run/SQLite smoke validation in CI.
- Cloudflare deployment, secrets provisioning, Google OAuth and TTS remain NOT_RUN. Both TTS gates stay disabled; no paid synthesis or automatic retry is enabled.


## Unreleased — Charon external authority (2026-12-17)

- Added Cloudflare Worker + SQLite-backed Durable Object reference backend for monotonic authority, append-only streams, CAS, pinned approval evidence, one-use dispatch tickets and durable operation states.
- Added fail-closed Python HTTPS adapter, exact approval/evidence byte pinning, local-only credential generation and read-only operation status CLI.
- Added synthetic Node/pytest coverage, Windows-native adapter tests and Wrangler dry-run/SQLite smoke validation in CI.
- Cloudflare deployment, secrets provisioning, Google OAuth and TTS remain NOT_RUN. Both TTS gates stay disabled; no paid synthesis or automatic retry is enabled.

## Unreleased — Source Ingestion Engine checkpoint (2026-12-19)

- PR #181 remains open; exact-head CI is not green. Two jobs pass; test job has one failure in market-limit validation order (1,033 passed, 26 subtests passed).
- Next: validate requested-market count before curated locale mapping, preserve both guards, rerun exact-head CI; do not merge before all required checks pass.
- Checkpoint: [SOURCE-INGESTION-CHECKPOINT-2026-12-19.md](docs/temas-e-fontes/SOURCE-INGESTION-CHECKPOINT-2026-12-19.md).

## Unreleased — Trends market-limit validation (2026-12-20)

- Fixed PR #181 validation order: enforce the existing requested-market cap before checking curated locale support; both checks still run before network use.
- Removed trailing spaces in the previous checkpoint that blocked the PR-wide diff check.
- Local suite: 1,034 passed, 26 subtests passed. Exact-head CI pending. No live data collected or sources approved.

## Unreleased — Benchmark gratuito de fontes (2026-12-20)

- Documenta [o recorte Brasil, pt-BR, duas pautas e controles do piloto](docs/planos-antigos/M2-01B-FREE-SOURCE-BENCHMARK.md).
- Avalia Wikimedia Pageviews e GDELT DOC sem coleta nova; cota operacional DOC ainda não verificada. Nenhuma mudança de runtime ou integração em nuvem.

## Unreleased — Plano e replay offline de busca (2026-12-20)

- Adiciona sources pilot-plan: dois temas, duas fontes e janela fixa de 14 dias UTC, com hashes reproduzíveis.
- Replay opcional limitado a quatro leituras locais e duas por fonte, sem duplicatas nem rede; separa falhas, lacunas e observações válidas.
- Suite Python local: 1.045 aprovados e 26 subtestes aprovados. Nenhuma fonte promovida.

## Unreleased — Trava durável do piloto de fontes

- Adiciona reserva transacional e bloqueio por autorização, duplicação, cadência, teto ou tentativa anterior sem resolução.
- A trava não foi conectada ao transporte real. 1.066 testes e 26 subtestes aprovados. Nenhum gasto ou chamada externa.

## Unreleased — Integração simulada do piloto e aceite editorial

- Integração interna da reserva de cota ao cliente HTTP sem redirects ou retries,
  testada com handler HTTPS simulado e conversores existentes. Sem coleta real.
- Requisito aprovado: conselheiro editorial de duas vias, comparação, decisão
  e aprendizado mínimo; automação avançada futura. Coleta continua prioritária.
- Testes focalizados 56 PASS; suíte completa 1.075 testes + 26 subtestes PASS (pytest 9.2; um aviso de depreciação não bloqueante); CI pendente.

## Unreleased — Confirmação da rodada RSS por mercado (2026-12-21)

- Vincula a projeção ao resultado exitoso e ao ID exato da captura da
  chamada, evitando contar dados antigos em caso de falha ou colisão temporal.
- Confirma a correspondência local dos registros canônicos do país/dia/payload,
  distinguindo deduplicação de falha; resumo sanitizado por mercado no
  resultado e no ledger de ingestão. Não atesta transporte nem demanda.
- Quatro regressões sintéticas adicionais. Sem dependência, consulta externa,
  nova tabela ou mudança de permissões.

## Unreleased — Descrição comparável de interesse histórico

- Acrescenta perfil descritivo ao contrato de evidência existente:
  histórico relativo de uma única exportação, duas janelas iguais em
  períodos (14 dias, 4 semanas ou 6 meses cada), medianas, picos,
  frequência de índice zero/positivo e idade da janela.
- Sem comparação quando há lacunas, valores censurados, série curta
  ou métrica não aplicável. Não confunde índices com buscas absolutas,
  tendência de RSS com demanda ou repetição com consistência comprovada.
- Três regressões sintéticas usando conversor CSV e cartões existentes.

## Unreleased — Múltiplos bundles históricos em um parecer

- `--observations` aceita até quatro arquivos v1 locais, 500 linhas totais,
  com proveniência distinta por bundle e série. Entrada única compatível.
- Rejeita duplicação de bundle/identidade de exportação; não mistura escalas,
  nem preenche lacunas. Reusa índice comum de evidências.
- Quatro regressões sintéticas adicionais; nenhum novo provedor ou consulta.


## 2026-12-22 - MVP2 cinematic direction

- Optional scene direction and image prompt integration.
- Seven smooth camera motions with backward compatibility.
- 110 focused tests passed; synthetic Full HD render verified.
- Artistic qualification and operational integration pending.


## 2026-12-23 - MVP2 native hybrid pilot

Implemented roadmap 09.06 initial integration. Local hybrid render PASS; 58 targeted tests passed after final fixes. Full suite before final fixes: 1858 tests and 183 subtests passed. Final CI pending. See docs/checkpoints/MVP2-NATIVE-PILOT-INTEGRATION-2026-12-23.md. Next: approved route-to-asset binding (09.05).

- MVP2: Added review-only native route binding with exact single-use authorization and physical asset revalidation. No production or publication authorization.
### 2026-12-23 — MVP2: integração experimental audiovisual Windows–Colab

Executor reutilizável LTX T2V implementado com workers T5 e LTX isolados, cache persistente, controle de duplicidade, validação técnica e pacote de retorno.

Evidências: 61 testes direcionados aprovados, execução integrada PR337-T2V-003 com código de saída zero, LOCAL_TECHNICAL_PASS no Windows e SHA-256 idêntico ao resultado manual PR337-T2V-002.

Checkpoint: docs/checkpoints/MVP2-COLAB-AUDIOVISUAL-EXECUTION-2026-12-23.md.

Próxima ação: concluir regressão completa e CI, encerrar a integração experimental T2V e avançar para LTX I2V.

Homologação artística, direitos comerciais, recuperação em ambiente novo e autorização de produção permanecem pendentes.