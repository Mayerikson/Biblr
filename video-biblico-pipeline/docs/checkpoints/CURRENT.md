## 30/12/2026 — MVP7 etapa 2: três jeitos de contar e ângulo do autor (em revisão)

BIBLR-MVP7-PRODUCT-001 · IN-SCOPE · R$0. O motor escrevia todo roteiro nos mesmos 13 passos. Agora aceita `misterio` (padrão, pedido ao modelo idêntico ao anterior), `mito` e `analogia`, mais um ângulo opcional do Founder. Guia: [MOTOR.md](../mvp7/MOTOR.md). Verificado: testes automáticos do motor, da retenção e a suíte completa. NOT_RUN: modelo real, voz, render e nota. `independent: false`. Rollback: reverter a mudança. Próxima ação única: gerar um vídeo de animal com cada jeito e pedir as notas ao Founder.

## 30/12/2026 — MVP3 encerrado como PARTIAL, absorvido pelo MVP7 (documental, em revisão)

[Encerramento e aprendizados](../mvp3/MVP3-CLOSURE-2026-12-30.md). BIBLR-MVP3-ENGINE-001 encerrada por decisão do Founder; efetiva no merge. Sessões 00 a 08 integradas; 09 a 14 passam às etapas 1, 2 e 4 do MVP7. Checklist de qualidade levado ao [escopo do MVP7](../mvp7/MVP7-PRODUCT-SCOPE.md). Só documentos mudaram; MVP4 intacto; R$0. NOT_RUN: render, voz, celular. `independent: false`. Rollback: reverter a PR. Próxima ação única: Founder dar nota à segunda versão do vídeo na #413.

## 29/12/2026 — M4-05 optional phase and occlusion QA (code PR in review)

FD-017 ACTIVE/P0 · IN-SCOPE · WIP=1 · R$0. Founder authorized one isolated offline QA increment in response to the prior explicit proposed phase/occlusion implementation; remaining original balance previously confirmed, actual cumulative time UNKNOWN, stop at five accumulated Founder hours or 30 Dec (first reached). AVP #137 main 83b4f973996fa274d134218d3068578abb35bfbc, CI 52531572932 SUCCESS; Biblr #409 main 2cb9b42ed378ccfdcb5c464225062ae0adbb5a25, CI 52457905561 SUCCESS. New opt-in phase-aware observation audit wraps existing v1 unchanged; binds exact plan/phase/evidence/annotations, rejects premature absence, unsupported occluder, reappearance and cumulative upward reversal during declared descent, and distinguishes witnessed expected occlusion from missing object. 24 new + 70 baseline focused unittest PASS; full local pytest NOT_RUN (unavailable). No media, runtime, provider, GPU, dependency, incremental spend, artistic acceptance, or milestone promotion; H6 retrospective evidence unpaired, original manifest/provenance/rights/authority/cost UNKNOWN. M4-05 OPEN, 5/12 formal milestones, 0/4 full videos. Founder review and exact-head CI before merge; no automatic retry or generation. [Evidence and portable prompt](../mvp4/M4-05-CINEMATIC-CONTROL-CHECKPOINT-2026-12-28.md).

## 29/12/2026 — M4-05 ground contact and rolling previs (code PR in review)

FD-017 ACTIVE/P0 · IN-SCOPE · WIP=1 · R$0. R5 editorial APPROVED, H5 genuine local proof technically PASS but artistic 3.8/5 REJECTED (sliding/floating); AVP #136 merged and main CI SUCCESS, subsequent feedback preserved in its PR comment. New offline extension reuses the cinematic plan, native trajectory and transversal #110/#111 methods: circle/oval support, coupled roll and displacement, ground clearance, anchor/terminal checks and numerical slip counterexamples. 23 new + 47 existing focused unittest PASS; no new media, runtime, dependency, inference, GPU or spend. Fixture-only; no real pixel calibration, fall simulation, artistic approval or milestone advance. See [checkpoint](../mvp4/M4-05-CINEMATIC-CONTROL-CHECKPOINT-2026-12-28.md). Next: exact-head CI and Founder merge; no automatic render or retry. Original limits unchanged.

## 29/12/2026 — M4-05 observation gate against cinematic plan (code PR in review)

FD-017 ACTIVE/P0 · WIP=1 · R$0 · no runtime changes. [Evidence and resume](../mvp4/M4-05-CINEMATIC-CONTROL-CHECKPOINT-2026-12-28.md). #407 integrated `fffea741434a914e95aad75c7360c907c93bad04`, PR/main CI SUCCESS. New offline gate: 15 new + 32 existing tests PASS; preserved real contact sheet manually annotated 18 duplicate samples / 26 reviewed, 2 uncertain; BLOCKED/UNPAIRED, no automated detection or artistic acceptance. R5 editorial pending, 5/12 (41.7%), zero full videos accepted. Next action: exact-head CI and Founder review/merge; no new media until existing explicit gates.

## 29/12/2026 — M4-05 cinematic control preflight (code PR in review)

FD-017 · ACTIVE/P0 · IN-SCOPE · WIP=1 · R$0. See [cinematic checkpoint](../mvp4/M4-05-CINEMATIC-CONTROL-CHECKPOINT-2026-12-28.md). R5 original recovered privately, 76/94 words, technical PASS with exact-main validator; editorial PENDING. New isolated lab reuses storyboard, timeline and existing trajectory interpolation: 14 new + 18 baseline unittest PASS, 1,440 synthetic planned frames, no media/actual focus/physical acceptance, all routes BLOCKED. 4.4 rain subshot only; failed seed/transition tests preserved. 5/12 (41.7%), M4-05 OPEN, 0/4 complete videos. No new API/GPU/render, no runtime or prior MVP changes. Original five-hour/30 Dec stop rule unchanged, actual cumulative time UNKNOWN. Next action: review exact-head CI/diff and Founder decides merge; no generation or automatic advancement.

## 2026-12-28 — MVP4 M4-05 · reservas OpenAI e benchmark offline (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE, autorização Founder delimitada. [Especificação, contraprovas, evidências e prompt portátil](../mvp4/M4-05-TASK-FAILOVER-QUALIFICATION.md). AVP #127 integrada `9cfe05b2a44d608a0ea79f972fd1cb110a34165b`, CI 52304822972 SUCCESS; Biblr #402 integrada `9af662fc0133012c135bcdfb715a5c92b7311a87`, CI 52303445273 SUCCESS. Inventário 6/10 credenciais presentes, duas OpenAI distintas; duas consultas de catálogo manuais HTTP 200/95 modelos cada (relato Founder, independent: false; IDs, créditos independentes e fatura UNKNOWN). Qualificação exclusivamente sintética, reutiliza benchmark/parser, Budget, planner e gate #401; catálogo exato vigente, limite de conclusão, JSON, comparação por tarefa, custo/uso incerto bloqueiam. 50/50 unittest focados PASS (34 baseline + 16 novos), snapshot parcial; pytest integral local NOT_RUN, CI desta PR pendente. Nenhum modelo promovido, nenhuma inferência/novo roteiro/runtime/GPU/render nesta PR. R1–R3 negativas; R4 geração PASS relatado/duração FAIL, 132→102/94 hipótese não verificada sem original; R5 NOT_RUN; M4-05 OPEN, 5/12 por contagem, 0/4 completos, P2 artístico pendente. WIP=1/R$0, saldo declarado 40% interpretado como saldo nominal de 120 min, cumulativo real UNKNOWN; sem prorrogar cinco horas cumulativas ou 30/12/2026. Hub CAPTURE-ONLY. **Próxima ação única:** Founder revisar diff/CI do head desta PR e decidir merge; sem nova chamada, merge automático ou mudança de prioridade.

## 2026-12-28 — MVP4 M4-05 · seleção por tarefa e failover offline (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · WIP=1 · R$0 incremental · stop rule original (5h cumulativas ou 30/12/2026). [Evidências e limites](../mvp4/M4-05-TASK-FAILOVER-QUALIFICATION.md). Proposta isolada: identificação explícita da tarefa, seleção SLM/LLM por benchmark específico, free tiers qualificados antes das duas reservas OpenAI desativadas; inventário de Anthropic sem adaptador e modalidades futuras HOLD. 34/34 testes offline (21 anteriores + 13 novos); failover demonstrado exclusivamente com fixtures, sem chamadas reais, R5, GPU ou render. R1–R3 negativos e R4 geração positiva/duração negativa preservados; roteiro original não recuperado, hipótese 132→102/94 ainda sem verificação. Founder declarou 80% de saldo nominal de horas; real cumulativo UNKNOWN. Aceite/CI/integração pendentes; M4-05 aberto. Próxima ação: revisão desta PR pelo Founder com CI/diff; sem merge automático.

## 2026-12-27 — MVP4 M4-05 · R4 Cloudflare real e revisão offline de roteiro curto (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE, PR isolada autorizada pelo Founder. [Evidência, código e limites](../mvp4/M4-05-SHORT-SCRIPT-R4-REVIEW.md). #400 integrada em b12873722a4bb62dd080cdcb6f7c0fa90526bded, CI main 52170982904 SUCCESS; AVP #120 integrada/main CI SUCCESS, canônicos ainda anteriores a R4. R1–R3 negativos preservados; R4 autorizada e consumida, geração real PASS (Cloudflare GPT-OSS-20B, HTTP PASS, 1.802 tokens, 6,36 s relatados, custo estimado R$0), validação FAIL apenas duração (132 palavras/56,6 s estimados; alvo 70, teto 94), storyboard/microdireção/render NOT_RUN. Gancho duplicado de 30 palavras; remoção literal isolada prevê 102, ainda BLOCKED. Novo helper de prompt curto, orçamento e revisão determinística em cópia, sem alteração de tolerância ou legado; storyboard offline apenas após PASS técnico, sem aprovação editorial. 14/14 novos + 25/25 regressão unittest PASS; pytest completo local NOT_RUN (módulo ausente), CI desta PR a verificar; independent: false. Sem novo gasto, chamada, GPU, render, mídia ou mudança MVP1–3. 5/12 por contagem, 0/4 integrais, M4-05 OPEN; saldo confirmado antes de R4, consumo acumulado e fatura efetiva UNKNOWN; WIP=1/R$0 e limite original intactos. Próxima ação única: Founder revisa PR/CI e decide merge, depois reconciliação AVP antes de nova execução. Histórico abaixo preservado.

## 2026-12-27 — MVP4 M4-05 · prontidão offline dos provedores (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE implementação isolada autorizada pelo Founder. [Checkpoint e comando de prontidão](../mvp4/M4-05-PROVIDER-READINESS.md). #399 integrada em 48617003e45757220d094c2f8a4e50866247c7a9, main CI 52169314938 SUCCESS; Founder reportou Cloudflare GET catálogo HTTP 400, causa UNKNOWN, sem inferência. R1/R2/R3 consumidas, roteiro real BLOCKED, validação/storyboard real NOT_RUN. Laboratório novo declara oito candidatos, nenhum habilitado, preço UNKNOWN, cadeia vazia; reutiliza Config, registro, roteador e construção de adaptadores; OpenAI reserva potencialmente paga bloqueada, JSON2Video composição apenas, OmniRouters endpoint não verificado. 7/7 testes offline novos + 18/18 regressão PASS, CLI 8 candidatos/2 rotas BLOCKED; pytest completo local NOT_RUN (não instalado), CI desta PR a verificar; independent: false. Sem gasto, chamada, render, GPU ou alterações nos MVP1–3. 5/12 por contagem, 0/4 integrais, M4-05 aberto, saldo acumulado UNKNOWN; limite original e WIP=1/R$0 preservados. Divergência AVP #118 reportada, sem alterar canônicos nesta PR. Próxima ação única: Founder revisa PR/CI e decide merge; reconciliação AVP antes de preflight/qualquer nova geração.

## 2026-12-27 — MVP4 M4-05 · R3 Gemini indisponível e contingência (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE documental. [Checkpoint de roteiro](../mvp4/M4-05-REAL-SCRIPT-PROVIDER-CHECKPOINT.md). #398 e AVP #118 integradas/main CI verde. Founder reportou preflight Gemini PASS e uma tentativa expressamente autorizada de texto R$0 sem retry/fallback: HTTP 503, sem roteiro; validação e storyboard real NOT_RUN. R1/R2/R3 consumidas, 3 tentativas/2 provedores, sem mídia, cota/fatura pós-R3 UNKNOWN. DSS001 histórico: 86,594 s/4 cenas, voz, imagens e legendas; reuso sem repetir montagem básica, não prova cinema MVP4. Founder autorizou registro e preflight Cloudflare somente metadados, confirmou saldo; consumo cumulativo UNKNOWN, WIP=1/R$0, limite original intacto. 5/12 por contagem, 0/4 integrais. Próxima ação: Founder revisa PR/CI e decide merge; preflight Cloudflare sem inferência, reconciliação AVP e autorização específica antes de nova geração. Nenhuma mudança de código/legado, gasto ou render.

## 2026-12-27 — MVP4 M4-05 · resiliência de provedores e reuso cinematográfico (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE documental. [Matriz, evidências, limites e sequência de aceite](../mvp4/M4-05-PROVIDER-RESILIENCE-AND-REUSE.md). Biblr #397 integrada em a847b025d78e447a333ce93f0e1e4a440beb9c7f, CI main 52137936892 SUCCESS; AVP #117 integrada em 69c97c84e75829a68f9b6f758e12a1c66270b552, CI 52166225639 SUCCESS. Founder aceitou consolidar matriz Biblr/AVP, declarou saldo atual 100%; consumo acumulado UNKNOWN, sem extensão do teto original ou prazo. R1/R2 negativas, roteiro real BLOCKED, 5/12 por contagem, 0/4 integrais; P2 artístico pendente. Reutilizar LLMClient, Budget, roteiro, storyboard e microdireção MVP2; Gemini preflight primeiro, Cloudflare/Groq e outros HOLD até elegibilidade/custo/autorização; JSON2Video HOLD composição M4-06. Nenhuma chamada, render, GPU, gasto ou mudança de código/legado; CI desta PR a verificar. Próxima ação única: Founder revisa e integra após CI verde; depois reconciliação sanitizada AVP antes de preflight/inferência autorizada. Histórico abaixo preservado.

## 2026-12-26 — MVP4 M4-03 · lote 7: revisão offline de recuperação (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE, IN-SCOPE. #385 integrada em `2adec2b7551ace042cd337b97efcafd2d2bda0b8`, [CI do head 52043583331 SUCCESS](https://github.com/Mayerikson/Biblr/actions/runs/52043583331). [Evidências, origem, contraprovas e limites](../mvp4/M4-03-RECOVERY-REVIEW.md), [matriz de recuperação](../mvp4/M4-03-REUSO-E-EVIDENCIAS.md), AVP #104/#105 consultados. Reconciliação offline de checkpoint/receipt/fila/histórico; ausência ou conflito não permite retry/reuso. 3/3 equivalências e 4/4 contraprovas de falso sucesso tratadas; 17 testes novos, 58 focados PASS local com helpers reduzidos; pytest BLOCKED, CI desta PR a conferir. 14/35 candidatos ADAPT abordados na main, 18/35 após este merge (17 restantes); G0 pendente. WIP=1, R$0, janela cumulativa preservada; sem rede/runtime novo, GPU, instalação, modelo, novo benchmark ou publicação. Próxima ação única: Founder revisar lote e CI e decidir merge. Após integração e revalidação FD-017, retomar M4-03 por evidências de armazenamento/capacidade/modelos offline. Histórico abaixo preservado.

## 2026-12-26 — MVP4 M4-03 · lote 6: revisão estática de grafo Wan (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE, IN-SCOPE. #384 integrada em `2c7a51c0e84aae6af6b3f7a2a746131a9cd70792`, CI [52042939522 SUCCESS](https://github.com/Mayerikson/Biblr/actions/runs/52042939522). [Evidências, origem, contraprovas e limites](../mvp4/M4-03-WORKFLOW-REVIEW.md), [matriz de recuperação](../mvp4/M4-03-REUSO-E-EVIDENCIAS.md) e AVP #104/#105 consultados. Verificador isolado de perfil histórico API: 11 nós/12 links, sem acesso a runtime/pesos; 4/4 mutações que o original aceitava foram recusadas; 12 novos testes, 41 focados PASS local com helpers reduzidos. pytest local BLOCKED, CI desta PR a conferir. Após integração, 14/35 candidatos ADAPT originais abordados (incluindo referências), 21 ainda não abordados; até merge, 10/35 na main. G0 pendente. WIP=1, R$0, janela cumulativa preservada; MVP1–3 intactos, sem modelo, instalação, ativação, GPU, novo benchmark ou publicação. Próxima ação única: Founder revisar o lote e CI e decidir merge. Depois integrar sob autorização vigente, retomar análise de recuperação offline de execução. Histórico abaixo preservado.

## 2026-12-26 — MVP4 · esclarecimento temático e recuperação AVP por fase (documental)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE · IN-SCOPE documental explícito do Founder, CAPTURE-ONLY para ideias. Motor audiovisual híbrido independente de tema; Bíblia é caso histórico opcional, fidelidade quando aplicável. Legado MVP1–3 intacto. [Kickoff](../mvp4/BIBLR-MVP4-KICKOFF.md), [escopo](../mvp4/MVP4-PRODUCT-SCOPE.md), [roadmap v1.2](../mvp4/M4-02-ROADMAP-v1.2.md) e [matriz por marco e prompt vigente](../mvp4/M4-03-REUSO-E-EVIDENCIAS.md) vinculam [Biblr #382](https://github.com/Mayerikson/Biblr/pull/382), [AVP #104](https://github.com/Mayerikson/ai-venture-powerhouse/pull/104) e [#105](https://github.com/Mayerikson/ai-venture-powerhouse/pull/105) ao ciclo existente, com gatilhos, contraprovas, direitos e HOLD/REJECT; AVP continua registro central. Ler matriz e deltas a cada sessão e antes de fechar cada marco; M4-11 transfere aprendizado aos MVPs futuros. Sem tarefa, provedor, gate ou expansão automática.

Estado confirmado: Biblr #383 integrada em `14be8f82794e4f3b831ca6412cc2fe53a3b52c75`, [CI 52041023384 SUCCESS](https://github.com/Mayerikson/Biblr/actions/runs/52041023384); AVP #105 em `838f81310b2e1e4473f9dc628e9482e765006470`, [CI 52041627913 SUCCESS](https://github.com/Mayerikson/ai-venture-powerhouse/actions/runs/52041627913). M4-00/01/02 integrados (3/12 etapas, não esforço); M4-03 parcial, 25 de 35 candidatos ADAPT originais não abordados. #383 reportou 29 testes locais e paridade sintética; mídia real NOT_RUN na sessão do lote 5, Wan004 histórico 3/3 técnicos, 0/3 movimento integral. G0 pendente; sem vídeo integral MVP4 homologado. WIP=1, R$0, até 30/12/2026 ou cinco horas cumulativas; saldo e direitos sobre código OI confirmados anteriormente, consumo exato UNKNOWN. Sem geração, instalação, testes de runtime novos, ativação externa, gasto, arquivamento OI ou merge automático. Revisão documental própria; CI desta PR a conferir.

**Próxima ação única:** Founder revisar esta PR documental e seus checks antes de decidir merge. Depois da integração, revalidar autoridade/janela e retomar M4-03 com triagem de candidatos restantes e evidências/direitos/segurança antes de G0. As entradas abaixo são históricas; este registro reconcilia seus estados anteriores.

## 2026-12-26 — MVP4 · recuperação de ideias por marco (documental)

BIBLR-MVP4-GENERATIVE-001 · [Matriz de reutilização e evidências](../mvp4/M4-03-REUSO-E-EVIDENCIAS.md) · [AVP #104](https://github.com/Mayerikson/ai-venture-powerhouse/pull/104) integrada. #381 integrada, CI 52023778849 verde; G0 pendente. Ler o recorte na retomada e antes de fechar o marco pertinente, consultar deltas AVP, conservar contraprovas e transferir aprendizado a MVP5. Sem alteração do runtime, escopo ou WIP. Próxima ação — Founder revisar esta PR documental e seus checks. Prompt e limites no recorte.

## 2026-12-26 — MVP4 M4-03 · lote 4 em revisão

BIBLR-MVP4-GENERATIVE-001 · [Diagnóstico temporal e evidência](../mvp4/M4-03-MOTION.md). #380 integrado. FD-017, saldo e direitos confirmados na sessão. 22 testes locais passaram. G0 pendente. Próxima ação — Founder revisar o lote após CI.

## 2026-12-26 — MVP4 M4-03 · lote 5 em revisão

BIBLR-MVP4-GENERATIVE-001 · [Validação técnica Wan004 e evidência](../mvp4/M4-03-WAN004-EVIDENCE.md). #381 integrado, AVP #104 e Biblr #382 consultados. 29 testes locais passaram, paridade em três clipes sintéticos. G0 pendente. Próxima ação — Founder revisar o lote após CI.

## 2026-12-26 — MVP4 M4-03 · lote 3 em revisão

BIBLR-MVP4-GENERATIVE-001 · [Comparação técnica de mídia e evidência](../mvp4/M4-03-MEDIA-QC.md). #379 integrado. FD-017, saldo e direitos confirmados na sessão. 16 testes locais passaram. G0 pendente. Próxima ação — Founder revisar o lote após CI.

## 2026-12-26 — MVP4 M4-03 · lote 2 em revisão

BIBLR-MVP4-GENERATIVE-001 · [Referências de personagens e evidência](../mvp4/M4-03-CHARACTERS.md). #378 integrado. FD-017, saldo e direitos confirmados na sessão. 11 testes locais passaram. G0 pendente. Próxima ação — Founder revisar o lote após CI.

## 2026-12-26 — MVP4 M4-03 · lote 1 em revisão

BIBLR-MVP4-GENERATIVE-001 · [Planejador de cenas, evidência e retomada](../mvp4/M4-03-SCENES.md). #377 integrado. Founder confirmou direitos, adaptação pública e saldo FD-017. Cinco testes locais passaram. G0 pendente. Próxima ação — Founder revisar o lote após CI.

## 2026-12-26 — MVP4 M4-02 em revisão

BIBLR-MVP4-GENERATIVE-001 · [Roadmap v1.2 reconstruído e matriz transversal](../mvp4/M4-02-ROADMAP-v1.2.md). M4-01 integrado. G0 pendente, horas UNKNOWN, sem migração ou alteração do MVP3. Próxima ação do Founder após CI — revisar M4-02 e confirmar saldo FD-017.

## 2026-12-26 — MVP4 M4-01: inventário documental para revisão

Entrega canônica BIBLR-MVP4-GENERATIVE-001 ACTIVE (AVP FD-017); histórico MVP3 abaixo está pausado para Claude, não é instrução ativa. [Inventário M4-01](../mvp4/M4-01-INVENTORY.md) e manifesto: 126 blobs conferidos, 35 ADAPT, 45 REFERENCE, 46 BLOCK; nenhum ativo autorizado para cópia/execução. R$0, sem runtime, GPU, publicação ou migração; G0 não aprovado. CI desta PR a confirmar. Próxima ação única: Founder revisar e integrar a PR documental antes de M4-02.

## 2026-12-25 — MVP3: checkpoint do fim da sessão 08

[Checkpoint](../mvp3/sessions/CHECKPOINT-SESSAO-08.md), com prompt de retomada. Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. #370 e #371 integradas; `main` em `ae67599`. Os vídeos não estão no GitHub. Só documentos mudaram. NOT_RUN: render, voz, som, celular real. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner integrar esta PR; depois, em conversa nova, atualizar o manifesto antes da sessão 09.

## 2026-12-25 — MVP3 sessão 08: nove cenas com nota 4, PASS

[Relatório](../mvp3/sessions/SESSION-08-VIDEO.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. O owner deu nota 4 à revisão 2 da cena 6. As nove cenas somam 55,0 s, todas com nota 4, sem som. Roteiro, manifesto e `vbp/` não mudaram; as diferenças das cenas 2 a 9 serão propostas em PR separada. NOT_RUN: celular real, voz, som, montagem final, Windows. `independent: false`. Rollback: reverter o PR. Sessão 09 não iniciada. Próxima ação única: owner integrar as PRs dos lotes 3 e 4, nessa ordem.

## 2026-12-25 — MVP3 sessão 08: cena 5 com nota 4; cena 6 na revisão 2, PARTIAL

[Relatório](../mvp3/sessions/SESSION-08-VIDEO.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Notas do owner: cena 5, 4; cena 6, 3,8 ("personagens anda de lado"). Revisão 2 da cena 6: vista de três quartos, como na cena 7, descendo de Harã na diagonal. 48,2 s de 55,0 s aprovados. Roteiro, manifesto e `vbp/` não mudaram. As outras oito cenas foram refeitas e saíram idênticas. Suíte completa PASS, 2.224 testes. NOT_RUN: nota da revisão 2, celular real, voz, som, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner dar a nota da revisão 2 da cena 6.

## 2026-12-25 — MVP3 sessão 08: lote 4, cenas 5 e 6, PARTIAL

[Relatório](../mvp3/sessions/SESSION-08-VIDEO.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Cena 5 (8,1 s): contornos de famílias iguais, sem cor, riscados em volta de Abrão até as bordas. Cena 6 (6,8 s): Abrão, Sarai e Ló partem de Harã. As nove cenas estão feitas e somam 55,0 s; 40,1 s já têm nota 4. Roteiro, manifesto e `vbp/` não mudaram. Medido: 31 a 36 s de render por cena e mapa com pico de 1,24 GB. Cenas 1 a 4 e 7 a 9 refeitas, idênticas às aprovadas. Suíte completa PASS, 2.224 testes. NOT_RUN: notas das cenas 5 e 6, celular real, voz, som, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner assistir às cenas 5 e 6 e dar uma nota a cada uma.

## 2026-12-25 — MVP3 sessão 08: lote 3, cenas 2, 3 e 4, PARTIAL

[Relatório](../mvp3/sessions/SESSION-08-VIDEO.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Cena 2 (3,5 s): os quatro chegam a Harã, com o aviso do nome continuando da cena 1. Cena 3 (3,2 s): Terá perde a cor e some. Cena 4 (9,7 s): Abrão diante dos parentes e, depois de um corte, voltado para o terreno aberto. O fim da rota chega a Harã pelo leste. O owner deu **3,5** pelo movimento dos pés (cenas 2 e 4); a revisão 2 traz passada inteira e giro novo. A cena 4 recebeu **3,9**, porque o giro parece papel recortado. Parado pela regra do AVP; o owner autorizou a revisão 3, com giro em volume, e a recusou em comentário, sem número: parece um boneco girando. A revisão 4, autorizada, troca o giro por um corte. **Nota 4** para as cenas 2, 3 e 4. Roteiro, manifesto e `vbp/` não mudaram. Medido: mapa de Harã com pico de 1,07 GB, contra 1,4 GB estimados. Cenas 1, 7, 8 e 9 refeitas, idênticas às aprovadas. Suíte completa PASS, 2.220 testes. NOT_RUN: celular real, voz, som, cenas 5 e 6, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner integrar a PR do lote 3.

## 2026-12-25 — MVP3 sessão 08: lote 2, cenas 8 e 9, PARTIAL

[Relatório](../mvp3/sessions/SESSION-08-VIDEO.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Cena 8 (6,6 s): o quadro clareia por inteiro, sem forma nem fonte, com vento crescente. Cena 9 (4,9 s): Abrão pega, carrega e assenta as últimas de 11 pedras; altar com 60% da altura dele. O owner deu **3,8** à revisão 1 da cena 9, pela transição ao pegar e colocar a pedra; a revisão 2 refaz o gesto. **Nota 4** para a cena 8 e para a revisão 2 da cena 9. Mesmo mapa, árvore e ponto da cena 7. Roteiro, manifesto e `vbp/` não mudaram; os ajustes ficam em `cena-8.json` e `cena-9.json`. Medido: 43 a 46 s e 37 s de render. Cenas 1 e 7 refeitas, idênticas às aprovadas. Suíte completa PASS, 2.214 testes. NOT_RUN: celular real, voz, som, cenas 2 a 6, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner integrar as PRs dos lotes 1 e 2.

## 2026-12-25 — MVP3 sessão 08: lote 1, cena 7, PARTIAL

[Relatório](../mvp3/sessions/SESSION-08-VIDEO.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Plano em quatro lotes; feito só o primeiro. Cena 7 (chegada a Siquém): 4,8 s, 1920x1080, sem áudio, com o carvalho, o mapa de perto e três figuras que andam, freiam e param. O carvalho passou para oeste do ponto; ponto e árvore ficam fora da zona da legenda. O owner deu **nota 3,5** à revisão 1, porque as figuras andavam de lado; a revisão 2 as desenha em três quartos, no rumo da rota, e recebeu **3,8**, porque o rosto ficou estranho. Parado pela regra do AVP; o owner autorizou a revisão 3, com traços simples no rosto, que recebeu **nota 4**. Roteiro, manifesto e `vbp/` não mudaram; os ajustes ficam em `docs/mvp3/evidence/s08-video/cena-7.json`. Medido: 24 a 25 s de render e mapa de Siquém com pico de 1,24 GB, contra 1,6 GB estimados. O clipe da cena 1 refeito é idêntico ao avaliado. Suíte completa PASS, 2.205 testes. NOT_RUN: celular real, voz, som, cenas 2 a 6, 8 e 9, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner integrar a PR do lote 1.

## 2026-12-25 — MVP3 sessão 07: ajustes da cena 1 no manifesto

[Relatório](../mvp3/sessions/SESSION-07-VISUAL.md). Com a nota 4 na cena 1, os ajustes do teste entram no manifesto: etiqueta com o nome da pessoa, aviso do nome junto com "Abrão", faixa mais baixa com uma linha, câmera, espaço entre figuras e área do mapa largo. Só a cena 1 e o começo da cena 2 mudam. O clipe refeito é idêntico ao avaliado. Roteiro e `vbp/` não mudaram. Suíte completa PASS, 2.194 testes. NOT_RUN: celular real, voz, som, outras cenas. R$0. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner aprovar ou recusar o PR do manifesto.

## 2026-12-25 — MVP3 sessão 07, revisão 2: etiquetas maiores

[Relatório](../mvp3/sessions/SESSION-07-VISUAL.md). O owner integrou a PR #365 e pediu etiquetas maiores para o celular; depois de receber a revisão 2, deu **nota 4** à cena 1. Letra das etiquetas de 46 para 66 px, com um fio até a figura; nada mais mudou na cena. Áudio, citado como ponto fraco, fica para a sessão 09. Suíte completa PASS, 2.193 testes. A nota não vale para altar, carvalho, contornos nem mapas de perto. NOT_RUN: celular real, voz, som. R$0. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner integrar a PR #366 e decidir a PR do manifesto.

## 2026-12-25 — MVP3 sessão 07: cena de teste do Atlas, PARTIAL

[Relatório](../mvp3/sessions/SESSION-07-VISUAL.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Clipe da cena 1 (Ur rumo a Harã): 10,4 s, 1920x1080, sem áudio, desenhado a partir de dados por `scripts/mvp3_atlas.py`. As quatro figuras dão passos, com o pé apoiado preso ao mapa; o aviso do nome entra junto com "Abrão" na legenda; "Ur" não é mais cortado. Roteiro e manifesto não mudaram; os ajustes ficam em `docs/mvp3/evidence/s07-visual/cena-1.json`, e as etiquetas com nome de pessoa dependem do owner. Medido: 39 a 41 s de render; mapa largo com pico de 1,28 GB, contra 1,72 GB no código do G0. Nada em `vbp/` mudou. Suíte completa PASS, 2.192 testes. NOT_RUN: nota artística, celular real, voz, som, outras cenas, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner assistir ao clipe e dar a nota.

## 2026-12-25 — MVP3 sessão 06: storyboard de Abraão

[Relatório](../mvp3/sessions/SESSION-06-STORYBOARD.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Manifesto com nove cenas para F1 a F9, sem mudar o roteiro: 55,0 s estimados, 59,5 s no ritmo lento. Contratos do que cada cena mostra e não mostra, dois avisos com tempo de leitura, fichas de Terá, Abrão, Sarai e Ló, um mapa largo e dois de perto, rota e câmera como dados. Conferência em `scripts/mvp3_storyboard.py`; nada em `vbp/` mudou. Medido: desenhar os mapas do G0 gasta 1,9 e 2,3 GB, não os 505 MB do render. Suíte completa PASS, 2.182 testes. NOT_RUN: cena no estilo Atlas, voz, som, vídeo, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner revisar o PR da sessão 06 e decidir os cinco pontos do relatório.

## 2026-12-25 — MVP3 sessão 05: roteiro de Abraão aprovado com ajustes

[Relatório](../mvp3/sessions/SESSION-05-SCRIPT.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Com um `fatos.json` no episódio, o motor passa a exigir todos os fatos, na ordem, e recusa o que não vem da lista (`vbp/story_facts.py`). Provados e corrigidos: frase de ligação sem exame, fato pela metade, volta a fato já contado e a história da garrafa aprovada com omissões e invenções. F1 a F9 de Abraão conferem com Gênesis em duas traduções de uso livre, guardadas para teste sem rede. Roteiro de Abraão pelo Gemma 4 12B, aprovado pelo owner com três ajustes: 98 palavras, "Terá" com acento, sem divergência com os fatos. Garrafa com o modelo real recusada 2 de 2 por três verbos neutros, sem omissão nem invenção; correção da regra PENDENTE por decisão do owner. O verificador exige robots.txt lido antes e rota permitida. Suíte completa PASS, 2.168 testes. NOT_RUN: Charon, revisão teológica independente. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner ler a versão final e integrar a PR dos ajustes (a #362 entrou sem eles).

## 2026-12-25 — MVP3 sessão 04: brief editorial

[Relatório](../mvp3/sessions/SESSION-04-EDITORIAL.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Tema do owner: Abraão, de Ur a Siquém (Gênesis 11:31 a 12:7). Brief com quatro títulos, três capas descritas, gancho, fatos com passagem, pontos de divergência entre igrejas e teto de 105 palavras em até 60 s. Embalagem é hipótese, sem teste com público. O Atlas ainda não tem mapa para Ur, Harã e Siquém. Só documentos mudaram. Suíte completa PASS. NOT_RUN: roteiro final, imagem, voz, vídeo, originalidade dos títulos, revisão teológica independente, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner revisar o PR da sessão 04.

## 2026-12-25 — MVP3 sessão 03: decisão de oportunidade, PARTIAL

[Relatório](../mvp3/sessions/SESSION-03-OPPORTUNITIES.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Dois modos com a mesma regra em `scripts/theme_opportunities.py`: recomendar temas e avaliar um tema do owner. Reusa `editorial_opportunity.py` e os sinais guardados, sem nova coleta. Proposta: testar Paulo de Tarso; depois Moisés e Abraão, empatados. Temas do owner: Jó, não no Atlas; Apocalipse e Neemias, sem dado válido. Demanda por vídeo e público não medidos: nota geral não calculada e nenhum "produzir". YouTube lido por título, em quadro separado, fora do Git. Suíte completa PASS. NOT_RUN: vídeos assistidos, coleta de Neemias, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner revisar o PR da sessão 03 e indicar o tema da sessão 04.

## 2026-12-25 — MVP3 sessão 02: complemento YouTube

[Relatório](../mvp3/sessions/SESSION-02-YOUTUBE.md). Leitura pública autorizada pelo owner: 60 de 60 buscas, 794 vídeos, R$ 0. Dados isolados, sem alteração, fora do Git e temporários (até 19/01/2027), pela política da API. Não entram em nota calculada. Pertinência dos vídeos NOT_RUN. A sessão 02 segue PARTIAL. Próxima ação única: owner revisar o PR do complemento.

## 2026-12-25 — MVP3 sessão 02: sinais do mercado, PARTIAL

[Relatório](../mvp3/sessions/SESSION-02-MARKET.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Mercado aprovado: YouTube horizontal, Brasil, pt-BR, evangélicos adultos. Sinais reais da Wikimedia e do Google Trends guardados em `data/mercados/`, reutilizáveis sem rede por `scripts/market_signals.py`. GDELT recusou (HTTP 429); YouTube fora por exigir chave; público não medido. Corrigida a leitura da lista por país com dados reais. Próxima ação única: owner revisar o PR da sessão 02.

## 2026-12-25 — MVP3 sessão 01: rotas qualificadas

[Relatório](../mvp3/sessions/SESSION-01-HYBRID-ENGINE.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. O motor atual montou dois clipes Atlas com legenda e som, com narração silenciosa. Tarefas qualificadas em `config/rotas-mvp3.toml`; demonstração em `scripts/mvp3_routes.py`. Roteiro: Gemma 4 12B, com leitura obrigatória do Founder. Cenas, mapa, legenda, som e montagem: código. Tema para fatos: não qualificado. Voz Charon: aguarda autorização. Próxima ação única: owner revisar o PR da sessão 01.

## 2026-12-24 — Encerramento do MVP 2

[Registro completo](MVP2-CLOSURE-2026-12-24.md). Decisão do owner, efetiva ao integrar esta PR: o MVP 2 termina sem o resultado desejado, porque entrega imagens com movimento de câmera e não vídeo. O roteiro fiel à história aprovada fica como defeito documentado, sem correção agora. Nenhum desenvolvimento autorizado. Uma próxima fase só deveria começar depois de o owner dar nota 4 ou mais a um clipe com movimento real. `independent: false`. Próxima ação única: owner decidir a próxima entrega no AVP.

## 2026-12-24 — B5: narração longa demais é cortada por frases

[Guia](../STUDIO.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001, IN-SCOPE, R$0. Corrige um defeito real: na execução 51514836495 o roteiro veio com 164 palavras para um limite de 134, e a segunda tentativa devolveu o mesmo texto. Agora, quando o tamanho é a única falha de uma ficção, o modelo ordena as frases por importância e o código corta frases inteiras e confere a contagem. A primeira e a última frase ficam. Ordem inútil mantém a recusa. Sem dependência nova. Linux: suíte completa, contagem no PR. NOT_RUN: Windows, avaliação artística. `independent: false`. Rollback: reverter o PR. Roteiro da versão 2: gerado e não recomendado; ver o encerramento.

## 2026-12-24 — B4: Estúdio vertical, com parada para revisar o roteiro

[Guia](../STUDIO.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001, IN-SCOPE, R$0. O fluxo Estúdio aceita formato vertical 9:16 de até 60 s, com legenda na imagem, e pode parar no roteiro. As imagens podem partir de um roteiro já aprovado em outra execução. O padrão horizontal não muda. História escolhida pelo owner: pescador, garrafa e resposta. NOT_RUN até registro na PR: imagens verticais reais, narração Charon do episódio, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner aprovar ou ajustar o roteiro.

## 2026-12-24 — B3: rota gratuita da Charon para um episódio

[Guia](../vozes/VOICE-PROFILE-CHARON.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001, IN-SCOPE, R$0. Trazida da PR #164 só a parte de voz: rota `developer-free` com teto zero, autorização por episódio presa aos textos exatos e uma nova tentativa revisada por cena. Desligada por padrão. Primeira execução real da Kokoro no Windows do owner (Python 3.13): PASS técnico; notas 3, 3 e 3, abaixo do aceite de 4. Charon: 4,0 registrada em 10/12 e reafirmada pelo owner em 24/12, que autorizou um episódio original de até 60 s no plano gratuito, ciente do uso de dados. A PR #164 continua aberta; imagens, assinaturas e DSS001 não foram trazidos. Suíte completa PASS (contagem no PR). NOT_RUN: chamada real ao Gemini nesta entrega, cota da conta, gateway atualizado, envio LIVE. Direitos comerciais: pendentes. `independent: false`. Rollback: reverter o PR; a tabela nova do SQLite fica vazia e não afeta a versão anterior. Próxima ação única: escolher a história do episódio vertical e aprovar o roteiro.

## 2026-12-24 — B2: legenda visível e enquadramento

[Guia](../editorial/EPISODE-QUALITY.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001, IN-SCOPE, R$0. Novas opções em `[video]`, desligadas por padrão: `legenda_gravada` põe o texto na imagem e `enquadramento = "inteira"` mostra a foto toda sobre cor lisa. Reuso: SRT, divisão de legendas, fonte da thumbnail e render atual; sem dependência nova. Avaliado e rejeitado: filtro `subtitles` do FFmpeg, que depende de libass e de caminhos escapados no Windows, e fundo desfocado, já reprovado. Medido no Linux, 2 núcleos, material sintético: 30 s em 1080x1920 passam de 10 s para 14 a 16 s de processamento. Saída padrão idêntica à da main. Suíte completa PASS (contagem no PR). NOT_RUN: Windows, episódio vertical real, celular, avaliação artística. `independent: false`. Rollback: desligar as opções ou reverter o PR. Próxima ação única: owner instala a voz local e gera um episódio vertical real no PC.

## 2026-12-24 — B1: licença e relatório bloqueiam o envio LIVE

[Guia](../editorial/EPISODE-QUALITY.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001 (AVP #73), IN-SCOPE, R$0. O `--live` agora recusa mídia gerada sem licença do modelo registrada para aquele arquivo, licença que proíbe uso comercial, e vídeo sem relatório próprio aprovado. O DRY_RUN lista as pendências. Reuso: `licencas.csv`, `assets_registry.json`, registro ao lado da mídia e `relatorio.json`; nenhum serviço, dependência ou módulo novo. Pesquisa externa: não se aplica. Linux: suíte completa PASS (contagem no PR). NOT_RUN: Windows, envio real ao YouTube, avaliação artística. Limite: confere registros, não o direito em si; o relatório é um arquivo local e pode ser editado por quem usa a máquina. `independent: false`. Rollback: reverter o PR. Próxima ação única: B2, legenda visível e enquadramento.

## 2026-12-24 — Estúdio autônomo, autonomia com limites e auditoria do MVP 2

[Auditoria](../auditoria-mvp2/README.md), [autonomia](../AUTONOMY.md), [estúdio](../STUDIO.md). O motor produz um curta original sozinho no GitHub Actions, sem chaves e a R$ 0: Gemma 4 12B, FLUX.2 klein, Kokoro e FFmpeg. Novos: tipo `ficcao`, política permanente, aprovação técnica separada da humana, inspetor de quadros, som ambiente, voz por tom, dicionário pt-BR, bloqueio de conteúdo com ferimento e legendas por frase. Desligado por padrão; publicação continua exigindo o owner. NOT_RUN: avaliação artística, escuta humana, Windows local, vídeo por IA em GPU (#338).

## 2026-12-23 — Relatório por episódio, thumbnail, títulos e acentuação

[Guia](../editorial/EPISODE-QUALITY.md). Todo render gera `relatorio.json/.md` (qualidade, custo estimado, procedência, desempenho). Thumbnail com ajuste de texto e até 3 candidatas; títulos alternativos opcionais; repetibilidade com `episode-report`; roteiro sem acento volta ao LLM. Corrigido: erro da Cloudflare perdia o motivo. Linux: regressão PASS (contagem no PR). NOT_RUN: Windows local, provedores reais, avaliação artística, CTR. `independent: false`. R$0. Próxima ação: owner roda um episódio real e confere `relatorio.md`.

## 2026-12-23 — Piloto automático e voz local

[Guia](../AUTOPILOT.md). `vbp autopilot` retoma cada episódio, espera o OK do owner e para no vídeo pronto; nunca publica. Voz local gratuita Kokoro (`voice setup-kokoro`), adaptador Azure Speech (atrás do bloqueio de TTS remoto), direção cinematográfica por LLM e câmera suave (desligadas por padrão) e `config/pipeline.autopilot.example.toml`. O motor gera toda a mídia; arte feita à mão foi rejeitada pelo owner. Medido no Linux: testes completos PASS (contagem no PR); prova com voz real, LLM de demonstração e imagens provisórias: 40,08 s, 1920x1080, decodificação integral, -17,2 LUFS. NOT_RUN: Windows, Gemini, Cloudflare, Telegram e Azure reais; revisão auditiva e artística. `independent: false`. R$0. O quadro AVP ainda marca BIBLR como pausado; reconciliar. Próxima ação: owner roda `doctor` e um episódio real com `autopilot --images-live`.

## 2026-12-22 — Owner-approved quality-first reconciliation

See [MVP2 quality-first delivery](MVP2-QUALITY-FIRST-DELIVERY.md) for the updated A0–A6 path, #313/#315 evidence and focal benchmark. Quality is the acceptance gate; optimize cost per accepted commercially usable video. Prefer free/local when adequate; paid candidates may be researched, but external spend remains BRL 0 until a capped authorization. Preserve existing modules, WIP=1, MVP1, theme neutrality and publication gates. Next: reconcile #313/#315 and integrate timeline before character/interaction qualification. No new execution or merge claimed by this update.

## 2026-12-22 — Owner-approved pilot-first delivery checkpoint

Owner approved shifting from isolated engineering increments toward an integrated audiovisual pilot. Theme remains undefined; original neutral test characters are engineering fixtures, not a commercial niche. WIP=1; no external spending or publication authorization; ICS paused, PIA frozen, MVP1 preserved.

Verified A2.3 baseline: PR #251 merged at 5d1b371ee8a0da3e7ff7260b9210f1fefa3d48ca; CI #2830 success. PRs #240–251 merged: estimates, profiles, host inventory, encoder inventory and smoke-test contracts, per-instance concurrency, render integration, advisory local/cloud selection, resource admission, native utilization sampling, opt-in render admission, FFmpeg encoder threads and command timeout. These are not OS-wide resource enforcement or actual cloud qualification. Windows native utilization, real timeout recovery, character subprocess bounds, independent quality/rights/quota evidence and portability remain unqualified. A2.3 PARTIAL; no blanket acceptance.

A1 foundations #227–229 merged; actual character-sheet artistic trial and automated asset qualification remain pending. A2 audiovisual evidence foundations #230–239 merged; human review authenticity, real benchmark samples and provider entitlements remain pending. Existing Voice Lab, storyboard, visual bible, rigging and FFmpeg are preferred reuse paths.

Delivery priority (owner-approved pilot-first direction; detailed acceptance proposal):
1. Timebox A2.3 closure to safety-critical render recovery and reproducible local qualification; document residual limits, no new generic infrastructure.
2. Reuse Voice Lab for A2.4 and applicable A4 audio tasks; qualify naturalness, intelligibility, prosody, balance and lip sync where dialogue requires it. No unverified paid/remote calls.
3. Integrate A3 direction/scene selection with existing renderer and character assets. Preserve technique neutrality.
4. A5: produce an original neutral 60–120 second pilot with actual MP4, scene manifest, provenance, measured processing time, technical probe, and human visual/audio review. Compare against baseline; record failures and cost per usable result. Synthetic smoke tests alone do not qualify.
5. A6: final technical and editorial acceptance. M2-01B PARTIAL/BLOCKED and M2-01C NOT_RUN remain; no real audience CTR, retention or revenue claims without authorized measurement.

A2.5 economics and A2.6 protection: reuse existing contracts and record pilot evidence; defer optional extensions that do not affect safe pilot delivery. No change to authorization gates. Existing 12.024s pilot is technical evidence only, not the A5 deliverable. No new pilot or tests executed by this documentation update.

## A1 — sequência original recuperada e explicitada (22/12/2026)

Fonte: conversa original recuperada pelo owner, roadmap Sandeco/Antares aprovado. Bonecos são protótipos de engenharia, não identidade do produto. A1.1 Character Bible: identidade independente de técnica, dois personagens originais, IDs estáveis, atributos e figurino versionados. A1.2 Character Sheet: referências consistentes de rosto/corpo, vistas e expressões, hashes e direitos, três planos com revisão humana. A1.3 Engenharia automatizada de assets: avaliar e implementar preparação de imagens geradas por IA para técnicas aplicáveis (máscaras, transparência, segmentação, profundidade, reconstrução de áreas ocultas, pivôs e articulações); reutilizar registry e rigging, não exigir rigging para vídeo generativo. Validar integridade, compatibilidade, qualidade visual e custo zero; automação ainda NOT_RUN. Não prometer segmentação universal; registrar limites e fallback manual. A2 compara 2D/2.5D/3D/image-to-video e IA generativa elegível; A3 seletor por cena e Acting Director independente da técnica; A4 voz, expressões e sincronização labial quando aplicável; A5 piloto 60–120s; A6 homologação. Sem nova auditoria geral. Próxima ação após merge: implementar A1.1, não apenas documentar. Tema e estilo comerciais indefinidos.

## 2026-12-22 — A0 encerramento operacional / A1 liberação técnica

Decisão explícita do owner em 22/12/2026: separar homologação técnica neutra da editorial, encerrar A0 operacionalmente e iniciar A1 sem tema comercial. A regra anterior M2-01 antes de M2-02 permanece para seleção editorial/comercial, mas não bloqueia A1–A5 técnicos neutros. M2-01B PARTIAL/BLOCKED e M2-01C NOT_RUN permanecem requisitos de homologação final; publicação real exige autorização separada. WIP=1, R$0, MVP1 congelado. A0 encerrada no escopo focal, não auditoria exaustiva ou independente; Adventures/Randy não recuperados, licenças externas condicionadas à adoção. Nenhuma nova auditoria geral sem mudança material.

PR #224 MERGED e13f6d56, CI #2621 PASS. Próxima entrega A1: reutilizar Visual Bible, Asset Registry, storyboard e rigging; dois personagens originais, IDs estáveis, fichas versionadas, referências com hash/direitos, três planos, revisão humana e testes negativos de duplicidade, referência ausente, hash alterado, direitos inválidos e legado. Sem novo banco, gerador ou dependência. Implementação A1 ainda NOT_RUN; aguardar integração desta decisão.

## 2026-12-22 — Retomada A0

PR #223 MERGED 69ea0239; [auditoria-mestra](MVP2-MASTER-AUDIT-DELIVERY.md) atualizada nesta branch com delta AVP, #202/#206, prazo e decisões de pausa. A0 PARCIAL, próxima ação: fechar inventário relevante e verificar R03/R04 antes de A1. WIP=1, R$0, sem novos testes ou homologação.

## 2026-12-22 — Auditoria-mestra e entrega MVP2

PR #222 MERGED, baseline edf1749, conforme log do owner. Registros anteriores de merge pendente são históricos. [Plano de auditoria-mestra e entrega](MVP2-MASTER-AUDIT-DELIVERY.md): proposta documental, meta 21/01/2027, 60–100h estimadas, auditoria parcial. Próxima ação A0: inventário histórico MVP1 e conciliação AVP/PRs; depois identidade visual. WIP=1, R$0, M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN; tema indefinido, gates preservados. Sem novos testes ou homologação artística nesta atualização.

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

## 2026-12-22 - Direcao cinematografica e movimento suave

PR #218: 110 testes locais PASS. Direcao por cena e storyboard, prompts e sete movimentos suaves implementados como recursos opcionais. Render sintetico Full HD PASS. Consulte docs/checkpoints/MVP2-CINEMATIC-DIRECTION.md. Proxima etapa: profundidade e movimento independente. Homologacao artistica pendente. WIP=1, R$0, tema indefinido.

## 2026-12-22 - Continuidade audiovisual

PR #217 MERGED, CI 9/9 PASS. Nova frente audiovisual: auditoria de personagens e plano de comparacao visual implementados, 59 testes locais PASS. Consulte docs/checkpoints/MVP2-VISUAL-CONTINUITY.md. Proxima etapa: direcao cinematografica e atuacao. Inspecao visual real pendente. WIP=1, R$0, MVP1 preservado, tema comercial indefinido.

## 2026-12-22 - Direcao vigente do MVP2

BIBLR-MVP2-MOTION-001 ACTIVE, WIP=1, R$0. ICS pausado, PIA congelado. MVP1 preservado. Tema comercial indefinido: referencias biblicas anteriores sao historicas, nao uma escolha vigente. Construir e homologar o motor audiovisual antes da escolha comercial. Reutilizar contratos, Voice Lab, Visual Bible, Storyboard e FFmpeg. Blender experimental e opcional. Execucao local/cloud/API sujeita a qualificacao. M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN. Piloto artistico integrado pendente. Auditoria transversal, benchmark Blender e estimador de carga registrados em docs/checkpoints. Proxima acao: integrar estimativas ao seletor multimodal existente, sem novo registry ou pipeline paralelo.

# Biblr — operational checkpoint

> **Atualização prioritária — 21/12/2026:** consolidação aprovada pelo
> Founder após [auditoria de trajetória](https://github.com/Mayerikson/Biblr/pull/196#issuecomment-7921561854).
> M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN; WIP=1, R$0.
> Extensões arquiteturais suspensas. PR #196 concentra #181–#196;
> preservar #197/#198 integradas na main. Ver última seção para evidência
> do CI anterior e critérios de integração. Os estados históricos abaixo
> não representam o HEAD atual nem uma validação periódica real.


> **Pausa em 20/12/2026:** [checkpoint de encerramento e retomada](MVP2-RETOMADA-2026-12-20.md). Piloto offline aprovado; MVP 2 incompleto. Só retomar após retorno do owner.

**Latest pilot code (2026-12-20):** [deterministic plan and offline replay](../planos-antigos/M2-01B-FREE-SOURCE-BENCHMARK.md), 0 live requests; second API quota still unverified. **Prior pilot update (2026-12-20):** [free-source benchmark](../planos-antigos/M2-01B-FREE-SOURCE-BENCHMARK.md); second API quota unverified, no live pilot. **Previous branch update (2026-12-20):** PR #181 validation-order fix passed the full local suite; exact-head CI is pending. The M2-01B real-data blocker is unchanged. See the final entry below.

**Status:** M2-01B — PR #181 is under transversal architecture correction. India coverage and canonical Observation integration are restored in the revised branch. CI runs #2365/#2366 stopped at the Markdown whitespace check; no test assertion failure was reported. No live collection, source homologation or market ranking.
**As of:** 2026-12-19 (main baseline `250d846719ce7e2a4428448b7326a64a920273cc`; PR #180 merged; post-merge CI #2362 SUCCESS; PR #181 initial head CI run #2365 failed in the `testes` job; corrected head pending rerun).
**Source:** owner-uploaded estado.sqlite3.
**Machine-readable record:** [DSS001 operational checkpoint JSON](DSS001-operational-checkpoint-2026-12-18.json).
**Operating contract:** [GitHub-first operating model](../arquitetura/REMOTE-FIRST-OPERATING-MODE.md).

## 1. GitHub state

- Repository: Mayerikson/Biblr (public; all committed content is public).
- Default branch: main; observed baseline before this PR 27dc2c423c32cee55708dc9bf6e746af28b79ffd.
- AVP main HEAD: d817e62344a2db8c9975d9f701e13b2a7f28ab94.
- Biblr PR #165 — MVP 1 closure / MVP 2 scope: **MERGED** 2026-12-19 02:56:23Z; merge commit 5f4f40248046c843a30945358aee581972ed82c2; merge CI #2243 SUCCESS.
- Biblr PR #166 — GitHub-first workflow / safe SQLite exporter: **MERGED** 2026-12-19 03:07:54Z; merge commit 504543fd39bc74e0b92d77ba83f88ed4c363e17a; CI #2262 SUCCESS (959 tests).
- AVP PR #39 — WIP=1 portfolio reconciliation: **MERGED** 2026-12-19 03:08:44Z; merge commit 775fe99aeaba5e0ec2b5213bc9172b3d8efa639a; PR CI #38 SUCCESS (portfolio validator + 6/6 tests).
- Biblr PR #167 — M2-01 data readiness checkpoint: **MERGED**; commit 34879404cd7671dcabba48c7621cdeae0e02e16b; PR CI #2276 SUCCESS (960 tests).\n- Biblr PR #168 — final durable checkpoint: **MERGED**; commit 5794000f5ffc195b5f2a5c06229e9ac4a764c992; CI #2282 SUCCESS (960 tests, Charon Windows PASS, Authority Worker PASS).
- AVP PR #40 — post-merge M2-01 readiness board: **MERGED**; commit d817e62344a2db8c9975d9f701e13b2a7f28ab94; CI #40 SUCCESS (6/6 tests).
- Canonical portfolio WIP: BIBLR-MVP2-MOTION-001 ACTIVE; ICS PAUSED; PIA FROZEN. AVP board now records M2-01 as BLOCKED on data access.
- Biblr PR #164 remains OPEN / DRAFT, stacked on PR #147; it is not part of the main baseline.

## 2. SQLite integrity and provenance

| Field | Value |
|---|---|
| Source file size | 770,048 bytes |
| SHA-256 | 3b3e8a5fdd5272eae9ed56ce54787a9a41c6f568774881feeb595b7b9b12715b |
| SQLite integrity check | ok |
| Foreign-key violations | 0 |
| Events | 209 |
| LLM cache entries excluded from export | 25 |
| Trends schema / snapshots | Absent / 0 |
| Alerts schema / feeds / entries | Absent / 0 / 0 |

The raw SQLite file was **not** committed because the repository is public and the database contains mutable cache content and local filesystem paths. The JSON snapshot is an allowlist export; it excludes paths, LLM cache payloads, raw event data, source excerpts/URLs, private Alerts URLs/labels/titles and credentials.

## 3. Evidence from the database

| Area | Observed state |
|---|---|
| Episode | DSS001 — approved |
| Editorial approval | SHA-256 99a3395f2ed5e81a16a569194b1e5fadb75702e37b66d062aefa78b18aa98037 |
| Research Store | 8 sources, 22 evidences, 1 claim, 1 assessment |
| Source verification | 5 REVIEW_REQUIRED, 3 UNVERIFIED |
| Claim review | 1 assessment PENDING_HUMAN; 0 claim reviews |
| Image production | 4 images generated across scenes 1–4; a later run reused all 4 |
| Narration | 4 committed scene jobs (cena_001–cena_004); later run reused all 4 |
| TTS execution ledger | 9 runs: 7 PASS, 2 FAIL; 2 reviewed retries; 0 provider receipts |
| Rendered sample | 86.594 seconds; 10,391,905 bytes; H.264 1920×1080, AAC, one subtitle stream |
| Technical probe | media probe valid; container valid; RENDER stage PASS |

**Cost qualification:** recorded estimates/ceilings are zero, but the TTS ledger has no receipts and records cost_confirmed=false. Actual provider spend is therefore **NOT independently confirmed** by this database.

**Media qualification:** the database records the sample path and probe results, but the MP4 itself was not attached. This session did not visually or audibly inspect the MP4. Rights clearance for the configured image/voice paths is not established by the SQLite state.

## 4. M2-01 readiness

**M2-01A — static capability reconciliation: COMPLETE.** The repository contains Trend Intelligence V1, Alerts V1, Global Topic Intelligence V1, the active biblical editorial profile and an example editorial corpus. The Trends collector uses public Google Trends RSS; historical interest is imported from an owner-exported CSV. Alerts are operator-supplied RSS/Atom feeds and remain unverified until imported/reviewed.

**M2-01B — existing operational data: BLOCKED.** The uploaded SQLite has no Trends tables, no Alerts tables, no snapshots, no feeds and no entries. The public repository has only a pauta template, not a real historical series or report. No demand ranking can be claimed. No network collection was performed.

**M2-01C — evidence-backed shortlist: NOT_RUN.** Do not promote Rute/Noemi or any other topic as a demand winner without evidence.

## 5. Next execution sequence

1. Obtain an owner-provided Google Trends CSV export (term + market + historical periods), or explicit authorization for a free public Trends RSS collection.
2. If Alerts are part of the shortlist, the owner must provide the RSS feed URL(s) privately; these URLs may contain account identifiers and must never be committed or logged.
3. Run M2-01 reports against the populated workspace; produce a candidate ranking with freshness, coverage and verification labels. Update the checkpoint with report hashes.
4. Only after M2-01 acceptance, execute M2-02 (motion-engine/license/hardware comparison), then M2-03 (10–20 second motion proof).

**Owner participation required now:** one data-access decision: provide the existing Trends CSV or authorize the free public RSS collection. No paid service is required. Alerts feed URLs are optional and only needed if the owner wants that signal included.

## 6. Scope and safety gates

- MVP 1 is frozen; do not resume or finish the 27-scene DSS001 documentary.
- Incremental budget target remains R$ 0; no paid API calls or new recurring services.
- No provider change, live activation, deployment, publication or commercial use without the required separate approval and verified rights.
- Keep human editorial/theological review and asset-rights gates intact.
- After every milestone, record repository, branch, PR, HEAD SHA, CI run, evidence, cost/rights state, next action and any exact owner dependency.


## 7. Global intelligence audit — 2026-12-19

- Full static/documentation audit: [GLOBAL-INTELLIGENCE-AUDIT-2026-12-19.md](../historico/GLOBAL-INTELLIGENCE-AUDIT-2026-12-19.md).
- Owner's intent confirmed: global multi-market discovery, five target languages (pt-BR, EN, ES, zh-CN, RU), multiple search/news/video signals, and one shared factual Research Core.
- Recommendation: do not choose CSV *or* RSS. Use Google Trends public BigQuery dataset for broad discovery (~50 international markets, daily, rolling 5 years); RSS for current trends where available; official CSV exports for custom historical series; Google Alerts/curated RSS for new mentions; local engines as gated adapters.
- Current code: Trends, Alerts, Global Topic and localization modules/CLI exist, but live RSS/CSV homologation is pending; Alerts are operator-curated RSS/Atom, not automated Google Alerts account integration; localization currently plans/validates packages but does not translate or generate localized media.
- Important: Trends 0–100 indices are relative to market/time and are not absolute volumes; never sum raw indices across countries or providers.
- Existing SQLite snapshot has no Trends/Alerts data. Prior project notes were found, but raw historical CSV exports were not located in the accessible uploaded files; this does not prove they are absent from the owner's PC.
- No runtime code, network collection, account, token, paid provider or external service was activated by this audit.
- Next: recover owner-held historical exports; evaluate public BigQuery dataset in Sandbox (no credit card); then validate RSS per market and curate alerts. No need to choose one ingestion method.


## 8. P0 registry foundation — 2026-12-19

- [Contract implementation and transversal audit](../temas-e-fontes/INTELLIGENCE-REGISTRY-P0.md): offline source/topic/observation types; 7 isolated tests and compileall PASS; PR #171 merged; post-merge CI #2321 SUCCESS. No raw operational data changed.
- M2-01B remains BLOCKED for real source evidence. No second delivery, cost, provider activation or editorial approval.
- Next action: connect reviewed versioned manifests to the existing M2-01 offline report, fail closed for unreviewed or unresolved signals.


## 9. Registry manifest preflight — 2026-12-19

- PR #171 post-merge CI [#2321](https://github.com/Mayerikson/Biblr/actions/runs/50440656826) SUCCESS at baseline SHA `2ba32c24d9f56388fccb7667717cb9aaee725000`.
- This slice: [manifest contract and transversal evidence](../temas-e-fontes/INTELLIGENCE-REGISTRY-MANIFEST-V1.md), [mandatory cycle](../DEVELOPMENT-CYCLE.md). 14 registry tests PASS; full CLI/CI pending at commit preparation. No real source observations, no score and no provider activation.
- Next action: bind RSS/CSV import provenance to observation contract. Data homologation, shortlist and motion proof remain blocked/not run. WIP unchanged; no added cost.


## 10. Offline Trends provenance bridge — 2026-12-19

- PR #172 MERGED at `427f1dfad4c3c80b522a6a29e5617ca5e54abbd5`; post-merge [CI #2325](https://github.com/Mayerikson/Biblr/actions/runs/50441334183) SUCCESS. PR #172 exact-head CI #2324 SUCCESS.
- New slice: [offline Trends provenance bridge](../temas-e-fontes/TREND-OBSERVATION-BRIDGE.md) converts owner-held RSS and CSV bytes to version 1 observations without opening SQLite or calling the network; source coverage remains unknown and ranking unauthorized. Focused synthetic tests 21/21 PASS; compile and CLI smoke PASS; full CI pending at commit preparation.
- M2-01B remains BLOCKED on real data/source homologation; no external activation, no cost, WIP unchanged. Next action: obtain a real owner-exported Trends CSV (or authorized RSS capture) with market, locale, capture timestamp and source context; run offline bridge and registry readiness locally. Never commit raw private exports.


## 11. M2-01 offline Alerts observation bridge

- PR #173 merged at f50bd22cf17c8b40c657447e715f0b0194b2c957; post-merge CI #2329 SUCCESS ([run 50441821105](https://github.com/Mayerikson/Biblr/actions/runs/50441821105)). BIBLR-MVP2-MOTION-001 ACTIVE, IN-SCOPE.
- Local curated RSS/Atom converter and shared hardened XML parser; raw payload digest, feed-scoped series, title membership (not article count/demand), no URLs/keys/summaries in local observation output. DTD rejected at any offset/UTF encoding; over-limit feed rejected rather than silently truncated. Shared manifest encoder. No migration, network in converter, account access or cost.
- Focused 28/28 tests PASS, compileall PASS; full CI pending preparation. Independent review false. Public Trends RSS file inaccessible via web retrieval; real dataset absent, no data fabricated. Details: [bridge and audit](../temas-e-fontes/ALERT-OBSERVATION-BRIDGE.md).
- Next action: obtain real owner-held Trends CSV or raw public RSS capture with original metadata; optional Alerts RSS/Atom file kept private. Run the existing offline adapters and governed readiness. M2-01B BLOCKED; M2-01C NOT_RUN. No other delivery.


## 12. M2-01 multi-source candidate catalog and Wikimedia bridge

- PR #174 merged at ffd4c937be7cde407eff09c670043e5d47127616; [post-merge CI #2333](https://github.com/Mayerikson/Biblr/actions/runs/50442304298) SUCCESS. Active BIBLR-MVP2-MOTION-001, IN-SCOPE. Owner reconfirmed multi-source intent (not Google-only).
- Example registry expanded to 10 UNVERIFIED source rows, YouTube isolated, non-market ZZ cannot be scoring eligible. Offline Wikimedia daily per-article user pageviews adapter binds raw JSON hash, edition, date window and counts; missing days distinct from zero, no geographic assumption. Locale is edition-language alias selector, not market. Naver parked pending Korean locale support. Research Store remains separate factual evidence.
- 35 focused synthetic tests PASS, compileall and catalog load PASS; full CI pending at preparation; independent review false. Public Wikimedia API raw payload attempt via web retrieval not accessible, no source payload captured, no external activation or cost. See [catalog and bridge](../temas-e-fontes/MULTI-SOURCE-CATALOG-WIKIMEDIA.md).
- Next action: obtain a raw official Wikimedia Pageviews response or Trends CSV with actual request/capture context; run offline readiness. M2-01B BLOCKED on evidence, no invented ranking. ICS paused, PIA frozen.


## 13. M2-01 GDELT media coverage bridge

- PR #175 merged at 27dc2c423c32cee55708dc9bf6e746af28b79ffd; [post-merge CI #2337](https://github.com/Mayerikson/Biblr/actions/runs/50442818147) SUCCESS. BIBLR-MVP2-MOTION-001 ACTIVE, IN-SCOPE.
- GDELT DOC 2.0 TimelineVolRaw local converter validates original official request context, fixed whole UTC dates, unsmoothed daily article counts, denominator, raw payload and request hashes. Two distinct metrics, non-market ZZ, unknown coverage and GDELT attribution, no score or factual verification. Catalog terms reference updated, classification UNVERIFIED.
- 42 focused synthetic tests PASS and compileall PASS; full CI pending preparation; independent review false. Attempted public GDELT raw response via web retrieval not accessible; actual response schema/availability NOT_HOMOLOGATED. No account, provider activation, deployment, cost or database write. See [bridge and audit](../temas-e-fontes/GDELT-OBSERVATION-BRIDGE.md).
- Next action: obtain actual raw GDELT, Wikimedia or Trends response/export plus capture context, run converter and registry preflight locally; source review remains required. M2-01B BLOCKED, M2-01C NOT_RUN; no fabricated demand. ICS paused, PIA frozen.

## 14. M2-01B first actual Wikimedia response (2026-12-19)

- PR #176 MERGED at d59a023bf667eaa89c300be7c46c6a4271e8d7d7; [post-merge CI #2341](https://github.com/Mayerikson/Biblr/actions/runs/50443368924) SUCCESS. BIBLR-MVP2-MOTION-001 ACTIVE, IN-SCOPE.
- Actual Wikimedia public API HTTP 200 on 2026-12-19 08:15 BRT; original CC0 aggregate response and capture context retained. 7/7 daily observations, zero missing days; offline adapter PASS. Registry readiness BLOCKED: 7 blocked, 0 eligible, ZZ non-market, Rute alias unresolved, unknown coverage. No ranking, no score or source promotion. M2-01B partial technical evidence, production homologation BLOCKED; M2-01C NOT_RUN.
- 43/43 focused tests PASS (including real-byte regression); compileall PASS; full local suite NOT_RUN (partial checkout); PR CI pending; independent review false. Transversal audit AVP/ICS/PIA/Biblr complete for this slice. No new cost, provider activation, database modification, content production or publication.
- Next action: capture actual country-scoped Trends CSV/RSS with original provenance and coverage, run converter/readiness; source review still required. ICS paused, PIA frozen; MVP1/DSS001 preserved. Detailed record: [validation and audit](../temas-e-fontes/WIKIMEDIA-REAL-SOURCE-VALIDATION-2026-12-19.md).

## 15. M2-01B — BigQuery Sandbox read-only query pack (2026-12-19)

- PR #178 MERGED at `fae707da4f96f08eccfb9c10ca7d80b3c710bd2d`; branch `docs/bigquery-trends-sandbox-readonly-001`, tested head `d9eafcb8ba5b8ebf0fb34c6efe33be0ce32eebbf`; PR CI #2352 SUCCESS (1,018 tests + 26 subtests; Authority Worker and Charon Windows PASS); post-merge CI #2353 SUCCESS.
- Checkpoint reconciliation PR #179 MERGED at `760db4eca7b005128063e77063d8966ea1193a82`; PR CI #2357 SUCCESS (1,018 tests + 26 subtests; all three jobs PASS); post-merge CI #2358 SUCCESS.
- Baseline: main `b7b291cefae02b7b7dbd86a329bb1ce1f1e40c12`; PR #177 merged, push CI #2345 SUCCESS. No code/runtime changes in this slice.
- Added `docs/BIGQUERY-SANDBOX-READONLY-RUNBOOK.md` and five partition-filtered SQL files for Brazil region inventory, national Top/Rising rows and single-region Top/Rising rows.
- BigQuery Sandbox documented no-card/no-billing-account access; query pack uses SELECT only, one refresh_date partition, BR country filter, explicit fields and 25-row cap (inventory 100). 1 GB query guard recommended. No account/project/query executed in this session.
- Fresh read-only audit: ICS Mercado Livre Trends adapter remains isolated/auth-gated; PIA Learning Pattern remains sanitized/no auto-promotion; AVP WIP=1 remains Biblr active, ICS paused, PIA frozen. No other repository modified.
- M2-01B remains PARTIAL/BLOCKED pending owner-run actual export, exact query/payload hashes, live schema/coverage and terms review. M2-01C NOT_RUN. No source promotion, ranking, cost, provider activation, credentials or database writes.
- Next action: run the bounded Sandbox query, export CSV privately and provide the CSV plus actual capture metadata. Then implement a dedicated BigQuery adapter against the real export; do not route this schema through the existing Trends UI CSV converter.


## 16. Source Ingestion Engine V1 — 2026-12-19

- Baseline: main `250d846719ce7e2a4428448b7326a64a920273cc`; PR #180 merged; post-merge CI #2362 SUCCESS.
- PR #181 adds `vbp.source_ingestion`, `vbp sources collect/status`, JSON support in the existing SafeWebFetcher, an append-only source-run ledger and normalized observation storage.
- First-wave read-only connectors: Google Trends RSS (reuses existing collector), registered Alerts RSS/Atom (reuses existing feed store), GDELT DOC 2.0 JSON, Wikimedia Analytics Pageviews REST and GitHub REST repository search.
- Provider metrics remain distinct: Trends RSS is item presence, Alerts are mentions, GDELT is monitored-media coverage, Wikimedia is page attention, GitHub is developer-ecosystem activity. No composite score or market ranking is authorized.
- Each collection invocation requires `--confirm-network`; per-provider limits and strict JSON/content-type/URL validation apply. Source failures are isolated. Private Alerts feed URLs are not copied into the new run ledger.
- CLI writes to the existing local `estado.sqlite3`; no scheduled job, cloud storage, OAuth, deployment, recurring collection, external service or cost was activated. BigQuery REST, Google Trends API alpha, Baidu and Yandex remain gated by documented access/authorization limits.
- Tests added for request bounds, provider isolation, provenance persistence, idempotency, strict payload validation and explicit network confirmation. Exact-head CI pending; do not report live API homologation from synthetic tests.
- Transversal read-only audit: ICS provider-specific/authorization-gated adapters reused only as a design pattern; ICS remains PAUSED. PIA remains FROZEN and auditor-only; AVP decision boundary preserved. No other repository modified.
- Next action: complete PR #181 exact-head CI, reconcile after merge, then build canonical query planning and a privacy-safe durable scheduling design. No ranking before real evidence, source terms/coverage review and canonical topic resolution.
- Detailed design and operation: [SOURCE-INGESTION-ENGINE-V1.md](../temas-e-fontes/SOURCE-INGESTION-ENGINE-V1.md).


## 17. Transversal Source Intelligence Audit — 2026-12-19

- SIRO-001 in ICS is a documentation-only architecture reference (PR #194 merged 17/12), not a deployed search engine. Reuse source grants, quota reservations, source benchmarking, provenance and adaptive scheduling patterns only; ICS remains paused and no ICS code was copied.
- Biblr's existing Trends collector already supports seven default markets `BR,US,GB,CA,AU,IN,JP`; the initial PR #181 draft accidentally narrowed this to four. Corrected implementation reuses `trend_intelligence.DEFAULT_GEOS`, maps India to `en` and Japan to `ja`, and adds `ja` only to the intelligence query registry (not production localization).
- Removed the GitHub repository-search connector: developer stars are not a Biblr editorial-demand signal.
- Replaced the first draft's custom observation shape with the existing canonical `intelligence_registry.Observation` contract and added metadata readiness through the existing SourceRegistry/CanonicalTopicRegistry.
- Added India BigQuery Sandbox Top/Rising and region-inventory SQL. No query, export or account session was run. Full India-local web search remains unavailable in the current no-card/R$0 boundary; the DDG adapter is query-only and Brave API activation requires a card.
- PIA remains frozen/read-only; AVP remains governance-only. Machine-readable AVP `active-delivery.yml` records Biblr WIP=1 active / ICS paused. Human-readable `ACTIVE-DELIVERY.md` is stale (12/15) and needs separate AVP reconciliation; no AVP file changed.
- Initial PR #181 head `36ddf1dea3644f9aeda8736f3da9be69cd54c731` CI run #2365 failed at `git diff --check` because the new engine document contained trailing whitespace; no test assertion failure was reported. Revised head `cabd0c8e898c444a0d2f4e13fa15df89a52f2f29` run #2366 also found trailing whitespace in the audit document. Both Markdown files have been cleaned; exact-head CI must be rerun before merge.
- Detailed audit: [SOURCE-INGESTION-TRANSVERSAL-AUDIT-2026-12-19.md](../temas-e-fontes/SOURCE-INGESTION-TRANSVERSAL-AUDIT-2026-12-19.md).


## 2026-12-19 — Source Ingestion Engine checkpoint

Current operational checkpoint: [SOURCE-INGESTION-CHECKPOINT-2026-12-19.md](SOURCE-INGESTION-CHECKPOINT-2026-12-19.md).

PR #181 remains open and unmerged on `feat/source-ingestion-engine-v1`, head `07fc6af212c9065f78db0759ed3c7e02eb008acf`. Exact-head CI: `charon-windows` PASS, `authority-worker` PASS, `testes` FAIL (1 failed, 1033 passed, 26 subtests passed). The sole failure is `test_trends_market_limit`: curated-locale validation currently runs before the maximum-market-count guard. Next action is to move the count guard before locale validation, retain both checks, and rerun exact-head CI. Do not merge until all required checks pass.

The transversal audit is complete. SIRO-001 in ICS is a documentation-only architecture reference; reusable patterns were recorded without copying ICS code. Biblr's four-provider ingestion path, canonical Observation integration, source isolation, deduplication, bounds, India Trends coverage and BigQuery Sandbox SQL pack are documented. India BigQuery queries were not executed; no live sources were homologated. India-specific GDELT publisher-country filtering remains an uncommitted experiment and is outside current PR acceptance. No scheduler, OAuth, credentials, deployment, new dependency, billing or cost was introduced. ICS remains paused; PIA frozen/read-only; AVP governance-only.

## 2026-12-20 — PR #181: Trends market validation order

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE. PR #181 branch `feat/source-ingestion-engine-v1` resumed at `959126f0ff48251a5105e2d7a6dcdc3123b6ad54`; CI #2375 stopped at the PR-wide whitespace check in `testes`; `authority-worker` and `charon-windows` passed.
- `vbp/source_ingestion.py` checks the deduplicated market count before the curated locale mapping. Both validations still reject invalid requests before network use. No test was weakened. Removed trailing spaces in the prior checkpoint that blocked the PR-wide whitespace check.
- Reproduced the market-limit error on the original head. After the fix, `python -m pytest -o addopts='' -q tests/test_source_ingestion.py`: 15 passed. `python -m pytest -o addopts='' -q`: 1,034 passed, 26 subtests passed. `git diff --check`: PASS. Independent review: false.
- AVP canonical focus unchanged; the existing ICS/PIA transversal audit remains applicable to this validation-only fix. No cross-repository changes, new dependency, live source collection, billing or publication. BigQuery export and source approval still pending; M2-01C NOT_RUN.
- Next action: verify required GitHub Actions jobs on the exact new PR head before any merge.

## 2026-12-20 — M2-01B: benchmark gratuito e recorte Brasil

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE; baseline PR #181, `ab8e2ee29065674c04d331e3b1eb325f0e3ef480`, CI #2377 PASS. Benchmark documental: [matriz, gates e recorte](../planos-antigos/M2-01B-FREE-SOURCE-BENCHMARK.md).
- Wikimedia Pageviews e GDELT DOC selecionados para avaliação técnica de atenção e cobertura. Cota operacional DOC não verificada; bloqueio de chamadas mantido. Sem CSV como dependência, ranking ou implantação. A prova proposta limita a rodada a 4 chamadas, sem retry e com reserva prévia; esses limites ainda não estão implementados nesta PR.
- Reuso: benchmark e orçamento do Biblr MVP 1, políticas SIRO/AVP e aprendizado sanitizado PIA. 60 testes offline e 26 subtestes PASS na base; nenhuma nova captura de dados, credencial, ativação ou gasto incremental.
- Próxima ação (Biblr): validar e registrar a cota operacional da segunda API gratuita antes da rodada na nuvem.

## 2026-12-20 — M2-01B: piloto Brasil executável offline

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE. Base da PR #182: 620c8fa9f9d78efbe905e91b3ff212eadac2c2b1, CI #2379 PASS. [Recorte, controles e uso da CLI](../planos-antigos/M2-01B-FREE-SOURCE-BENCHMARK.md).
- Novo sources pilot-plan gera quatro pedidos determinísticos e hashes; replay em fixtures reutiliza os conversores, reserva antes de cada leitura e interrompe a fonte em erro. Não carrega configuração, não abre SQLite e não faz rede. É um teto de replay, não reserva durável no provedor.
- Verificado: suite Python 1.045 testes e 26 subtestes PASS; smoke pelo scripts/vbp.py com quatro fixtures, quatro tentativas offline e 0 chamadas de rede. git diff --check e compileall PASS. Independent: false. CI do novo commit pendente na preparação.
- Reuso da auditoria Biblr/ICS/PIA/AVP da #182: casos fixos, reserva antecipada, escopo limitado e trilha com dados sanitizados. Não há alteração transversal, custo, deploy, credencial, produção ou publicação. M2-01B segue parcial, M2-01C NOT_RUN.
- Próxima ação (Biblr): validar e registrar cota e termos da segunda API gratuita antes de habilitar uma rodada de rede.

## 2026-12-20 — M2-01B: trava persistente de cota, sem coleta

- [Checkpoint, evidência e retomada](MVP2-RETOMADA-2026-12-20.md). Biblr MVP 2 ACTIVE; cota de uma rodada reservada no State antes do futuro transporte. Quatro tentativas totais, sem reset nem retry; tentativa pendente bloqueia novo despacho.
- Testes offline: 1.066 testes e 26 subtestes aprovados. Nenhuma API chamada; a integração HTTP permanece pendente. Próxima ação: acoplar a trava e verificar com transporte simulado.

## 2026-12-21 — M2-01 evidence projection into opportunity briefs

- Active BIBLR-MVP2-MOTION-001, IN-SCOPE, WIP=1; baseline PR #196
  head dc53de04482d0c2a83475b8e3f73f807f94ad579, CI #2412 SUCCESS.
- Reuse the canonical receipt verifier, observation registry and editorial
  assessment; optional local evidence projection preserves bibliography,
  exact-series attention and search interest separately. Unmatched identity,
  incompatible windows, missing values, metadata-only and raw-reverified
  captures are distinguished; no normalized score or ranking.
- 9 opportunity, 12 cloud and 5 anchor unittest cases PASS; compileall and
  diff check PASS. Full pytest NOT_RUN locally (pytest unavailable); a
  simulated receipt-to-card regression PASS under a standalone test
  adapter (no actual pytest runner; hosted CI still pending). No independent review. No network, live source request, cost, new dependency,
  rights promotion, deployment or stored runtime data in this change.
- Transversal: prior Biblr #197 / AVP #41 assessment retained, with motion
  criteria deferred to their approved gates. ICS paused; PIA frozen; AVP
  canonical active delivery unchanged. No external tooling benchmark needed
  for this reuse-only offline change. M2-01B partial, M2-01C NOT_RUN.
- Next: verify exact-head CI and validate the projection against existing
  private evidence; no new live collection or theme selection.

## 2026-12-21 — M2-01 receipt-only editorial review

- Active BIBLR-MVP2-MOTION-001, IN-SCOPE, WIP=1; PR #196 baseline
  9f300e89829e41f80f5e66f35a5a737447ae2310, exact-head push #2419
  and PR #2420 SUCCESS. No merge assumed.
- Added optional offline operator review through the existing read-only
  receipt verifier and two-way editorial evaluator. No country fixtures
  required. Per-plan subject summaries mark absent captures unknown,
  edition window completeness and candidate bibliography separately.
  Free proposals only link through curated unambiguous identity.
- Output minimizes operational data: no raw counts of views, DOI, captured
  titles, paths or capture hashes. No score, source promotion, actual market
  attribution or recommendation. Existing live round is not reopened.
- 13 opportunity, 12 cloud and 5 anchor unittest cases PASS; standalone
  simulated receipt-to-card and receipt-only review PASS; compileall, CLI
  help and diff check PASS. Full local pytest NOT_RUN (unavailable); new
  hosted CI pending; independent false. No runtime data or new API calls.
- Transversal: reuse Biblr #197 / AVP #41 audit; no changes to WIP, roadmap,
  ICS/PIA or providers. No external research required for offline reuse.
- Next: owner-run read-only pilot-opportunities on the existing private
  State to confirm real receipt review before demand-source validation.

## 2026-12-21 — M2-01 persisted market-trend review

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1; PR #196 prior head
  e45f0fd2babc43aa6dae466986af8b8f326ad2c4; exact-head CI #2422/#2423
  SUCCESS. Operator-provided summary reports receipt review PASS without
  new provider requests; primary captures were not independently inspected.
- Added bounded read-only `sources market-opportunities` from existing
  `trends.rss` observations; shared canonical topics and editorial cards.
  Exact latest UTC snapshot per country, payload identity consistency,
  missing/ambiguous evidence unknown, no absolute volume, score, cross-market
  aggregation or recommendation. No schema creation, new dependency or
  collection. No raw runtime data is part of this commit.
- Tests: `python -m unittest discover -s tests -p test_market_opportunities.py -q`
  (6 PASS), `test_country_opportunities.py` (13 PASS). CLI help, compileall and
  diff check PASS. Full pytest NOT_RUN (pytest unavailable locally; direct
  source-ingestion/editorial test imports unavailable for the same reason).
  Hosted CI for this change pending; independent: false.
- Transversal: AVP canonical board scope unchanged (still blocked on actual
  Trends/Alerts data); ICS paused, PIA frozen; prior #197 / AVP #41 cinematic
  audit retained. Official Google Trends Trending Now documentation supports
  RSS for country/region trend discovery, not absolute demand
  (https://support.google.com/trends/answer/3076011). Official Trends API
  alpha access and BigQuery Sandbox schema/account validation are deferred;
  no live API, sandbox query, paid resources, or manual CSV required for
  this offline feature. No new adapter for an unverified provider.
- M2-01B remains PARTIAL; M2-01C NOT_RUN. Next: confirm exact-head CI; later
  a separately authorized, zero-cost, bounded RSS validation in permitted
  runtime. No theme selection or audiovisual gate advance.

## 2026-12-21 — Incremental transversal audit and BR/US pilot preparation

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1, R$0 incremental.
  Biblr #197/#198 and AVP #41/#42 merged. #196 audited baseline
  74c2de087b0c75feb8c3276068ed1c40fac7196d, exact-head push #2428 and PR
  #2429 SUCCESS (1,253 tests + 87 subtests on push); DRAFT, not main.
- [MVP2 roadmap §11](../planos-antigos/MVP1-CLOSURE-MVP2-PLAN.md#11-complemento-incremental-de-auditoria-editorial-e-cinematográfica--21122026)
  reconciles competitive intelligence, narrative analysis, task benchmarks,
  motion and sync; no new stage/engine/provider or commercial theme.
  ICS paused, PIA frozen, AVP WIP unchanged. Owner approves BR/US validation;
  actual allowed runtime still unavailable. No real RSS request issued.
- 8 focused market + 13 existing country unittest cases PASS including
  exact BR/US HTTP contract with simulated opener and partial failure
  without retries. Full local pytest NOT_RUN (not installed); hosted CI
  for this delta pending; no independent review. No actual trend data,
  secret, runtime State or private report included. M2-01B PARTIAL/BLOCKED,
  M2-01C NOT_RUN. Next: execute one bounded BR/US RSS round in an authorized
  runtime with permitted egress and private persistent storage.

## 2026-12-21 — M2-01 temporal presence review (offline)

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1, R$0 incremental.
  Baseline #196 8f1788ff5d8c76e59453a462cc98c5e7579756b1, exact-head
  push #2430 and PR #2431 SUCCESS (1,255 tests + 87 subtests on push).
  PR remains DRAFT, not main.
- Reuse `market_opportunities.py` and persisted canonical RSS observations:
  one latest persisted snapshot per UTC date, bounded 1–30 days, default 14,
  max 500 rows/snapshot and two markets. Record valid/missing/invalid dates,
  exact listing days, same/distinct payload counts, no gap imputation.
  Same-day identical payload deduplication and censored feed selection mean
  this is not full-day coverage or independent evidence. Historical
  curated owner-topic listing and exact-text review hints kept separate.
  No score, normalized demand, actual audience, or ranking.
- Transversal: incremental #197/#198 and AVP #41/#42 audit reused;
  canonical AVP WIP=1 remains unchanged; ICS paused, PIA frozen. Existing
  `trend_intelligence` historical CSV logic and `opportunity_evidence`
  exact-series analysis preserved; no parallel collector, external
  research, new provider/dependency, data or production changes.
- `python -m unittest discover -s tests -p test_market_opportunities.py -q`
  14 PASS (6 additional temporal cases); country opportunities 13 PASS.
  Compileall, CLI help, diff check PASS; full local pytest NOT_RUN
  (pytest unavailable). Hosted CI for this head pending. Independent: false.
  No live requests; no real RSS data inspected.
- M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN: owner authorization BR/US
  recorded; allowed execution environment still unavailable. Next:
  execute one bounded BR/US public RSS round in permitted runtime with
  private persistent State and verify collection/read-only report.

## 2026-12-21 — M2-01 unified research evidence in market briefs

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1, R$0 incremental.
  #196 baseline 53ba34401d8b68e4ba5aedad972478a753584459, exact-head
  push #2432 and PR #2433 SUCCESS (1,261 tests + 87 subtests on PR);
  draft, not main. Canonical portfolio unchanged; ICS paused, PIA frozen.
- Reused `opportunity_evidence.build_index/for_identity` in
  `market_opportunities.py`: opt-in bounded local observations and
  existing receipt with original pilot date, default configured State or
  explicit private DB. Curated-only identity, no new collection or fixture
  requirement; source, unit, market, window/payload preserved, no score.
  Same research evidence for discovery and owner proposal, including
  curated owner without RSS. Invalid requested input fails closed; partial
  receipt and unattached rows explicit. No promotion of technical topics
  or disclosure of private runtime evidence.
- 20 market and 13 country unittest cases PASS (six extra market tests);
  compileall and diff check PASS. Added end-to-end synthetic fixture
  receipt re-verification + RSS integration test for hosted CI; local
  pytest unavailable, not yet run locally. Independent: false.
- Transversal: #197/#198 and AVP #41/#42 audit retained; reused existing
  Biblr contracts in place instead of another collector, index or evaluator.
  No new provider, dependency, workflow, research or data collection.
  M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN. Owner BR/US authorization
  retained. Next: run one authorized BR/US RSS round on a permitted runtime
  with private State and verify the resulting evidence; no theme selection.

## 2026-12-21 — M2-01 exact-round market projection

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1, R$0. PR #196
  baseline f2096d8cbc57d5778eed089c42718138229a9a89; exact-head push
  #2434 and PR #2435 SUCCESS. Draft, not main.
- Fix: require successful market + exact snapshot ID + timestamp before
  projecting RSS. Read back canonical metadata against the exact
  country/day/payload; report per-market collection and projection
  status/counts through the existing source ingestion ledger and CLI.
  Old snapshots remain reviewable, not evidence of the current run.
  Same-day unchanged payloads may insert zero new observations.
- PASS: 24 market + 13 country unittest cases (4 additional synthetic
  cases for same-second failure, pointer tie, dedup and failed projection).
  Local full pytest NOT_RUN (unavailable); hosted CI pending.
  Independent: false. No raw data, provider, dependency, schema change,
  live request or ranking; rollback by revert.
- Prior transversal #197/#198 and AVP #41/#42 audit reused. Canonical AVP
  delivery remains active, ICS paused, PIA frozen. M2-01B PARTIAL/BLOCKED;
  M2-01C NOT_RUN. Next: execute the already-authorized, single BR/US
  round in permitted runtime with private persistent State; review
  sanitized per-market result without retrying failures.

## 2026-12-21 — M2-01 comparable historical index description

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1, R$0. #196 baseline
  8e9d9ec625bcf6a61cb5383e9aa050e9b8b32f31; push #2436 and PR #2437
  SUCCESS (1,272 tests + 92 subtests on push); DRAFT, not main.
- Reused `opportunity_evidence.py`: relative-interest profiles compare
  two equal-count consecutive slices of a single structurally valid
  export (14+14 daily, 4+4 weekly, 6+6 monthly). Report medians, peaks,
  index zero/positive counts and end age; no inferred demand or score.
  Reject incomplete/missing/censored comparisons; no nonmarket metric
  promotion. Existing two-way briefing unchanged apart from new metadata.
- 27 market + 13 country unittest PASS; three added synthetic converter/
  card tests. Full local pytest NOT_RUN (unavailable), hosted new-head
  CI pending, independent false. No live collection, new dependency,
  schema, public runtime evidence or theme selection. Rollback by revert.
- Transversal: #197/#198 and AVP #41/#42 audit reused; canonical WIP
  unchanged, ICS paused, PIA frozen. M2-01C NOT_RUN. Next: validate an
  authorized comparable historical source input with existing offline CSV
  converter and report; keep actual evidence private, no ranking.

## 2026-12-21 — M2-01 multiple independent historical input bundles

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1, R$0. PR #196 baseline
  8ae44e29632301bb1d86d37275ce437714863d10; exact-head push #2438 and PR
  #2439 SUCCESS (1,275 tests + 92 subtests); DRAFT, not main.
- Reuse existing loader and index for up to four repeated observation
  bundles with 500 total rows, per-bundle digests, per-series provenance,
  duplicate-export rejection, no cross-file stitching. Both market and
  country opportunity commands share it. Compatibility for one input.
- Official documentation: Trends alpha access/cost not confirmed, CSV
  is a local validation fallback not automated transport, BigQuery top/
  rising is censored discovery. No new account, call or provider.
- 30 market + 14 country + 7 trend-observations unittest PASS; four
  additional synthetic regressions; compileall and diff check PASS.
  Full local pytest NOT_RUN (unavailable), hosted CI pending. Independent:
  false. No private runtime evidence, theme or rank. Rollback by revert.
- Transversal prior #197/#198 and AVP #41/#42 audit reused; WIP unchanged.
  Next: validate permitted historical input by market, preserve export
  context, run existing offline report; M2-01C remains NOT_RUN.

## 2026-12-21 — M2-01 strict daily historical export context

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1, R$0. Baseline PR #196
  remote 285b560562633ef6b25260b1ddfe5c5b68d9606d; exact-head push #2440 / PR
  #2441 SUCCESS (1,279 tests + 97 subtests per earlier push checkpoint).
  Draft, not main.
- Reuse the existing CSV parser/converter, bounded JSON validation and
  observation bundle contract. Optional strict local capture declaration
  requires exact raw SHA, country suffix, single query, daily date coverage,
  completed periods, no duplicate rows or missing cells, and a supported
  declared category/property/query type/locale/timestamp. Censored remains
  null. The audit binds context, raw bytes and canonical bundle hash; it
  does not attest settings or transport. No new provider, DB or dependency.
- 14 trend-observations, 30 market and 14 country unittest PASS; seven
  additional synthetic tests, compileall/diff check PASS. Full local
  pytest NOT_RUN (module not installed), hosted new-head CI pending;
  independent false. Rollback by revert; legacy parser import semantics
  and observation schema preserved. No external source request or actual
  runtime evidence published.
- Transversal: previous #197/#198 and AVP #41/#42 audit reused. AVP canonical
  board/YAML/focus policy refreshed; same delivery, ICS paused, PIA frozen.
  Central next action retains historical-data gate; no state transition.
  No new external tooling research justified for local integrity reuse.
- Next: validate a permitted authentic historical export with its exact
  capture settings using strict converter and existing private cards;
  M2-01C NOT_RUN. No inferred demand, source promotion or theme selection.

## 2026-12-21 — M2-01 experimental published historical estimates

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1, R$0. Baseline PR
  #196 remote 990d205de1cd5312c947b3ad22876e4d5c493245; exact-head
  CI #2442/#2443 SUCCESS (1,286 tests + 125 subtests on push); draft.
- Documentary benchmark: official Google Trends Datastore curated files
  are not live arbitrary-query history. Published Cleanor Search Index
  monthly estimates are a fixed-vocabulary candidate, declared English
  locale, license/provenance claims only. Google Ads docs distinguish
  approximate volumes and possible close variants. See source links and
  constraints in COUNTRY-OPPORTUNITY-BRIEFS.md.
- Added optional offline experimental adapter, no registry promotion or
  acquisition client. Reuse bounded JSON, version 1 observations, exact
  series grouping, existing opportunity cards. Separate 6+6-month
  descriptive estimated-search profile; unknown coverage, no demand,
  rank or eligibility. Config remains unchanged.
- 6 new synthetic converter/card/readiness unittest PASS, 30 market,
  14 country and 14 Trends converter PASS; compileall/diff PASS. Full
  local pytest NOT_RUN (unavailable), hosted new-head CI pending;
  independent false. No new dependency, cost, live provider activation,
  private data publication or DB migration. Revert rollback.
- Prior #197/#198 and AVP #41/#42 transversal audit retained; canonical
  AVP unchanged, ICS paused and PIA frozen. Next: **review the candidate's
  source rights/provenance and scope for sustained automated history**;
  the official arbitrary-query historical gate and M2-01C remain pending.

## 2026-12-21 — M2-01 free-topic historical query review

- BIBLR-MVP2-MOTION-001 ACTIVE, IN-SCOPE, WIP=1, R$0. #196 baseline
  24e13cf41c619b6459a8d6cabd653ee27aceb902; exact-head push #2444
  / PR #2445 SUCCESS (1,292 tests + 144 subtests on push), DRAFT.
- Both existing opportunity entrypoints expose separately reviewable
  literal owner-query historical series for a new/ambiguous topic.
  Selected national market, exact text and locale, recognized metric only;
  future captures excluded; exact bundle/series checks reused. Unattached
  rows remain unattached; zero metadata eligibility for unresolved topics,
  no canonical merge, relation/recommendation or scoring.
- PASS: 32 market, 15 country, 6 published-estimate and 14 Trends converter
  unittest cases (three new synthetic cases); compileall and diff check
  PASS. Full local pytest NOT_RUN (module missing); new-head CI pending.
  Independent: false. No network data collection, dependency, migration,
  runtime evidence publication, provider activation or theme choice.
- Source benchmark refreshed via official docs: alpha best fit for
  arbitrary queries, eligibility/cost/terms not established; BigQuery
  Sandbox only complementary discovery and US DMA scope; fixed publisher
  vocabulary not adopted. No redundant acquisition adapter.
- Prior #197/#198 and AVP #41/#42 audit reused; canonical YAML, board and
  focus policy refreshed; ICS paused, PIA frozen. No portfolio transition.
  Rollback by revert. M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN.
- Next: verify official Trends alpha access and zero-cost applicable
  conditions before an actual adapter/live validation. No enrollment,
  approval, terms acceptance or access assumed by this checkpoint.


## 2026-12-21 — M2-01 historical trend candidate discovery

- BIBLR-MVP2-MOTION-001 ACTIVE, IN-SCOPE, WIP=1, R$0. PR #196 baseline
  f9fde1fd570dc81d43e665d4579256e8f5ce6440; exact-head push #2446 / PR
  #2447 SUCCESS (1,295 tests + 144 subtests), draft.
- Optional `--include-historical` extends the existing read-only report,
  not a second collector or ranking engine. One combined candidate limit;
  latest persisted candidates first; history-only candidates retain one
  validated representative per market and evidence separated from latest
  listings. Curated identity and unresolved exact market scopes retained.
- Synthetic tests cover disappearance from latest feed, curated owner
  linking, unresolved market separation, limit/order, invalid/superseded/
  out-of-window/future snapshots, read-only State and zero network requests.
  PASS: 35 market, 15 country, 6 published-estimate and 14 Trends
  converter unittest cases (70 total); compileall/diff check PASS.
  Full local pytest NOT_RUN (unavailable); new-head hosted CI pending.
  Independent: false. No deployment, live collection, production data
  publication, dependency or DB migration. Rollback: revert.
- Official-documentary runtime comparison recorded in
  COUNTRY-OPPORTUNITY-BRIEFS.md; Cloudflare candidate only, no service
  selected or activated. Google Trends alpha optional; access and cost
  unverified. Prior #197/#198 and AVP #41/#42 audit reused; canonical
  AVP board/YAML/focus unchanged, ICS paused, PIA frozen.
- Next: qualify a permitted free scheduled runtime and private durable
  storage/export before actual bounded acquisitions. Preserve existing
  Python/SQLite, source contracts, M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN,
  demand UNKNOWN, no ranking or commercial theme chosen.


## 2026-12-21 — M2-01 portable RSS capture qualification

- ACTIVE BIBLR-MVP2-MOTION-001, IN-SCOPE, WIP=1, R$0. PR #196 baseline
  c4f2079903ff7ee24418944105e73543b5760d84; push #2448 / PR #2449
  SUCCESS (1,298 tests + 144 subtests), draft and not merged.
- `rss-capture-review` validates an explicitly pinned private manifest,
  exact URL hashes, capture time/country, bounded raw file hashes and
  sizes; reconstructs an isolated SQLite using the existing projection
  and market opportunity report without network or operational State.
  Synthetic 14-day/28-capture/7 MiB maximum replay PASS; missing days,
  tamper, invalid inputs and repeated payload semantics covered.
- 8 RSS review + 35 market + 7 cloud rehearsal + 5 cloud plan + 15
  country + 14 Trends + 6 published-estimate unittest cases PASS (90).
  Full local pytest NOT_RUN (unavailable); compileall/diff check PASS.
  New-head hosted CI pending; independent false. Rollback: revert.
- Cloudflare candidate only; official RSS export, free quotas, CPU,
  D1 database/export/retention constraints documented. No matching
  Workers/D1 connector found. No new dependency, provider deployment,
  network collection or change to canonical State or Charon authority.
  PythonAnywhere new free accounts lack scheduled tasks. Existing
  Biblr/ICS/PIA/AVP audit reused; central YAML, board/focus policy
  refreshed, delivery unchanged; ICS paused, PIA frozen.
- M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN; demand UNKNOWN, ranking false.
  **Next single action:** verify Cloudflare account/free-plan conditions
  and permissions for a separately authorized isolated synthetic
  capture/export/restore experiment (not an RSS collection).


## 2026-12-21 — M2-01 data-only readback qualification

- ACTIVE BIBLR-MVP2-MOTION-001, IN-SCOPE, WIP=1, R$0. PR #196 baseline
  901725d027f0cb32399838d184e70b3a5db50351; CI #2450/#2451 SUCCESS
  (1,306 tests + 144 subtests); draft, no merge.
- `--hex-rows` optional bounded input to existing RSS capture review.
  Exact pinned manifest, row and payload verification, isolated replay;
  SQL input rejected, no provider-specific transport, operational State
  or source grant. Existing file path unchanged. Authorized manual
  synthetic storage/readback/replay PASS; private runtime receipt
  retained separately, no operational identifiers in GitHub.
- 12 RSS review + 35 market + 7 cloud rehearsal + 5 cloud plan + 15
  country + 14 Trends + 6 published-estimate unittest cases PASS (94),
  compileall/diff PASS; local full pytest NOT_RUN (module absent).
  New-head CI pending; independent false. Rollback: revert code; no
  production data migration. Synthetic resource kept isolated.
- Secure Repo Audit article reviewed as methodological reinforcement:
  evidential assertions scoped, negative tests, untested surfaces
  recorded; no external audit tool adoption or certification. Prior
  Biblr #197/#198 and AVP #41/#42 audit reused, AVP YAML/board/focus
  refreshed; ICS paused, PIA frozen. No portfolio transition.
- M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN; demand UNKNOWN. Next:
  prepare a bounded synthetic scheduler and atomic reservation
  rehearsal; actual deployment/scheduling and live sources require
  separate authorization. No live collection started.


## 2026-12-21 — M2-01 offline atomic scheduling rehearsal

- ACTIVE BIBLR-MVP2-MOTION-001, IN-SCOPE, WIP=1, incremental R$0.
  PR #196 baseline ccd742d5802b696bf7d69373b21445738d9fbb6d;
  CI #2452/#2453 SUCCESS (1,310 tests + 151 subtests). Draft, no merge.
- Added isolated synthetic-only scheduled handler, deterministic pre-write
  manifest, SQL schema, local SQLite adapter and tests. Exactly one
  fixed reservation per intact rehearsal database; BR/US batch and
  completion receipt; no retry on uncertain or incomplete mutation.
  No HTTP handler, deployed configuration, routes, source calls,
  operational data or authority changes.
- Local `node --test rss-rehearsal-worker/tests/schedule.test.mjs`:
  8 PASS. `python -m unittest discover -s tests -p test_rss_scheduler_rehearsal.py -v`:
  2 PASS; cross-language portable replay, two fictional cards, no network
  and demand UNKNOWN. Full local pytest NOT_RUN (dependency absent).
  New-head CI pending. Independent false. No runtime claim.
- Transversal: reuse existing capture verifier/pipeline; no Charon,
  AVP/ICS/PIA changes. Official Cloudflare binding/transaction/schedule
  documentation reviewed; earlier #197/#198 and AVP #41/#42 remain scope
  reference. Potential provider retries, CPU, actual D1 and trigger
  permissions not measured. Rollback: revert code; no actual schema
  migration or cloud activation during this cycle.
- M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN; no ranking/theme/audience chosen.
  **Next single action:** qualify one private, free, isolated synthetic
  scheduled execution after specific owner authorization and verification
  that no public routes, paid resources or source calls will be enabled.


## 2026-12-21 — M2-01 private deployment qualification/readback

- ACTIVE BIBLR-MVP2-MOTION-001, IN-SCOPE, WIP=1, R$0; PR #196 draft.
  Exact baseline 2ada2aad114d3858ce985097384f1a46896ed00b; CI push
  #2454 (50856168993) and PR #2455 (50856178374) SUCCESS;
  1,312 tests + 151 subtests, no skips reported. No merge.
- Signed-in provider dashboard inspected read-only: standard Hello
  World flow showed public workers.dev URL and HTTP handler. It was
  closed without deploy or permission change. Existing D1 manual test
  and Charon untouched. No source, token, billing or live trigger.
- Disabled example configuration (no routes, preview, trigger, real
  binding), offline preflight pins expected manifest, single SQL
  data-only ledger readback and exact reconciliation. Empty/uncertain/
  inconsistent receipt cannot authorize automatic retry; successful
  synthetic receipt is not remote runtime/source attestation. Reuse
  canonical Python RSS review. No deployable real config.
- Local Node 14 PASS (including 11 unsafe config variants, receipt
  mismatch/partial/duplicate/foreign evidence), 2 Python integration
  PASS, 12 prior capture-review PASS; full local pytest NOT_RUN
  (module absent); new-head CI pending. Independent false.
- Portfolio canonical AVP YAML/board/focus refreshed, no transition;
  ICS paused, PIA frozen. Official routing/preview/cron docs reviewed.
  Earlier #197/#198 and AVP #41/#42 scope unchanged. No service
  adoption, no claim of provider CPU/cron/transport validation.
- M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN, market demand UNKNOWN.
  **Next single action:** qualify a private deployment channel for
  one authorized temporary synthetic invocation. Do not create a
  public placeholder or use Charon credentials. If credentials or
  permissions are needed, owner must specifically authorize scope.


## 2026-12-21 — M2-01 local workerd/D1 compatibility job

- ACTIVE BIBLR-MVP2-MOTION-001, IN-SCOPE, WIP=1, R$0. Exact baseline
  6e981fa4bbd8bfd7058b026869823dc12d62c4e6; CI #2456/#2457 SUCCESS,
  1,312 tests + 151 subtests. PR #196 draft, not merged.
- Added independent CI job `rss-local-runtime` and synthetic smoke
  harness against Miniflare/workerd from already pinned Wrangler
  4.175.0. No deployments, schedules, cloud credentials or account
  bindings; separate local D1 and disposable persistence path;
  loopback-only network namespace after official npm install.
  Tests scheduled events, disabled/invalid slot, concurrency, repeat
  after restart, batch rollback and pre-write pinned readback.
- Local Node syntax, 14 unit tests and 2 Python integrations PASS.
  Full local pytest NOT_RUN (dependency absent). Official emulator
  NOT_RUN locally (dependency not installed); exact-head hosted
  smoke pending. Independent false. Rollback: revert isolated CI job
  and smoke, no cloud changes or migration.
- Reuse existing schema and readback; official Miniflare docs/SDK API
  checked. AVP YAML/board/focus unchanged; ICS paused, PIA frozen.
  No extra production dependency or product scope expansion.
- M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN; market demand UNKNOWN.
  **Next single action:** verify exact-head local-runtime job, then
  qualify private deployment channel. No real source acquisition.

### Miniflare compatibility correction

CI #2459 (head 68df97c) reached the isolated node process and rejected
legacy top-level Worker options (`ERR_VALIDATION`, workers array
required). No scheduled test executed. Adopt the official Wrangler v5
compatibility adapter `convertV4MiniflareOptions()` at the test boundary;
explicitly disable remote cf metadata loading. No changes to production
handler, schema, isolation or package pin. Corrected exact-head CI pending.

CI #2461 (head 99f99b2) reached the official converter but rejected
legacy `modulesRules` discovery. Pass both original source modules
explicitly by name and contents instead of discovery, as supported
by the SDK module-definition API. No source transformation, no
network changes; exact-head smoke still pending.


## 2026-12-21 — M2-01 bounded periodic capture protocol (offline)

- ACTIVE BIBLR-MVP2-MOTION-001, IN-SCOPE, WIP=1, R$0; PR #196 draft.
  Exact prior remote baseline 4f52a34bb6bdcec488b4663b7f85de588388adf6.
  CI #2462 (50859380975) and #2463 (50859391204) SUCCESS, 1,312 tests
  + 151 subtests. Local workerd job 156976887662 PASS, including
  disabled/duplicate/concurrency, persisted reservation and rollback;
  official Miniflare v5 adapter and explicit source modules resolved
  prior #2459/#2461 errors. No actual cloud runtime verified.
- New isolated window protocol with pin before start, fourteen UTC
  noon slots, 15-minute grace, one attempt per country/day, up to
  28 reservations and 7 MiB raw storage theoretical maximum.
  BR/US only as technical markets. Exact URL fingerprint, 256 KiB
  response cap, XML response type, redirects disallowed, abort signal
  20 seconds (caller must honor signal). No default transport, default
  Worker handler or live deploy configuration. Known per-country
  transport rejection recorded; unknown database mutation stops.
  Single sealed plan per intact DB; no reset, retry or migration.
- Read-only three-array ledger review distinguishes unobserved,
  unresolved, failed and captured raw. Raw capture timestamp is returned
  time, not nominal schedule. Export manifest hash derived after readback,
  not pre-write payload attestation. Existing canonical reader verifies
  bytes and reconstructs temporary State; no duplicate signal logic.
  Local 24 Node tests (10 window), 3 Python integrations and 12
  capture-review tests PASS; 28 fixture captures/14 days in replay,
  not real data. Compileall/diff PASS; full local pytest NOT_RUN
  (dependency absent), new-head hosted CI and new window workerd smoke
  pending. Independent false.
- Real source evidence unchanged: owner-reported 21/12 BR/US RSS
  10 items each, one persisted snapshot day per market, 13 days missing
  in the then-current 14-day window. Prior limited bibliographic pilot
  passed. No new data-source calls, actual source grant, run, route,
  schedule, credentials, D1 mutation or operational State write.
  No source homologation, audience/theme selection or ranking.
- Transversal: official D1 row/BLOB limits and Fetch redirect contract
  checked; existing portability and workerd harness reused. Canonical
  AVP YAML/board/focus separately rechecked, unchanged; ICS paused,
  PIA frozen. No scope shift from #197/#198 and AVP #41/#42.
  No provider CPU, quota, real trigger, permissions or practical
  multi-row private readback measured. Rollback: revert candidate
  code; no service/schema deployment to reverse.
- M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN; market demand UNKNOWN.
  **Next single action:** qualify one authorized private, free deployment
  channel for synthetic scheduler validation without a public placeholder.


### Window runtime fixture correction

CI #2464 (10b27e9) passed the prior one-shot workerd smoke, then
failed during window schema initialization: a semicolon within a
standalone SQL comment was incorrectly treated as a statement boundary
by the smoke harness. Strip complete comment lines before splitting
the three repository-controlled simple statements; assert statement
counts. No candidate capture, schema, scope or deployment change.
Corrected exact-head hosted smoke pending.


## 2026-12-21 — Founder-approved integration consolidation

- BIBLR-MVP2-MOTION-001 ACTIVE, IN-SCOPE, WIP=1, R$0. Founder approved
  suspending architecture extensions and consolidating existing work before
  operational validation. No restart of MVP1, new architecture, feature,
  simulator, source, database, provider, security mechanism or scoring
  change. #197/#198 and AVP #41/#42 remain documentary references.
- GitHub verified original main base 250d846719ce7e2a4428448b7326a64a920273cc;
  current main 2e17135158c3a9073add58c8691b1105953268c5 is six commits ahead
  (three documentary paths only, #197/#198). Exact PR #196 prior head
  15ddf2ed3d78903394b3f4b832a57277aa2725bf is 47 commits ahead of the
  common base (83 paths). All 15 heads of #181–#195 are verified ancestors
  (compare behind_by=0 for each); no path overlap with current main delta.
  Preserve both lineages, integrate via #196 targeting main, no squash,
  branch deletion or separate replay of superseded intermediate PRs.
- Previous exact head CI #2466 (50862371082) and #2467 (50862381409)
  SUCCESS: 1,313 tests + 151 subtests; official local workerd job
  156987313274 reports both LOCAL_WORKER_RUNTIME_PASS and
  LOCAL_WINDOW_RUNTIME_PASS (28 fictional rows in 14 days). No actual
  cloud transport/trigger/collection inferred. Existing manual source
  evidence remains bounded; market demand UNKNOWN. No ranking, audience
  or commercial theme chosen. Independent false.
- Consolidation changes only documentation and incorporates the three
  existing main documentary blobs, preserving previously tested code
  and CI. Charon deployment workflow is identical to main, manual
  dispatch only; no activation. Full local pytest not available;
  exact consolidated-head GitHub CI required before merge. Retain all
  intermediate branch refs; consider PRs superseded only after verifying
  their ancestry in main. Rollback via ordinary revert, not history rewrite.
- AVP YAML/board/focus checked unchanged; ICS paused, PIA frozen.
  M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN, no transition. Central status
  still describes the earlier missing-data state; preserve distinction
  between operator pilot and production acceptance.
- **Next single action:** complete the main-targeting integration with
  exact-head CI and verify the merged result. Subsequent work only toward
  operational validation of the existing free/private capture path.


## 2026-12-23 - MVP2 native hybrid pilot

Implemented roadmap 09.06 initial integration. Local hybrid render PASS; 58 targeted tests passed after final fixes. Full suite before final fixes: 1858 tests and 183 subtests passed. Final CI pending. See docs/checkpoints/MVP2-NATIVE-PILOT-INTEGRATION-2026-12-23.md. Next: approved route-to-asset binding (09.05).

- 2026-12-23: Roadmap 09.05 PARTIAL. Native route binding verified locally. Next: enforce approved binding at renderer boundary. See MVP2-APPROVED-ROUTE-BINDING-2026-12-23.md.
### 2026-12-23 — MVP2: integração experimental audiovisual Windows–Colab

Executor reutilizável LTX T2V implementado com workers T5 e LTX isolados, cache persistente, controle de duplicidade, validação técnica e pacote de retorno.

Evidências: 61 testes direcionados aprovados, execução integrada PR337-T2V-003 com código de saída zero, LOCAL_TECHNICAL_PASS no Windows e SHA-256 idêntico ao resultado manual PR337-T2V-002.

Checkpoint: docs/checkpoints/MVP2-COLAB-AUDIOVISUAL-EXECUTION-2026-12-23.md.

Próxima ação: concluir regressão completa e CI, encerrar a integração experimental T2V e avançar para LTX I2V.

Homologação artística, direitos comerciais, recuperação em ambiente novo e autorização de produção permanecem pendentes.