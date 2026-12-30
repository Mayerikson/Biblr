## 29/12/2026 — MVP4: sequência "O Último Brilho", 4 de 5 cenas novas geradas (branch de laboratório, sem merge)

BIBLR-MVP4-GENERATIVE-001 · IN-SCOPE · R$0. O Founder autorizou uma geração por cena, a prévia de 30 s, o MVP4 até 10/01/2027 com no máximo 10 horas dele e o MVP3 em pausa. Registro no AVP em PR aberta (FD-018).

- **Medido:** execução 52623052826; elora-1 a elora-4 PASS em 11,8 a 20,2 s cada; elora-5 NOT_RUN: a cota pediu 170 s e restavam 75 s, com renovação em 23h51. Capacidade observada: cinco clipes de 5 s por dia na conta gratuita.
- **Montagem:** `labs/mvp4/assemble_sequence.py`, só FFmpeg. 20 testes focados PASS.
- **Defeitos vistos:** elora-1 corta o topo da cabeça e a chama passa perto da seda; elora-2 a onda atravessa o casco; elora-3 a mão some atrás do batente; o rosto e o farol mudam entre as cenas.
- **Nota do Founder para a prévia de 25 s: 3,8/5, reprovada.** As imagens ficam foscas. Medido: a nitidez dos clipes (variância do Laplaciano) fica entre 6% e 30% da imagem original; o contraste quase não muda. Hipóteses a testar: decodificador `diffusion` no lugar de `conv` e geração em tamanho maior.
- **NOT_RUN:** escuta do som, voz e integração ao motor. `independent: false`.
- **Próxima ação única:** gerar elora-5 depois da renovação da cota, em 30/12/2026 por volta das 18h55.

## 2026-12-30 · MVP4 · CONGELADO pela FD-040

- Decisão do Founder em 30/12. Nenhuma geração nova; tarefas agendadas desta linha desligadas. A última cena, enviada antes, terminou e está salva (execução 52809165669).
- Relatório final, com o que funcionou, o que travou e o que o MVP7 pode aproveitar: `docs/mvp4/MVP4-RELATORIO-FINAL.md`.
- Não mudar os arquivos `animar-*.yml` nem `labs/mvp4/producao/pedido.toml`: cada mudança neles dispara uma execução.

## 2026-12-30 · MVP4 · Correções da nota 3,9: olho e nome

- **Olho:** o defeito nasceu na imagem do Estúdio, não na animação. Nova etapa `imagem` edita a foto no Kaggle com FLUX.2 klein 4B (Apache 2.0): execução 52801427153, 6 opções, cerca de 80 s cada. A opção 2 virou `labs/mvp4/producao/imagens/cena_011.png`. Rosto, pose, roupa e luz foram mantidos, o que abre caminho para fixar a personagem entre as cenas.
- **Nome:** Elora virou Laura (`trocar` no pedido). Narração refeita: execução 52772039058, 1.215 créditos.
- **Movimento:** cada clipe de uma cena recebe uma ação própria e o olhar segue a narração. Plano: execução 52801493919, 87 s, 24 clipes.
- **Falhas:** edição em CPU não terminou em 1h45 (52772086421, cancelada); falta de memória em uma GPU (52791558080), corrigida dividindo o modelo.
- **Fila do Kaggle:** 37 e 31 minutos de espera hoje. Não gasta cota, mas reforça a necessidade da fila de fornecedores.

## 2026-12-30 · MVP4 · Voz escolhida pelo Founder (ElevenLabs)

- `labs/mvp4/voice_eleven.py`: narra em uma chamada só, com o tempo de cada palavra vindo do próprio serviço. Voz "brazilian male" (`fFEv7mTRDcA78Ib6HgXs`), categoria `generated`: criada pelo Founder por descrição, não é clone. Execução 52769401005, 98,9 s, 1.215 créditos; havia 9.192 livres.
- Conta grátis, sem cartão, declarada pelo Founder em 30/12. **Uso não comercial e com crédito ao ElevenLabs.** Publicar com monetização exige plano pago e áudio gerado durante a assinatura.
- O `original.mp3` está no rascunho `voz-estudio-FAROL002-51475702738-52769401005`; não gerar de novo sem necessidade.
- A voz é mais lenta: clipes prontos podem ser desacelerados até 1,25 vez, com quadros intermediários. O plano das próximas cenas deve ser refeito com esta narração.
- **Nota do Founder: 3,9/5.** Voz aceita. Reparos: o olho esquerdo parece cego na entrada da cena 11, e o nome Elora é difícil de falar.

## 2026-12-30 · MVP4 · Voz do canal no renderizador

- Etapa `voz` nova em `labs/mvp4/renderer.py`: narra o roteiro inteiro com a Thiago (`vbp/motor/voz.py`, do MVP7), escolhe a melhor de três tomadas por bloco e refaz as legendas. Execução 52761756471, 84,0 s, compreensão 0,966 a 1,0, R$ 0, sem GPU.
- Prévia das cenas 7 e 11 remontada com os mesmos clipes: execução 52765707425. **O Founder não gostou da Thiago nesta história;** o vídeo está aprovado.
- A `main` foi trazida para esta branch; a voz e o motor do MVP7 já estão aqui.

## 2026-12-30 · MVP4 · Primeira prévia feita inteira pelo Biblr

- Execução 52660691162, cenas 7 e 11: 5 clipes, 19,3 s em 1080p, com movimento, voz e legenda, R$ 0. Rascunho `render-estudio-FAROL002-51475702738-52660691162`. **Nota do Founder: 4/5.** Único reparo: a voz.
- Kaggle: 11096 s para 5 clipes, cerca de 37 min por clipe de 4 s. Os 5 passaram na conferência automática (nitidez 0,32 a 0,40).
- **Emendas:** sem salto nos três pontos conferidos por quadros e pela diferença entre quadros. Som em -17,3 LUFS, sem silêncio longo; não foi ouvido por pessoa.
- **Defeitos vistos:** cena 7, os retratos mudam de forma e de imagem, e a chama encolhe; a voz diz que ela caminha até a caixa, mas ela já está lá. Cena 11, ela baixa os olhos para o lenço em vez de olhar o horizonte.
- **Causa provável:** todos os clipes de uma cena recebem o mesmo texto de movimento, então a ação se repete. Correção proposta: um movimento por clipe, olhar definido pela narração e nenhuma manipulação de papel.
- **Voz:** passa a ser a Thiago (ZONOS3-Mini), aprovada pelo Founder em 30/12 no MVP7. Kokoro e VoxCPM2 saíram. Áudios do ElevenLabs citados por ele não estão no GitHub nem no Drive.

## 2026-12-29 · MVP4 · Renderizador, primeira versão

- `labs/mvp4/renderer.py` e `renderizador.yml`: do rascunho do Estúdio (roteiro, imagens, voz) ao vídeo com movimento. Uma etapa por execução; o pedido fica em `labs/mvp4/producao/pedido.toml`. Cada etapa para em um release em rascunho.
- **plano (PASS):** execução 52658792418, 11 cenas, 84 s, 23 clipes, cerca de 15 h de GPU grátis. O movimento foi escrito pela IA local (Gemma, sem chave). Rascunho `plano-estudio-FAROL002-51475702738-52658792418`.
- **gerar e montar:** testados só com vídeos sintéticos. NOT_RUN no Kaggle. Cenas longas viram clipes em sequência, cada um a partir do último quadro do anterior; a qualidade dessa emenda ainda não foi vista.
- **Conferência automática:** barra clipe fosco, parado ou incompleto. Aprovou os dois do Kaggle com nota 4 (0,34 e 0,38) e barrou três do LTX (0,11 a 0,17). Rosto, mãos e emoção continuam com o Founder.
- **Falta:** fila de fornecedores, rosto fixo da personagem, botão com tema único (o Estúdio e o renderizador ainda são dois pedidos) e correção automática do que for barrado.

## 2026-12-29 · MVP4 · Segunda versão do farol no Kaggle

- Execução 52647367444, `farol-002`, mesma imagem e semente, R$ 0. Rascunho `animar-kaggle-52647367444`. **Nota do Founder: 4/5, aprovada.** Observação dele: a personagem quase não olha mais para o farol. Próximas cenas: a cabeça e o olhar vão até o objeto, com as mãos paradas.
- Nos quadros vistos: pote parado, chama firme, rosto visível até o fim, câmera quase parada. Nitidez 101 a 115 (a primeira versão ia de 89 a 122).
- Tempo total 3136 s; a decodificação rápida (meia precisão, blocos grandes) caiu de 21 para 3 minutos.
- Regra para os próximos textos: dizer o que fica parado, mexer só uma coisa por vez e pedir o rosto visível.

## 2026-12-29 · MVP4 · Primeiro clipe no Kaggle

- Execução 52632700211: `farol-001` com Wan 2.2 TI2V-5B, 1280x704, 121 quadros, 30 passos, R$ 0. Clipe no rascunho `animar-kaggle-52632700211`. **Nota do Founder: 4/5.** Único reparo: o movimento da vela ficou estranho; com a vela melhor, daria 4,2 ou 4,3. Segunda versão: `farol-002`.
- **Nitidez medida no mesmo tamanho (variância do Laplaciano):** imagem 262, LTX 30 a 44, Kaggle 89 a 122. Cerca de três vezes o LTX, ainda abaixo da imagem.
- **Defeitos vistos:** a personagem vira de costas depois de 3 s e o rosto some; a câmera se move, apesar de o texto pedir câmera parada.
- **Tempo:** 4659 s no total, sendo 50 min de geração e 21 min só para virar vídeo (VAE em blocos pequenos). Essa parte deve ser acelerada antes da próxima geração.
- **Falhas anteriores:** 52627790649 (login recusado, nada enviado) e a primeira tentativa em uma GPU só (falta de memória). Corrigido dividindo o modelo entre as duas T4.

## 2026-12-29 · MVP4 · Fontes gratuitas de vídeo

- **NVIDIA, bloqueada pelo fornecedor.** A chave `GITNVIDIA` é aceita (HTTP 200, 128 funções na conta), mas a rota `cosmos3-nano` responde 404 com e sem chave, apesar de a página oficial ainda dizer "Free Endpoint". Nenhum clipe gerado. Execuções 52625180038 e 52625567087. `labs/mvp4/animate_nvidia.py` fica pronto; testar a rota com corpo vazio antes de tentar de novo.
- `wan2.2-animate-2-14b` na NVIDIA é só para baixar e rodar em GPU própria. Não há endpoint gratuito.
- **Candidatas, dependem de cadastro do Founder:** Kaggle (`KAGGLE_API_TOKEN`), Alibaba Model Studio em Singapura com "Free quota only" ligado (`DASHSCOPE_API_KEY`) e Gemini, só para a voz Charon (`GEMINI_API_KEY`).
- **Ideia do Founder:** fila de fornecedores. Se a cota de um acabar, o próximo assume, mas só entra na fila quem passar na nota de qualidade. Não implementada.
- `elora-5` passa a usar o decodificador `diffusion`, para testar a nitidez. NOT_RUN até a cota renovar em 30/12.

## 29/12/2026 — MVP4: primeira pessoa em movimento com nota 4 (branch de laboratório, sem merge)

BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE · R$0. O Founder liberou a GPU gratuita e até três tentativas; uma foi usada.

- **O que mudou:** `labs/mvp4/animate_scene.py` e o fluxo `Animar cena` animam uma imagem do Estúdio (FAROL002, cena 11) no Space público do LTX-2.5, com o secret `HUGGING`. Um arquivo de cena, uma geração.
- **Medido:** execução 52621533336 PASS; 121 quadros, 1024x576, 24 fps, 5,04 s; 121 s de espera pela cota e 20,2 s de geração; SHA-256 `cceadf4261137c874915d6b74e9ba0fdc5a5a5b6aaaa0f4b1942bb879391ab45`. Execução 52621161433 parou antes de gerar, por nome do secret. 13 testes novos PASS.
- **Nota do Founder: 4/5.** Pontos a melhorar: mão que segura o pote, imagem um pouco fosca, farol sem nitidez.
- **Limites:** `independent: false`. Um clipe só. Som, continuidade entre cenas, cota real por dia e integração ao motor: NOT_RUN. M4-05 continua aberto; nenhum vídeo completo aceito.
- **Próxima ação única:** Founder decide sobre a sequência de 30 s com a mesma personagem. O prazo original vence em 30/12/2026 e precisa de decisão.
## 30/12/2026 — MVP3 encerrado como PARTIAL, absorvido pelo MVP7 (documental, em revisão)

[Encerramento e aprendizados](docs/mvp3/MVP3-CLOSURE-2026-12-30.md). BIBLR-MVP3-ENGINE-001 encerrada por decisão do Founder; efetiva no merge. Sessões 00 a 08 integradas; 09 a 14 passam às etapas 1, 2 e 4 do MVP7. Checklist de qualidade levado ao [escopo do MVP7](docs/mvp7/MVP7-PRODUCT-SCOPE.md). Só documentos mudaram; MVP4 intacto; R$0. NOT_RUN: render, voz, celular. `independent: false`. Rollback: reverter a PR. Próxima ação única: Founder dar nota à segunda versão do vídeo na #413.

## 29/12/2026 — M4-05 optional phase and occlusion QA (code PR in review)

FD-017 ACTIVE/P0 · IN-SCOPE · WIP=1 · R$0. Founder authorized one isolated offline QA increment in response to the prior explicit proposed phase/occlusion implementation; remaining original balance previously confirmed, actual cumulative time UNKNOWN, stop at five accumulated Founder hours or 30 Dec (first reached). AVP #137 main 83b4f973996fa274d134218d3068578abb35bfbc, CI 52531572932 SUCCESS; Biblr #409 main 2cb9b42ed378ccfdcb5c464225062ae0adbb5a25, CI 52457905561 SUCCESS. New opt-in phase-aware observation audit wraps existing v1 unchanged; binds exact plan/phase/evidence/annotations, rejects premature absence, unsupported occluder, reappearance and cumulative upward reversal during declared descent, and distinguishes witnessed expected occlusion from missing object. 24 new + 70 baseline focused unittest PASS; full local pytest NOT_RUN (unavailable). No media, runtime, provider, GPU, dependency, incremental spend, artistic acceptance, or milestone promotion; H6 retrospective evidence unpaired, original manifest/provenance/rights/authority/cost UNKNOWN. M4-05 OPEN, 5/12 formal milestones, 0/4 full videos. Founder review and exact-head CI before merge; no automatic retry or generation. [Evidence and portable prompt](docs/mvp4/M4-05-CINEMATIC-CONTROL-CHECKPOINT-2026-12-28.md).

## 29/12/2026 — M4-05 ground contact and rolling previs (code PR in review)

FD-017 ACTIVE/P0 · IN-SCOPE · WIP=1 · R$0. R5 editorial APPROVED, H5 genuine local proof technically PASS but artistic 3.8/5 REJECTED (sliding/floating); AVP #136 merged and main CI SUCCESS, subsequent feedback preserved in its PR comment. New offline extension reuses the cinematic plan, native trajectory and transversal #110/#111 methods: circle/oval support, coupled roll and displacement, ground clearance, anchor/terminal checks and numerical slip counterexamples. 23 new + 47 existing focused unittest PASS; no new media, runtime, dependency, inference, GPU or spend. Fixture-only; no real pixel calibration, fall simulation, artistic approval or milestone advance. See [checkpoint](docs/mvp4/M4-05-CINEMATIC-CONTROL-CHECKPOINT-2026-12-28.md). Next: exact-head CI and Founder merge; no automatic render or retry. Original limits unchanged.

## 29/12/2026 — M4-05 observation gate against cinematic plan (code PR in review)

FD-017 ACTIVE/P0 · WIP=1 · R$0 · no runtime changes. [Evidence and resume](docs/mvp4/M4-05-CINEMATIC-CONTROL-CHECKPOINT-2026-12-28.md). #407 integrated `fffea741434a914e95aad75c7360c907c93bad04`, PR/main CI SUCCESS. New offline gate: 15 new + 32 existing tests PASS; preserved real contact sheet manually annotated 18 duplicate samples / 26 reviewed, 2 uncertain; BLOCKED/UNPAIRED, no automated detection or artistic acceptance. R5 editorial pending, 5/12 (41.7%), zero full videos accepted. Next action: exact-head CI and Founder review/merge; no new media until existing explicit gates.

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

[Relatório](docs/mvp3/sessions/SESSION-04-EDITORIAL.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Tema do owner: Abraão, de Ur a Siquém (Gênesis 11:31 a 12:7). Brief com quatro títulos, três capas descritas, gancho, fatos com passagem, pontos de divergência entre igrejas e teto de 105 palavras em até 60 s. Embalagem é hipótese, sem teste com público. O Atlas ainda não tem mapa para Ur, Harã e Siquém. Só documentos mudaram. Suíte completa PASS. NOT_RUN: roteiro final, imagem, voz, vídeo, originalidade dos títulos, revisão teológica independente, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner revisar o PR da sessão 04.

## 2026-12-25 — MVP3 sessão 03: decisão de oportunidade, PARTIAL

[Relatório](docs/mvp3/sessions/SESSION-03-OPPORTUNITIES.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Dois modos com a mesma regra em `scripts/theme_opportunities.py`: recomendar temas e avaliar um tema do owner. Reusa `editorial_opportunity.py` e os sinais guardados, sem nova coleta. Proposta: testar Paulo de Tarso; depois Moisés e Abraão, empatados. Temas do owner: Jó, não no Atlas; Apocalipse e Neemias, sem dado válido. Demanda por vídeo e público não medidos: nota geral não calculada e nenhum "produzir". YouTube lido por título, em quadro separado, fora do Git. Suíte completa PASS. NOT_RUN: vídeos assistidos, coleta de Neemias, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner revisar o PR da sessão 03 e indicar o tema da sessão 04.

## 2026-12-25 — MVP3 sessão 02: complemento YouTube

[Relatório](docs/mvp3/sessions/SESSION-02-YOUTUBE.md). Leitura pública autorizada pelo owner: 60 de 60 buscas, 794 vídeos, R$ 0. Dados isolados, sem alteração, fora do Git e temporários (até 19/01/2027), pela política da API. Não entram em nota calculada. Pertinência dos vídeos NOT_RUN. A sessão 02 segue PARTIAL. Suíte completa PASS. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner revisar o PR do complemento.

## 2026-12-25 — MVP3 sessão 02: sinais do mercado, PARTIAL

[Relatório](docs/mvp3/sessions/SESSION-02-MARKET.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. Mercado aprovado: YouTube horizontal, Brasil, pt-BR, evangélicos adultos. Sinais reais da Wikimedia e do Google Trends guardados em `data/mercados/`, reutilizáveis sem rede por `scripts/market_signals.py`. GDELT recusou (HTTP 429); YouTube fora por exigir chave; público não medido. Corrigida a leitura da lista por país com dados reais. Coleta pelo GitHub Actions: exceção única do owner, já usada. Suíte completa PASS. NOT_RUN: GDELT, YouTube, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner revisar o PR da sessão 02.

## 2026-12-25 — MVP3 sessão 01: rotas qualificadas

[Relatório](docs/mvp3/sessions/SESSION-01-HYBRID-ENGINE.md). Entrega ativa: BIBLR-MVP3-ENGINE-001, IN-SCOPE, R$0. O motor atual montou dois clipes Atlas com legenda e som, com narração silenciosa. Tarefas qualificadas em `config/rotas-mvp3.toml`; demonstração em `scripts/mvp3_routes.py`. Roteiro: Gemma 4 12B, com leitura obrigatória do Founder. Cenas, mapa, legenda, som e montagem: código. Tema para fatos: não qualificado. Voz Charon: aguarda autorização. Ainda não ligado ao pipeline; nada em `vbp/` mudou. NOT_RUN: Charon, episódio completo, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner revisar o PR da sessão 01.

## 2026-12-25 — MVP3 G0: estilo Atlas com nota 4

[Decisão](docs/mvp3/G0-DECISION-2026-12-25.md). O Founder deu nota 4 ao Atlas, animado por código, e 3 à pintura. Voz preferida: Charon. Protótipo guardado como evidência; nada foi ligado ao motor. R$0. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner revisar o registro e a entrega ativa no AVP.

## 2026-12-24 — Encerramento do MVP 2

[Registro completo](docs/checkpoints/MVP2-CLOSURE-2026-12-24.md). Decisão do owner, efetiva ao integrar esta PR: o MVP 2 termina sem o resultado desejado, porque entrega imagens com movimento de câmera e não vídeo. O roteiro fiel à história aprovada fica como defeito documentado, sem correção agora. Nenhum desenvolvimento autorizado. Uma próxima fase só deveria começar depois de o owner dar nota 4 ou mais a um clipe com movimento real. `independent: false`. Próxima ação única: owner decidir a próxima entrega no AVP.

## 2026-12-24 — B5: narração longa demais é cortada por frases

[Guia](docs/STUDIO.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001, IN-SCOPE, R$0. Corrige um defeito real: na execução 51514836495 o roteiro veio com 164 palavras para um limite de 134, e a segunda tentativa devolveu o mesmo texto. Agora, quando o tamanho é a única falha de uma ficção, o modelo ordena as frases por importância e o código corta frases inteiras e confere a contagem. A primeira e a última frase ficam. Ordem inútil mantém a recusa. Sem dependência nova. Linux: suíte completa, contagem no PR. NOT_RUN: Windows, avaliação artística. `independent: false`. Rollback: reverter o PR. Roteiro da versão 2: gerado e não recomendado; ver o encerramento.

## 2026-12-24 — B4: Estúdio vertical, com parada para revisar o roteiro

[Guia](docs/STUDIO.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001, IN-SCOPE, R$0. O fluxo Estúdio aceita formato vertical 9:16 de até 60 s, com legenda na imagem, e pode parar no roteiro. As imagens podem partir de um roteiro já aprovado em outra execução. O padrão horizontal não muda. História escolhida pelo owner: pescador, garrafa e resposta. NOT_RUN até registro na PR: imagens verticais reais, narração Charon do episódio, Windows. `independent: false`. Rollback: reverter o PR. Próxima ação única: owner aprovar ou ajustar o roteiro.

## 2026-12-24 — B3: rota gratuita da Charon para um episódio

[Guia](docs/VOICE-PROFILE-CHARON.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001, IN-SCOPE, R$0. Trazida da PR #164 só a parte de voz: rota `developer-free` com teto zero, autorização por episódio presa aos textos exatos e uma nova tentativa revisada por cena. Desligada por padrão. Primeira execução real da Kokoro no Windows do owner (Python 3.13): PASS técnico; notas 3, 3 e 3, abaixo do aceite de 4. Charon: 4,0 registrada em 10/12 e reafirmada pelo owner em 24/12, que autorizou um episódio original de até 60 s no plano gratuito, ciente do uso de dados. A PR #164 continua aberta; imagens, assinaturas e DSS001 não foram trazidos. Suíte completa PASS (contagem no PR). NOT_RUN: chamada real ao Gemini nesta entrega, cota da conta, gateway atualizado, envio LIVE. Direitos comerciais: pendentes. `independent: false`. Rollback: reverter o PR; a tabela nova do SQLite fica vazia e não afeta a versão anterior. Próxima ação única: escolher a história do episódio vertical e aprovar o roteiro.

## 2026-12-24 — B2: legenda visível e enquadramento

[Guia](docs/EPISODE-QUALITY.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001, IN-SCOPE, R$0. Novas opções em `[video]`, desligadas por padrão: `legenda_gravada` põe o texto na imagem e `enquadramento = "inteira"` mostra a foto toda sobre cor lisa. Reuso: SRT, divisão de legendas, fonte da thumbnail e render atual; sem dependência nova. Avaliado e rejeitado: filtro `subtitles` do FFmpeg, que depende de libass e de caminhos escapados no Windows, e fundo desfocado, já reprovado. Medido no Linux, 2 núcleos, material sintético: 30 s em 1080x1920 passam de 10 s para 14 a 16 s de processamento. Saída padrão idêntica à da main. Suíte completa PASS (contagem no PR). NOT_RUN: Windows, episódio vertical real, celular, avaliação artística. `independent: false`. Rollback: desligar as opções ou reverter o PR. Próxima ação única: owner instala a voz local e gera um episódio vertical real no PC.

## 2026-12-24 — B1: licença e relatório bloqueiam o envio LIVE

[Guia](docs/EPISODE-QUALITY.md). Entrega ativa: BIBLR-ENGINE-HOMOLOGATION-001 (AVP #73), IN-SCOPE, R$0. O `--live` agora recusa mídia gerada sem licença do modelo registrada para aquele arquivo, licença que proíbe uso comercial, e vídeo sem relatório próprio aprovado. O DRY_RUN lista as pendências. Reuso: `licencas.csv`, `assets_registry.json`, registro ao lado da mídia e `relatorio.json`; nenhum serviço, dependência ou módulo novo. Pesquisa externa: não se aplica. Linux: suíte completa PASS (contagem no PR). NOT_RUN: Windows, envio real ao YouTube, avaliação artística. Limite: confere registros, não o direito em si; o relatório é um arquivo local e pode ser editado por quem usa a máquina. `independent: false`. Rollback: reverter o PR. Próxima ação única: B2, legenda visível e enquadramento.

## 2026-12-24 — Estúdio autônomo, autonomia com limites e auditoria do MVP 2

[Auditoria](docs/auditoria-mvp2/README.md), [autonomia](docs/AUTONOMY.md), [estúdio](docs/STUDIO.md). O motor produz um curta original sozinho no GitHub Actions, sem chaves e a R$ 0: Gemma 4 12B, FLUX.2 klein, Kokoro e FFmpeg. Novos: tipo `ficcao`, política permanente, aprovação técnica separada da humana, inspetor de quadros, som ambiente, voz por tom, dicionário pt-BR, bloqueio de conteúdo com ferimento e legendas por frase. Desligado por padrão; publicação continua exigindo o owner. NOT_RUN: avaliação artística, escuta humana, Windows local, vídeo por IA em GPU (#338).

## 2026-12-23 — Relatório por episódio, thumbnail, títulos e acentuação

[Guia](docs/EPISODE-QUALITY.md). Todo render gera `relatorio.json/.md` (qualidade, custo estimado, procedência, desempenho). Thumbnail com ajuste de texto e até 3 candidatas; títulos alternativos opcionais; repetibilidade com `episode-report`; roteiro sem acento volta ao LLM. Corrigido: erro da Cloudflare perdia o motivo. Linux: regressão PASS (contagem no PR). NOT_RUN: Windows local, provedores reais, avaliação artística, CTR. `independent: false`. R$0. Próxima ação: owner roda um episódio real e confere `relatorio.md`.

## 2026-12-23 — Piloto automático e voz local

[Guia](docs/AUTOPILOT.md). `vbp autopilot` retoma cada episódio, espera o OK do owner e para no vídeo pronto; nunca publica. Voz local gratuita Kokoro (`voice setup-kokoro`), adaptador Azure Speech (atrás do bloqueio de TTS remoto), direção cinematográfica por LLM e câmera suave (desligadas por padrão) e `config/pipeline.autopilot.example.toml`. O motor gera toda a mídia; arte feita à mão foi rejeitada pelo owner. Medido no Linux: testes completos PASS (contagem no PR); prova com voz real, LLM de demonstração e imagens provisórias: 40,08 s, 1920x1080, decodificação integral, -17,2 LUFS. NOT_RUN: Windows, Gemini, Cloudflare, Telegram e Azure reais; revisão auditiva e artística. `independent: false`. R$0. O quadro AVP ainda marca BIBLR como pausado; reconciliar. Próxima ação: owner roda `doctor` e um episódio real com `autopilot --images-live`.

## A1 — sequência original recuperada e explicitada (22/12/2026)

Fonte: conversa original recuperada pelo owner, roadmap Sandeco/Antares aprovado. Bonecos são protótipos de engenharia, não identidade do produto. A1.1 Character Bible: identidade independente de técnica, dois personagens originais, IDs estáveis, atributos e figurino versionados. A1.2 Character Sheet: referências consistentes de rosto/corpo, vistas e expressões, hashes e direitos, três planos com revisão humana. A1.3 Engenharia automatizada de assets: avaliar e implementar preparação de imagens geradas por IA para técnicas aplicáveis (máscaras, transparência, segmentação, profundidade, reconstrução de áreas ocultas, pivôs e articulações); reutilizar registry e rigging, não exigir rigging para vídeo generativo. Validar integridade, compatibilidade, qualidade visual e custo zero; automação ainda NOT_RUN. Não prometer segmentação universal; registrar limites e fallback manual. A2 compara 2D/2.5D/3D/image-to-video e IA generativa elegível; A3 seletor por cena e Acting Director independente da técnica; A4 voz, expressões e sincronização labial quando aplicável; A5 piloto 60–120s; A6 homologação. Sem nova auditoria geral. Próxima ação após merge: implementar A1.1, não apenas documentar. Tema e estilo comerciais indefinidos.

## 2026-12-22 — A0 encerramento operacional / A1 liberação técnica

Decisão explícita do owner em 22/12/2026: separar homologação técnica neutra da editorial, encerrar A0 operacionalmente e iniciar A1 sem tema comercial. A regra anterior M2-01 antes de M2-02 permanece para seleção editorial/comercial, mas não bloqueia A1–A5 técnicos neutros. M2-01B PARTIAL/BLOCKED e M2-01C NOT_RUN permanecem requisitos de homologação final; publicação real exige autorização separada. WIP=1, R$0, MVP1 congelado. A0 encerrada no escopo focal, não auditoria exaustiva ou independente; Adventures/Randy não recuperados, licenças externas condicionadas à adoção. Nenhuma nova auditoria geral sem mudança material.

PR #224 MERGED e13f6d56, CI #2621 PASS. Próxima entrega A1: reutilizar Visual Bible, Asset Registry, storyboard e rigging; dois personagens originais, IDs estáveis, fichas versionadas, referências com hash/direitos, três planos, revisão humana e testes negativos de duplicidade, referência ausente, hash alterado, direitos inválidos e legado. Sem novo banco, gerador ou dependência. Implementação A1 ainda NOT_RUN; aguardar integração desta decisão.

## 2026-12-22 — Retomada A0

PR #223 MERGED 69ea0239; [auditoria-mestra](docs/checkpoints/MVP2-MASTER-AUDIT-DELIVERY.md) atualizada nesta branch com delta AVP, #202/#206, prazo e decisões de pausa. A0 PARCIAL, próxima ação: fechar inventário relevante e verificar R03/R04 antes de A1. WIP=1, R$0, sem novos testes ou homologação.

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

## 2026-12-22 - Direcao cinematografica e movimento suave

PR #218: 110 testes locais PASS. Direcao por cena e storyboard, prompts e sete movimentos suaves implementados como recursos opcionais. Render sintetico Full HD PASS. Consulte docs/checkpoints/MVP2-CINEMATIC-DIRECTION.md. Proxima etapa: profundidade e movimento independente. Homologacao artistica pendente. WIP=1, R$0, tema indefinido.

## 2026-12-22 - Continuidade audiovisual

PR #217 MERGED, CI 9/9 PASS. Nova frente audiovisual: auditoria de personagens e plano de comparacao visual implementados, 59 testes locais PASS. Consulte docs/checkpoints/MVP2-VISUAL-CONTINUITY.md. Proxima etapa: direcao cinematografica e atuacao. Inspecao visual real pendente. WIP=1, R$0, MVP1 preservado, tema comercial indefinido.

## 2026-12-22 - Direcao vigente do MVP2

BIBLR-MVP2-MOTION-001 ACTIVE, WIP=1, R$0. ICS pausado, PIA congelado. MVP1 preservado. Tema comercial indefinido: referencias biblicas anteriores sao historicas, nao uma escolha vigente. Construir e homologar o motor audiovisual antes da escolha comercial. Reutilizar contratos, Voice Lab, Visual Bible, Storyboard e FFmpeg. Blender experimental e opcional. Execucao local/cloud/API sujeita a qualificacao. M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN. Piloto artistico integrado pendente. Auditoria transversal, benchmark Blender e estimador de carga registrados em docs/checkpoints. Proxima acao: integrar estimativas ao seletor multimodal existente, sem novo registry ou pipeline paralelo.

# HANDOFF — Video Bíblico Pipeline

> **Referência documental complementar (21/12/2026 — áudio e direção criativa):** [Checkpoint de áudio, criação audiovisual e inteligência de produção](docs/checkpoints/MVP2-AUDIO-CREATIVE-KNOWLEDGE-2026-12-21.md). CAPTURE-ONLY; consolidação #196 e #197/#198 verificadas MERGED na main `2e8ea35`; preserva CURRENT, escopo, WIP=1, R$0 e bloqueio operacional M2-01B. Próxima auditoria: reconciliar referências com código integrado, sem nova arquitetura. Consultar o checkpoint também na branch documental enquanto a PR não for integrada.


> **M2-01 — consolidação autorizada, 21/12/2026:** congelar extensões
> arquiteturais. BIBLR-MVP2-MOTION-001 ACTIVE, IN-SCOPE, WIP=1, R$0.
> PR #196 reúne os 47 commits das PRs #181–#196; todos os 15 HEADs
> anteriores são ancestrais verificados. Main 2e17135 contém #197/#198
> (três arquivos documentais sem sobreposição). Preservar código e histórico,
> integrar em uma única PR, exigir CI do HEAD consolidado e não apagar branches.
> Head anterior 15ddf2e: CI #2466/#2467 SUCCESS (1.313 testes + 151 subtests,
> workerd sintético 28/28). Nenhum novo motor, coletor, banco ou simulação.
> M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN; demanda UNKNOWN. Próxima ação:
> concluir a integração e checar CI; depois qualificar o canal privado R$0
> existente para a validação operacional, sem novas extensões.


> **M2-01 — janela de captura periódica limitada, 21/12/2026:** PR #196
> baseline 4f52a34, CI #2462/#2463 SUCCESS (1.312 testes + 151 subtests),
> emulador local workerd/D1 homologado apenas para o ensaio sintético
> anterior. Novo protocolo offline BR/US: 14 dias UTC, até 28 reservas,
> captura bruta limitada, lacunas explícitas, replay canônico sem rede.
> 24 testes Node, 3 integrações Python e 12 testes de revisão PASS.
> Novo smoke workerd de janela pendente no CI. Sem transporte real,
> deploy, fonte homologada ou ranking; M2-01B PARTIAL/BLOCKED, R$0, WIP=1.
> Próxima ação: qualificar canal privado gratuito para ensaio sintético.


> **M2-01 — emulador oficial do runtime, 21/12/2026:** PR #196
> baseline 6e981fa, CI #2456/#2457 SUCCESS (1.312 testes + 151 subtests).
> Job CI separado, sem deploy ou credenciais, testa o mesmo handler no
> workerd/Miniflare e D1 local com isolamento de rede, duplicidade,
> reinicialização, rollback e recibo pinado. Execução hospedada pendente.
> Próxima ação: confirmar resultado exato do job, depois qualificar
> canal privado de implantação. M2-01B PARTIAL/BLOCKED; R$0; WIP=1.


> **M2-01 — qualificação pré-deploy e recibo sintético, 21/12/2026:** PR #196
> baseline 2ada2aa, CI #2454/#2455 SUCCESS (1.312 testes + 151 subtests).
> Painel Hello World oferece URL pública inicial; criação abandonada sem
> alteração. Modelo de configuração desativado (rotas, preview, cron, binding
> fictício), manifesto e reconciliação data-only do ledger prontos.
> Próxima ação: confirmar um canal de implantação privada e gratuita
> autorizado para o ensaio real. M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN; R$0.


> **M2-01 — reserva sintética de agendamento, 21/12/2026:** PR #196
> baseline ccd742d, CI #2452/#2453 SUCCESS (1.310 testes + 151 subtests).
> Protótipo isolado sem rota HTTP, coleta, credencial ou configuração de
> deploy; uma reserva fixa, duas capturas fictícias em batch e recibo.
> Testes locais de concorrência, interrupção, rollback, confirmação
> ambígua e replay Python PASS. Próxima ação: qualificar, mediante
> autorização específica, uma execução sintética agendada em runtime
> privado e gratuito. M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN; WIP=1; R$0.


> **M2-01 — recuperação data-only de RSS, 21/12/2026:** PR #196
> baseline 901725d, CI #2450/#2451 SUCCESS. Opção `--hex-rows`
> reaproveita o manifesto pinado e o replay isolado para verificar
> resultados JSON de leitura SQL, sem executar SQL externo.
> Ensaio manual sintético de gravação/leitura/replay PASS; não
> equivale a homologação de runtime, scheduler ou fonte. Próxima ação:
> preparar ensaio sintético de agendamento isolado, mantendo coleta
> externa desativada. M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN; R$0.


> **M2-01 — qualificação de portabilidade RSS, 21/12/2026:** PR #196
> baseline c4f2079, CI #2448/#2449 SUCCESS. Novo `rss-capture-review`
> verifica manifesto e bytes e reconstrói State temporário via ingestão
> existente; demonstra 28 capturas sintéticas/14 dias/7 MiB, sem rede.
> Cloudflare permanece candidata, não adotada. Próxima ação: verificar
> conta/plano/permissões e exportação privada em um ensaio sintético
> especificamente autorizado; não iniciar coleta externa. M2-01B
> PARTIAL/BLOCKED; M2-01C NOT_RUN; WIP=1, R$0.


> **M2-01 — descoberta histórica opcional, 21/12/2026:** PR #196 baseline
> f9fde1f, CI #2446/#2447 SUCCESS. Novo `--include-historical` no mesmo
> motor: inclui candidatos ausentes dos snapshots mais recentes, somente
> a partir dos dias válidos da janela UTC; cartões separados, sem ranking.
> Próxima ação: qualificar runtime gratuito para captura periódica privada
> e depois validar cobertura real. Cloudflare Workers/D1 candidato, não
> adotado; Google Trends alpha opcional, acesso e condições não confirmados.
> M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN; WIP=1, R$0.


> **M2-01 — evidência unificada, 21/12/2026:** PR #196 baseline 53ba344,
> CI #2432/#2433 SUCCESS. `market-opportunities` reaproveita
> `opportunity_evidence` nos modos descoberta e tema livre com
> `--observations` e/ou `--pilot-as-of` opcionais e registry curado.
> RSS, histórico relativo, atenção e bibliografia separados; sem score
> ou consulta nova. 20+13 testes locais PASS; integração de recibo
> sintético extra aguarda CI. Próxima ação: execução real delimitada BR/US
> em runtime autorizado com State privado.


> **M2-01 — revisão temporal, 21/12/2026:** PR #196 baseline 8f1788f,
> CI #2430/#2431 SUCCESS. `sources market-opportunities --lookback-days 14`
> distingue dias de presença do termo, payloads repetidos/distintos,
> lacunas e aliases; usa State somente leitura, sem demanda/ranking.
> 14+13 testes focados PASS. Piloto RSS BR/US real segue autorizado,
> bloqueado pela indisponibilidade de runtime com egress permitido.
> Próxima ação: executar uma rodada delimitada BR/US nesse runtime.


> **Auditoria incremental M2-01 — 21/12/2026:** #197/#198 e AVP #41/#42
> merged; PR #196 baseline 74c2de0, CI #2428/#2429 SUCCESS, ainda draft.
> Complementos e não adoções registrados no plano MVP2 §11. Reuso do
> motor, benchmark, storyboard, visual bible, voz/FFmpeg; motion depois
> do gate M2-01. Testes de transporte RSS BR/US simulados PASS, execução
> real pendente de runtime autorizado. Próxima ação: piloto delimitado BR/US;
> não definir tema, não ativar provedor ou alterar WIP.


> **M2-01 — 21/12/2026 (PR #196, em desenvolvimento):** novo relatório
> offline `sources market-opportunities` reaproveita observações RSS
> persistidas e o avaliador editorial nos modos descoberta e tema livre.
> A validação sintética está OK; demanda absoluta, recomendação, homologação
> e execução real do RSS permanecem pendentes. Consulte o checkpoint atual.
> Próxima ação: confirmar CI desta entrega antes do piloto RSS delimitado,
> que depende de autorização específica e runtime permitido.


> **Pausa em 20/12/2026:** [checkpoint de encerramento e retomada](docs/checkpoints/MVP2-RETOMADA-2026-12-20.md). Piloto offline aprovado; MVP 2 incompleto. Só retomar após retorno do owner.

> Documento de continuidade para qualquer pessoa ou IA (Claude, ChatGPT, Gemini, Codex, Cursor…) que assumir o projeto.
> **Leia este arquivo inteiro antes de propor qualquer mudança.** Depois leia `AGENTS.md` e `docs/DECISIONS.md`.

**Versão declarada do pacote:** `0.3.0` (sem novo release nesta atualização) · **Data do handoff:** 2026-12-19 · **Idioma:** português do Brasil
**Estado SDD:** PRD, TechSpec e plano em **rascunho — pendentes de aprovação do owner** (ver seção 9).

---

> **Checkpoint vigente de produto (19/12/2026):** [encerramento MVP 1 / direção MVP 2](docs/MVP1-CLOSURE-MVP2-PLAN.md). PR #165, PR #166, PR #167, AVP PR #39 e AVP PR #40 estão merged; o WIP=1 canônico é BIBLR-MVP2-MOTION-001. ICS permanece pausado; PIA congelado. O MVP 1 ilustrado está congelado; não concluir DSS001.

> **Auditoria de inteligência global (19/12/2026):** [GLOBAL-INTELLIGENCE-AUDIT-2026-12-19.md](docs/GLOBAL-INTELLIGENCE-AUDIT-2026-12-19.md) concluiu que CSV e RSS são complementares. A proposta adiciona dataset público BigQuery para descoberta ampla, fontes locais e uma identidade canônica de tópicos por mercado/idioma. Nenhum runtime ou provedor foi ativado.
> **Fundação de oportunidade editorial (19/12/2026):** [EDITORIAL-OPPORTUNITY-AND-EXPERIMENT-INTELLIGENCE-001.md](docs/EDITORIAL-OPPORTUNITY-AND-EXPERIMENT-INTELLIGENCE-001.md) define os dois modos (descoberta e tema do owner), score consultivo, confiança/cobertura separadas, experimentos falsificáveis e aprendizado. Score não é probabilidade de viralização; métricas YouTube API permanecem isoladas por política. Auditoria transversal específica: Biblr, ICS, PIA e AVP; ICS pausado, PIA congelado, Biblr MVP2 WIP=1 ativo.


> **Checkpoint de dados:** o SQLite foi verificado em modo somente leitura e exportado sem caminhos locais, cache ou segredos: [checkpoint atual](docs/checkpoints/CURRENT.md) e [snapshot JSON](docs/checkpoints/DSS001-operational-checkpoint-2026-12-18.json). O banco não contém tabelas/snapshots de Trends nem feeds/entradas de Alerts; M2-01B está BLOCKED por ausência de sinais. O MP4 não foi anexado nem inspecionado.

> **Execução:** seguir o [modelo GitHub-first](docs/REMOTE-FIRST-OPERATING-MODE.md). O owner autorizou branches, commits, PRs, CI, correções e checkpoints sem custo dentro do roadmap. Merge apenas com critérios atendidos, CI verde e sem decisão humana pendente. Custos, ativações externas, publicação, segredos, direitos e mudanças destrutivas continuam sob autorização específica.

## 1. Resumo em 30 segundos

O owner (programador, faz automação com Python/APIs/GitHub Actions) quer gerar renda com conteúdo automatizado por IA.
Depois de analisar o mercado de "canais dark", a decisão foi **não** fazer uma fábrica de vídeos genéricos, e sim:

1. Um **canal educativo de narrativas bíblicas** (vídeos longos, imagem + narração, storyboard cinematográfico),
   produzido por este pipeline com **revisão teológica humana obrigatória**;
2. Usar o canal como **topo de funil** para um produto de **ticket alto em coprodução** (formação para pastores/líderes),
   onde um especialista entra com autoridade e o owner entra com conteúdo, funil e automação.

Este repositório é a **máquina de produção** (item 1). O item 2 ainda está em fase de validação (entrevistas).

## 2. Como a decisão foi tomada (contexto da conversa)

| Etapa | O que o owner trouxe | Conclusão |
|---|---|---|
| 1 | Post do LinkedIn: canal dark 100% IA com 30M de views no 1º mês | Nos comentários, o autor revelou **R$885** de receita no mês → ~R$0,03 por mil views (Shorts). Viralizar não paga sozinho; há viés de sobrevivência. |
| 2 | Comentários: canais banidos, canais que "morreram do nada" após R$40k | Audiência alugada do algoritmo some quando ele muda. Política do YouTube endureceu em 2026 (ver `docs/RESEARCH.md`). |
| 3 | Comentário de Rafael Targino: só 2 jeitos de monetizar conteúdo bom | (a) conexão + entretenimento com valor; (b) nicho de ticket alto com proposta de valor forte. Caminho (b) escolhido como principal. |
| 4 | Perfil do owner (perguntas objetivas) | Objetivo: **testar e aprender**. Tempo: **5–15 h/semana**. Orçamento: **R$100–500/mês**. Habilidade: **programação/automação**. |
| 5 | "Canal evangélico é o maior nicho" | Público enorme (Censo 2022: 26,9%), mas saturado de fábricas de isca emocional. Ângulo escolhido: **educativo** (contexto histórico, personagens, geografia), não devocional genérico. |
| 6 | Owner é do público-alvo (evangélico) | Vantagem: valida teologia, fala a língua, tem rede (igreja). Vira o **controle de qualidade teológico** do pipeline. |
| 7 | Aula "Tríade A.E.I." (Autoridade, Entretenimento, Informação) | IA automatiza bem o **I**, parcialmente o **E**, quase nada do **A**. Canal dark puro = só I → morre. Modelo híbrido: máquina faz o I; camada humana leve faz A e E (voz, nome, testemunhos, bastidores). |
| 8 | PDF "Estudo de caso do 0 aos 5 dígitos" (canal de filosofia, imagem + narração, 30 min/dia) | **Copiar:** formato longo, thumbnail imagem + 2–3 palavras, estrutura de roteiro com ganchos/transições, padrões de título. **Não copiar:** atribuições inventadas a autoridades, prompt de fofoca ("rumores/controvérsias"), "censura" para driblar diretrizes. Ver ADR-011. |
| 9 | Slide "Religião em coprodução" (formação para pastores circulada) | Ideia mais forte do conjunto: ticket alto + autoridade de terceiro + habilidades do owner. Cuidados: credibilidade do coprodutor, diferenças doutrinárias, não competir com seminários (focar no prático). |
| 10 | Material de storyboard (12 tipos de enquadramento) | Vira o "diretor automático": regras palavra-gatilho → plano (ângulo baixo = poder, alto = vulnerabilidade, close = detalhe…). Diferencia das fábricas de slideshow. |
| 11 | Repositórios do owner (Fitness-Manager, digisystem-jobs-engine, Spec) | Padrões reaproveitados: pipeline coletar→planejar→redigir→validar→publicar, DRY_RUN padrão, fallback com circuit breaker, Telegram com allowlist e confirmação, LLM local, SQLite append-only, método SDD. Ver `docs/REUSE.md`. |

## 3. O que o produto é (e não é)

**É:** pipeline local-first que transforma uma pauta (título, tema, referências bíblicas) em vídeo pronto:
roteiro validado → storyboard com enquadramentos → **aprovação humana** → imagens → narração → render com
movimento de câmera, legendas e thumbnail → publicação no YouTube (privado/agendado).

**Não é:** gerador de "slop", bot de isca emocional, nem sistema que publica sem uma pessoa revisar.

## 4. Estado do desenvolvimento (honesto)

MVP4 — [Lote 7 em revisão](docs/mvp4/M4-03-RECOVERY-REVIEW.md); #385 lote 6 integrado. M4-03 parcial, G0 pendente. O registro corrente está no topo; entradas abaixo são históricas.

MVP4 — [Lote 6 em revisão](docs/mvp4/M4-03-WORKFLOW-REVIEW.md); #384 documental integrada, #383 lote 5 integrado. M4-03 parcial e G0 pendente. Ver registro no topo; os registros abaixo são históricos.

**Estado reconciliado em 26/12/2026:** [lote 5](docs/mvp4/M4-03-WAN004-EVIDENCE.md) integrado via #383; G0 pendente, M4-03 parcial. Conferir o adendo e a [matriz de recuperação](docs/mvp4/M4-03-REUSO-E-EVIDENCIAS.md) no topo deste handoff. Os registros de lotes em revisão a seguir são históricos.

MVP4 — [Lote 5 em revisão](docs/mvp4/M4-03-WAN004-EVIDENCE.md). Lote 4 integrado via #381.

MVP4 — [Lote 4 em revisão](docs/mvp4/M4-03-MOTION.md). Lote 3 integrado via #380.

MVP4 — [Lote 3 em revisão](docs/mvp4/M4-03-MEDIA-QC.md). Lote 2 integrado via #379.

MVP4 — [Lote 2 em revisão](docs/mvp4/M4-03-CHARACTERS.md), sem ativação do runtime.

### M2-01 — manifesto versionado e preflight (19/12/2026)

PR #171 merged; CI pós-merge #2321 SUCCESS. [Manifesto e auditoria transversal](docs/INTELLIGENCE-REGISTRY-MANIFEST-V1.md) adicionam validação local com hash, sinais bloqueados/ausentes, integração opt-in ao relatório topics e separação da triagem legada. 14 testes focados PASS; CI integral desta entrega pendente. [Ciclo obrigatório](docs/DEVELOPMENT-CYCLE.md) aplica a autorização reconfirmada. Próxima ação única: ligar RSS/CSV existentes ao contrato Observation com proveniência; dados reais ainda bloqueados. Sem custo, publicação ou segundo WIP.


### P0 — Source / Canonical Topic Registry (19/12/2026)

Contratos offline imutáveis e envelope de observação implementados em `vbp/intelligence_registry.py`; [registro de decisão, auditoria transversal e testes](docs/INTELLIGENCE-REGISTRY-P0.md). Sete testes unitários e compileall PASS; suite completa local NOT_RUN (checkout TLS / pytest indisponível), CI pendente. Sem persistência, coleta, ranking real, custo, aprovação ou ativação. Fonte não homologada continua inelegível para composição; MVP 1 congelado. Próxima ação única: conectar manifestos versionados ao relatório offline M2-01, bloqueando sinais não revisados ou ambíguos.


### Continuidade técnica — Research Intelligence e captura DSS001 (2026-12-16)

- PR #93 — `Research Intelligence: profile-scoped web research and grounded scripts` — foi incorporada à `main` em 2026-12-17; merge commit `e9354b874c949cd1a176ed825ddbab703b2b8b09`. O texto histórico abaixo descreve a implementação e a validação da branch antes do merge.
- `research ingest-url` captura uma URL HTTP(S) explícita, com validação SSRF/endereço público, redirecionamentos limitados, timeout, tipo de conteúdo e 5 MiB; extrai texto/PDF, cria chunks determinísticos e persiste URL canônica, SHA-256 e evidências no SQLite existente.
- `research ingest-manifest` adiciona captura em lote por JSON versionado: até 20 fontes, arquivo até 256 KiB, perfil ativo, chaves/URLs únicas, validação completa antes da primeira requisição, processamento sequencial e isolamento de falhas. `PARTIAL` preserva sucessos e retorna código não zero; não há chamadas LLM.
- O manifesto curado está em `docs/episodes/DSS001/research/SOURCE-MANIFEST.json`, com seis fontes e chaves DSS-SRC-001 a DSS-SRC-006. O comando pode salvar o mapeamento fonte→IDs em JSON via `--output`; sobrescrita exige `--overwrite`, e o relatório não pode substituir o próprio manifesto.
- As capturas permanecem `UNVERIFIED`; repetição de URL/conteúdo mantém IDs determinísticos. A revisão de fontes e claims segue append-only e humana. Nenhuma aprovação, roteiro, mídia ou publicação é automatizada por este comando.
- Corrigido o limite de redirecionamentos para contar o total de saltos, inclusive repetições do mesmo destino; há teste específico de regressão.
- O runbook `docs/episodes/DSS001/research/INGESTION-RUNBOOK.md` agora prioriza a captura em lote, com relatório persistente em `workspace/reports/DSS001-capture.json`, backup, verificação, revisão humana e gates.
- Auditoria pública das seis URLs: Library of Congress, SAGE e Israel Museum 2026 foram acessíveis; Oxford Academic expõe metadados/resumos, sem garantir o capítulo integral; o Digital Dead Sea Scrolls é acessível por indexação, embora a captura direta possa falhar. A medição curatorial de 2026 do Grande Rolo de Isaías (~7,17 m) diverge do valor tradicional de 7,34 m. Ver fontes/citações no registro DSS001; a auditoria web não equivale a captura no SQLite.
- CI push do HEAD `c16cc6b38263bdeb590c79b2a1dfd6ff43f94630`: **673 testes PASS em 17,47 s**, incluindo persistência protegida do relatório JSON e salvaguardas contra sobrescrita do manifesto. O run de pull-request desse SHA também concluiu SUCCESS.
- CI push e pull-request do HEAD `06d4dd92f2fdde9c7d428a4755ac4072062d7fdc`: **673 testes PASS em 16,80 s**, ambos SUCCESS. Esse SHA inclui o changelog e o runbook atualizados.
- Estado histórico no início da revisão: `main` em `6aa547db4107da3ed92d1ce5971593d24c028212`. Correção posterior: PR #93 foi merged em `e9354b874c949cd1a176ed825ddbab703b2b8b09`; PR #103 foi merged em `6da4b1663219303078ff849592626859ebfa11cf`. A autoridade externa Charon continua indisponível por design; nenhuma aprovação ou chamada TTS foi executada.
- Próximo passo operacional: após CI verde no HEAD exato, executar o runbook no workspace local do owner, com backup e apenas URLs curadas. Depois inspecionar os trechos e só então registrar decisões humanas. Antes de Knowledge Builder, confirmar cadeia LLM sem fallback remoto, mantendo orçamento incremental de R$ 0.


## 5. Estrutura do repositório

```
vbp/            código (config, obs, budget, state, llm, bible_refs, script, storyboard, media, approval, publish, pipeline, cli, demo)
prompts/        editorial.md (regras do canal), roteiro.md, storyboard.md, revisao.md (checklist humano)
config/         pipeline.example.toml (copie para pipeline.toml)
data/           pauta.example.csv (5 episódios de exemplo)
tests/          85 testes offline verificados no ZIP recebido (unidade, integração, E2E com ffmpeg real)
docs/           DECISIONS (ADRs), ARCHITECTURE, OBSERVABILITY, EFFICIENCY, RESEARCH, STRATEGY, REUSE, RUNBOOK
tasks/prd-pipeline-video-v1/   prd.md, techspec.md, tasks.md (padrão SDD do owner)
```

## 6. Como rodar

```bash
python scripts/vbp.py doctor          # health check
python scripts/vbp.py demo            # ponta a ponta, sem internet, sem custo (vídeo em workspace-demo/)
python scripts/vbp.py init            # cria config/pipeline.toml e .env
python scripts/vbp.py import-pauta data/pauta.example.csv
python scripts/vbp.py run -e EP001    # para no gate humano
# leia workspace/episodios/EP001/roteiro.md com prompts/revisao.md
python scripts/vbp.py approve EP001 --por "Seu Nome"     # ou: reject EP001 --motivo "..."
python scripts/vbp.py run -e EP001    # imagens → narração → render → publish_plan (DRY_RUN)
python scripts/vbp.py explain EP001 --timeline
python scripts/vbp.py report
```

## 7. Plano de 90 dias (acordado na conversa)

- **Mês 1:** pipeline mínimo rodando com LLM local + imagens reais; protótipo do bot devocional testado com 10–20 pessoas da igreja.
- **Mês 2:** 3–4 vídeos/semana; making-of semanal no LinkedIn; GitHub como vitrine.
- **Mês 3:** decidir com dados (retenção, não views): canal (vídeo longo, talvez versão em inglês), bot (audiência própria) ou serviço/coprodução.
- **Em paralelo (validação do negócio):** conversar com 5–10 pastores ("qual a maior dificuldade do ministério que ninguém te ensinou?"); mapear 1–2 possíveis coprodutores; aula ao vivo gratuita como teste.

## 8. Perguntas em aberto (decisões do owner)

1. Qual tradução bíblica usar e qual licença permite uso em vídeo? (Hoje: parafrasear + citar referência; citação ≤ 25 palavras.)
2. Voz: TTS (qual, licença comercial?) ou a voz do próprio owner (mais autoridade — tríade A.E.I.)?
3. Nome, identidade visual e estilo de imagem do canal.
4. Começar só em português (revisão teológica mais segura) e avaliar inglês depois? (Recomendação: sim.)
5. Quanto de "camada humana" (voz, nome, bastidores) o owner topa expor?
6. Coprodução: quem é o especialista? Qual o recorte (pregação, liderança, aconselhamento, gestão, comunicação/mídia para igrejas)?

> Privacidade: este handoff menciona contexto pessoal do owner (fé, orçamento). Se o repositório for público, avalie deixar este arquivo genérico ou o repositório privado.

## 9. Gates SDD (padrão MYK do owner)

| Gate | Status | Observação |
|---|---|---|
| PRD | `DRAFT` | `tasks/prd-pipeline-video-v1/prd.md` — aguardando aprovação do owner |
| TechSpec | `DRAFT` | reflete o protótipo 0.1.0 |
| Plano de tarefas | `DRAFT` | tasks 1–8 implementadas como protótipo; 9+ pendentes |
| QA | `PARTIAL` | testes automatizados PASS; itens NOT_RUN listados na seção 4 |
| Review independente | `NOT_RUN` | `independent: false` — mesmo agente implementou e revisou |
| Release/produção | `BLOCKED` | exige aprovação do owner, OAuth do YouTube e QA dos itens NOT_RUN |

**Desvio de processo declarado:** o código 0.1.0 foi escrito antes da aprovação formal do PRD, como **spike/protótipo**
para validar a viabilidade técnica. Nenhuma aprovação retroativa foi inventada.

## 10. Prompt de continuidade (cole em qualquer IA)

```
Você vai continuar o projeto "Video Bíblico Pipeline". Antes de qualquer coisa, leia nesta ordem:
HANDOFF.md, AGENTS.md, docs/DECISIONS.md, tasks/prd-pipeline-video-v1/prd.md e techspec.md.
Regras: siga as ADRs aprovadas; não remova o gate humano nem o DRY_RUN padrão; não exponha segredos;
toda mudança de comportamento precisa de teste (python -m pytest) e de atualização do HANDOFF (seção 4) e do CHANGELOG.
Relate resultados como PASS/FAIL/BLOCKED/NOT_RUN, separando o que foi medido do que foi estimado.
Minha tarefa agora é: <descreva aqui>
```


## 11. Atualização 0.2.1 — 2026-12-02

- **Mudança:** o orçamento de tempo é conferido antes e depois de cada etapa, incluindo renderização e mídia local; os limites rejeitam valores inválidos; respostas HTTP de LLM são limitadas a 2 MB.
- **Explicabilidade:** `docs/OBSERVABILITY.md` esclarece que a trilha registra regras, proveniência, checks e evidências, sem armazenar cadeia de pensamento privada.
- **Verificação:** `python -m pytest -q` — 54 testes PASS; `python scripts/vbp.py demo` — primeira execução bloqueada corretamente no gate humano e segunda execução PASS, com etapas idempotentes puladas.
- **Revisão independente:** pendente; a implementação e a revisão foram feitas na mesma sessão.
- **Próxima ação:** validar provedores reais e renderizações longas com limites de tempo e resposta configurados; manter `DRY_RUN` como padrão.


## 12. Estado atual — 2026-12-02 (substitui contagens antigas acima)

- **Versão atual:** `0.3.0`. O projeto principal está em `video-biblico-pipeline/`; a pasta `Biblr-Piloto-Render-Rute/` é um piloto arquivado.
- **Voice Lab:** dez perfis PT-BR, adaptadores Gemini TTS, Fish Audio e ElevenLabs, catálogo, fichas, auditoria e seleção condicionada a direitos. `voice generate` é DRY_RUN por padrão.
- **Renderers:** API 1, registry de plugins por entry points, allowlist explícita; FFmpeg builtin permanece padrão. Three.js, HyperFrames e Blender ainda não estão instalados.
- **Compliance:** preflight editorial, direitos, procedência, divulgação de IA e revisão integral; aprovação vinculada ao hash e gate humano para LIVE.
- **Roteiro:** prompt anti-slop, POV integrado ao texto falado e CTA contextual integrado à conclusão.
- **Correção desta revisão:** a demo estava bloqueada por excesso de palavras no roteiro de um minuto; o gerador fake foi ajustado e recebeu teste de regressão.
- **Verificações nesta revisão:** `python -m pytest -q -ra` — 69 testes PASS; `python -m compileall -q vbp scripts` — PASS; `python scripts/vbp.py demo` — primeira execução bloqueada corretamente no gate humano e segunda execução PASS; Voice Lab DRY_RUN — 30 chamadas planejadas, estimativa US$ 0,246084 com tarifas configuradas consultadas em 02/12/2026; nenhuma chamada externa.
- **Fitness Manager relacionado:** 80 testes PASS e 21 subtests PASS; smoke tests de iniciante, retorno após pausa e bloqueio por dor executados em banco temporário.
- **Limitações:** TTS real, seleção auditiva de vozes, Telegram, OAuth/YouTube e upload real permanecem NOT_RUN até configuração de credenciais e revisão humana.
- **Revisão independente:** pendente.
- **Próxima ação:** configurar as chaves TTS, gerar uma amostra real de cada provedor com teto conservador, reconciliar a cobrança nos painéis e só então autorizar o lote de 30.


## Anexos externos avaliados
- `docs/HYPERFRAMES-ADOPTION-REVIEW.md`: material Meu Estilo/HyperFrames avaliado como renderer alternativo; não instalado.
- `docs/VOICE-LAB.md` continua sendo o ponto de entrada da biblioteca de vozes.


## 13. Atualização 0.3.0 — Engine Registry (2026-12-02)

- **Mudança:** criado contrato `vbp.renderers` API 1, registry de plugins por entry points, allowlist explícita, renderer FFmpeg nativo e comando `vbp renderers`. O FFmpeg continua padrão. Three.js, HyperFrames e Blender estão documentados como alvos, sem afirmar que os adaptadores estejam instalados.
- **Preflight e verificação:** renderer valida assets antes da execução; o resultado precisa ficar dentro da pasta do episódio; `probe` do plugin e `ffprobe` independente verificam o artefato final. Engine, versão, estimativa e dados medidos são gravados no evento `render_completed` e em `video.mp4.explain.json`.
- **Verificação:** `python -m pytest -o addopts='' -q -ra` — 75 passed; `python scripts/vbp.py demo` — primeira execução BLOCKED no gate humano, segunda PASS após aprovação exclusiva da demo; `python scripts/vbp.py renderers` — FFmpeg builtin disponível; `python scripts/vbp.py doctor` — Python, FFmpeg, FFprobe, Pillow, workspace e renderer PASS. A chave Gemini está ausente, portanto a integração externa permanece NOT_RUN.
- **Revisão independente:** pendente; implementação e verificação foram executadas na mesma sessão.
- **Segurança:** plugins Python executam no processo do Biblr; allowlist é controle de carregamento, não sandbox. Somente instalar plugins revisados.
- **Próxima ação:** implementar primeiro um plugin Three.js em pacote separado, com render em subprocesso isolado e testes de compatibilidade; não alterar o renderer padrão até comparar qualidade, duração, RAM e confiabilidade.


## 14. Baseline técnico e primeiro ciclo de correção — 2026-12-02

- **Snapshot auditado:** ZIP `Biblr-baseline-audit.zip`, gerado pelo owner após sincronizar `main`; o ZIP não contém metadados Git, portanto o hash do commit não é verificável dentro do arquivo. O terminal informado pelo owner indicava `main` em `4581201`.
- **Testes antes da correção:** 75/75 PASS em ambiente Linux, Python 3.13.5, FFmpeg e FFprobe disponíveis.
- **Compilação:** `python -m compileall -q vbp scripts` — PASS.
- **Doctor:** Python, FFmpeg, FFprobe, Pillow, workspace e renderer FFmpeg — PASS; endpoint LLM local — NOT_RUN; chave Gemini ausente — FAIL/integração externa NOT_RUN.
- **Renderers:** `vbp renderers` — FFmpeg builtin selecionado e disponível.
- **Demo:** `vbp demo` — primeira execução BLOCKED corretamente no gate humano; segunda execução PASS após aprovação isolada da demo. O MP4 de demonstração foi 640×360, aproximadamente 47,18 s, com imagens placeholder e faixa de áudio silenciosa. Isso valida o fluxo técnico de demonstração, não a qualidade de um episódio real.
- **Padrão do MVP:** duração-alvo de 12 minutos (configurável; dentro da faixa aprovada de 8–15 minutos).\n- **Achado corrigido neste ciclo:** o template colocava `duracao_alvo_min`, `palavras_por_minuto` e `palavras_por_cena` em `[render]`, mas roteiro, storyboard, narração e hashes de configuração liam esses valores de `[video]`. Os valores customizados podiam ser ignorados. O template agora usa `[video]`; configurações locais antigas em `[render]` são migradas, com precedência para valores explícitos em `[video]`.
- **Testes após a correção:** 78/78 PASS; demo novamente PASS.
- **Não executado:** LLM externo, TTS real, geração real de imagens, OAuth/YouTube LIVE, Telegram, publicação em outras plataformas, piloto Rute 1, produção longa e revisão humana audiovisual de um episódio real.
- **Próxima ação prioritária:** produzir e revisar um episódio real em PT-BR com mídia e voz reais; só depois implementar derivados verticais independentes (Shorts/Reels/TikTok). Não iniciar ainda dashboard avançado, ML, DevOps Agent, Cybersecurity Agent ou migração cloud.
- **Prioridade do MVP:** este registro substitui a recomendação anterior de priorizar um plugin Three.js como próxima ação imediata. O FFmpeg continua sendo o renderer padrão até haver comparação controlada de qualidade, custo, RAM e confiabilidade.


## Próximo ciclo — integração Voice Lab ao pipeline

- ElevenLabs está ligado ao estágio `NARRACAO` por perfil Voice Lab selecionado e auditado.
- `--tts-live` autoriza TTS pago separadamente de `--live` (publicação).
- Antes de chamadas, o pipeline verifica direitos/evidência, auditoria, voice ID, preço estimado, teto por episódio e limite de chamadas.
- Áudios MP3 por cena são cacheados por hash; sidecars guardam perfil, voz, modelo, texto/áudio hash e custo estimado.
- A primeira execução de produção ainda deve ser homologada pelo owner; não há chamada paga nem teste de áudio real nesta entrega.
- Gemini e Fish Audio permanecem no Voice Lab de amostras, sem integração no estágio de produção nesta fase.

## Extensão planejada — Audio Post-Production Engine

**Status:** especificação arquitetural documentada; implementação não iniciada.

O Biblr terá um módulo especializado de pós-produção vocal, complementar ao Voice Lab existente.

### Separação de responsabilidades

- **Voice Lab:** seleção de perfis, auditoria de vozes, direitos e geração TTS.
- **Audio Post-Production Engine:** análise, limpeza, equalização, compressão, de-essing, saturação opcional e controle de loudness.
- **Audio Quality Gate:** validação técnica e avaliação perceptiva.
- **Observer/Budget:** registro de execução, métricas, recursos e custos.

### Diretrizes

- Preservação do áudio original.
- Processamento adaptativo.
- Comparação A/B.
- Perfis configuráveis por tipo de narração.
- Métricas antes e depois do processamento.
- Reutilização da observabilidade existente.
- Ausência de dependências comerciais obrigatórias.
- Homologação humana da qualidade perceptiva.

Documento arquitetural: `docs/AUDIO-POST-PRODUCTION-ENGINE.md`.

Implementação planejada para o Marco 2, sem interromper as entregas prioritárias do Biblr 0.4.0.

Nenhuma funcionalidade deste módulo deve ser considerada implementada até sua efetiva homologação.

## BIBLR ENTERPRISE ARCHITECTURE

Arquitetura empresarial documentada em docs/enterprise/.
Consultar docs/enterprise/README.md.
Roadmap: docs/enterprise/ROADMAP-ENTERPRISE.md.
Autonomia supervisionada, infraestrutura hibrida e prioridade em confiabilidade.
As funcionalidades descritas como arquitetura-alvo dependem de implementacao.


## 15. Diretriz empresarial — Perennial Adaptive Enterprise (2026-12-03)

- **Decisão:** o owner aprovou `docs/BIBLR-PERENNIAL-ADAPTIVE-ENTERPRISE.md` como princípio empresarial e arquitetural obrigatório.
- **ADR:** registrada como ADR-018 em `docs/DECISIONS.md`, status `ACEITA`.
- **Princípio central:** tecnologia é substituível; conhecimento institucional é acumulativo; capacidade de adaptação é permanente.
- **Escopo:** independência tecnológica, contratos e adaptadores, memória institucional, aprendizado operacional mensurável, portabilidade de dados/infraestrutura, experimentação isolada, reversibilidade e governança de autonomia.
- **Limites:** não aprova migração cloud/multi-cloud, infraestrutura distribuída, novos custos, treinamento de modelos, agentes auto-modificáveis ou pivôs automáticos. Decisões materiais continuam sujeitas a aprovação explícita.
- **Invariantes preservados:** gate humano, DRY_RUN, determinismo primeiro, Budget, Observer, eventos append-only, aprovação selada por hash, segurança e fidelidade bíblica.
- **Estado desta entrega:** documentação proposta para integração; nenhuma funcionalidade operacional nova foi implementada ou homologada nesta etapa.
- **Próxima ação:** revisar os documentos na branch `docs/biblr-perennial-adaptive-enterprise`, executar `git diff --check`, confirmar que apenas os arquivos documentais esperados foram alterados, fazer commit e push e abrir PR para `main`.
- **Próximas fases:** PEA-02 inventário de dependências/contratos; PEA-03 memória institucional mínima; PEA-04 observabilidade de aprendizado; PEA-05 laboratório de experimentos; PEA-06 portabilidade validada; PEA-07 recomendações adaptativas; PEA-08 revisão estratégica recorrente. Cada fase exige auditoria e critérios de aceite próprios.


## 16. Estado de continuidade e governança — 2026-12-07

- **Main auditada:** `9f197fb68e465f03921babe4f504c370ea7d0a74` (merge do PR #23).
- **PRs recentes:** #22 (integração OpenRouter e tratamento de retries) e #23 (roadmap/ADRs de inteligência) estão incorporados à main. O PR #23 foi documental; suas ADRs 019–022 continuam propostas, pendentes de aprovação do owner.
- **CI:** run 101 da main concluiu SUCCESS. Os passos de instalação, testes e demo E2E foram concluídos. A contagem exata de testes não foi recuperada nesta consulta; consultar o log antes de registrar número.
- **Versão:** versão do pacote permanece 0.3.0. Não foi criada tag ou release. Identificadores v0.15 e 0.4.0 em branches/documentos não alteram a versão do pacote.
- **Releases:** nenhuma GitHub Release publicada na consulta de 2026-12-07.
- **Backlog:** consultar `docs/ROADMAP.md`; `tasks/prd-pipeline-video-v1/tasks.md` permanece o plano histórico do MVP, em DRAFT, e não é o backlog geral.
- **Branches:** consultar `docs/BRANCH-AUDIT.md`. Vinte e seis branches antigas foram comparadas com a main; vinte e cinco não têm commits exclusivos e uma branch divergente contém somente dois documentos de roadmap. Nenhuma branch foi excluída nesta auditoria.
- **Proteção da main:** GitHub retornou `protected: false`. A política desejada está em `docs/REPOSITORY-GOVERNANCE.md`, mas a alteração remota não foi aplicada pela conexão disponível.
- **Labels:** somente labels padrão do GitHub foram encontradas. Labels customizadas e milestones não foram criadas.
- **Trabalho desta fase:** documentação de governança em branch própria e PR; nenhum código de runtime, dependência ou versão do pacote alterado.
- **Próximos bloqueios:** aplicar proteção da main por configuração administrativa; revisar os dois documentos exclusivos da branch divergente; confirmar uso/PRs/automations antes de excluir branches antigas; executar baseline de testes em ambiente de desenvolvimento e registrar contagem; criar labels e milestones quando houver operação administrativa disponível.
- **Documentos novos:** `docs/VERSIONING.md`, `docs/ROADMAP.md`, `docs/BRANCH-AUDIT.md`, `docs/REPOSITORY-GOVERNANCE.md`.

> Regra de continuidade: nunca afirmar que testes foram executados localmente com base apenas no CI; nunca transformar proposta/roadmap em funcionalidade entregue; nunca excluir branches divergentes sem preservar seus commits exclusivos.

## 4.2 Consolidação documental do episódio DSS001 (2026-12-10)

- **Escopo:** consolidação exclusivamente documental dos artefatos de `docs/episodes/DSS001/`; nenhum código de runtime, configuração de provedor ou dependência foi alterado.
- **Referências:** `roteiro.json` agora associa referências específicas do storyboard ao gancho, às seis seções e à conclusão. `roteiro.md` apresenta as mesmas fontes organizadas por seção.
- **Auditoria:** `AUDITORIA-STORYBOARD.txt` foi regenerada a partir de `storyboard.json`; os 27 registros refletem os IDs, textos, enquadramentos, movimentos, referências, descrições e prompts atualmente versionados.
- **Verificações estáticas:** JSON parseado; 27 IDs únicos; 27 prompts presentes; 27 cenas com referências; referências genéricas removidas dos campos editoriais do roteiro e da auditoria.
- **Testes automatizados:** `NOT_RUN` nesta etapa de edição via GitHub; a validação CI do PR deve ser observada antes do merge. Nenhuma geração de imagem paga foi executada.
- **Gate humano:** DSS001 permanece `AGUARDANDO_APROVACAO`; esta consolidação não aprova o episódio nem autoriza geração paga/publicação.
- **Próxima ação:** revisar e aprovar o PR documental; após merge, retomar o primeiro lote controlado de imagens (cenas 1, 8 e 10), mantendo o gate humano e o Budget.


## 4.3 Estado local de CVI Híbrido V1.2 e storyboard DSS001 — 2026-12-10

> **Escopo e proveniência:** este registro documenta resultados observados no worktree Windows do owner. Na coleta, a branch local era `feat/biblr-mvp-cvi-integration`, com HEAD `d876639` (mesmo commit-base informado para `main`). As alterações CVI estavam no worktree, ainda sem commit/push; portanto não são declaradas como incorporadas à `main` nem como entregues por este repositório remoto.

- **Implementação local:** patch CVI Híbrido V1.2 aplicado em `vbp/storyboard.py`, `vbp/cvi.py`, `vbp/pipeline.py`, `prompts/storyboard.md` e testes/fixtures associados.
- **Versionamento de cache:** `STORYBOARD_RULES_VERSION = "7"`; resolver identificado como `cvi-v1.1` nos metadados observados.
- **Testes locais:** `uv run pytest -q` — PASS, suíte completa sem falhas, conforme saída apresentada pelo owner em 2026-12-10. A contagem exata não foi registrada; não inferir número.
- **Diff:** `git diff --check` não apresentou erro de whitespace; exibiu avisos de conversão LF/CRLF do Git para arquivos modificados.
- **Reconstrução DSS001:** `uv run python -m vbp.cli run --episode DSS001 --until STORYBOARD --rebuild-storyboard` — PASS (run `20261210-132754-c6227e`).
- **Integridade do roteiro:** SHA-256 de `workspace/episodios/DSS001/roteiro.json` permaneceu `a96637d4afb7582b9ac5fe81848e0fc5a346e719cd86d665bf3721711af3a608` antes e depois da reconstrução; o roteiro não foi alterado.
- **Storyboard resultante:** 19 cenas. No relatório apresentado, 14 descrições foram aceitas e 5 rejeitadas pelo validador. Permanecem problemas de composição repetitiva/genérica em cenas rejeitadas (1, 8, 10, 11 e 19); a qualidade visual do episódio ainda requer revisão e correção antes de aprovação.
- **Gate:** DSS001 continua sem aprovação humana registrada. Não executar imagens pagas, TTS LIVE, render final ou publicação antes da revisão/aprovação exigida.
- **Próxima ação técnica:** auditoria independente do CVI V1.2; corrigir composições rejeitadas; atualizar testes e documentação; só então preparar branch/PR de implementação. Não misturar esse código local não publicado com este registro documental.

## 4.4 Perfil de voz documental Charon — 2026-12-10

- **Perfil selecionado no Voice Lab:** `m-documentario-charon`; provedor `gemini`; voz `Charon`; preset de pós-processamento `charon-documentary-v1`.
- **Ficha local:** `workspace/voices/m-documentario-charon/ficha.json`. O perfil identifica `referencia.wav` como referência aprovada. O arquivo de áudio e a ficha local permanecem no workspace e não são copiados para o Git por esta atualização.
- **Caracterização aprovada pelo owner:** voz masculina adulta madura, grave moderada, com pausas deliberadas. Auditoria registrada: 4,0/5.
- **Referência master:** `A-documentary-48k.wav`, WAV mono, PCM 24-bit, 48 kHz; SHA-256 `b7771ef820fade744e74238a0281b24cc4c5ddbc39919569750821abfd109c3d`.
- **Masterização documental:** high-pass em 70 Hz; EQ em 140 Hz (+1,5 dB), 300 Hz (-1,5 dB) e 3.000 Hz (+1,5 dB); compressor (threshold 0,125; ratio 2,5; attack 15 ms; release 100 ms); loudness `I=-16 LUFS`, `TP=-1,5 dBTP`, `LRA=11`. Saída WAV mono, 48 kHz, PCM s24le. O original deve ser preservado.
- **Aceite de dados Gemini:** o owner aceitou em 2026-12-10 as condições aplicáveis ao Gemini API Free Tier. Esse aceite é separado da licença/direitos de uso da voz e não os comprova.
- **Direitos:** `confirmed=false`, status `pending_verification`. Não declarar licença comercial confirmada nem liberar produção com base apenas no aceite de dados.
- **DSS001:** a configuração local informada aponta `narracao.provedor = "gemini"` e `voice_profile = "m-documentario-charon"`. Na verificação registrada, não havia WAVs em `workspace/episodios/DSS001` nem em `workspace/runs`; nenhuma narração real de DSS001 foi gerada nesta etapa.
- **Controle de custo:** não foi executada chamada TTS nesta atualização. Manter DRY_RUN como padrão; qualquer chamada real depende de autorização explícita, orçamento e gates existentes.
- **Documento de referência versionado:** `docs/VOICE-PROFILE-CHARON.md` contém o resumo não binário do perfil. A ficha JSON integral, referências WAV e amostras continuam locais, fora do commit.

## 4.5 Estado desta atualização documental — 2026-12-10

- Esta branch registra HANDOFF, CHANGELOG e resumo documental do perfil Charon; não incorpora alterações de runtime CVI que ainda existem somente no worktree local do owner.
- A versão do pacote permanece `0.3.0`; não foi criada tag ou release.
- PR/CI devem ser revisados antes do merge. Revisão independente do CVI permanece `NOT_RUN`.

## 4.6 Verificação de continuidade em ambiente Cloud — 2026-12-10

- O PR #71 foi incorporado em `7b8985d`, com checks do PR e da main em PASS.
- O CVI V1.2 do Windows continua pendente de recuperação. A baseline Cloud
  paralela usa regras v5. Nela, a reconstrução determinística do roteiro
  versionado produziu 19 cenas e preservou seu hash. Esse roteiro difere do
  arquivo cujo hash foi registrado em 4.3. As decisões 14/5 e os cinco defeitos
  visuais do Windows permanecem NOT_RUN nesta instância.
- A pasta de Charon é o limite para o áudio de referência. A preparação de voz
  rejeita caminhos absolutos e referências que escapam dessa pasta, inclusive
  via symlink. O guia Voice Lab documenta a integração Gemini já disponível.
- PASS: `python -m pytest -o addopts='' -q` executou 315 testes nesta branch
  baseada em `7b8985d`. `git diff --check` passou. TTS real, imagens pagas,
  render final do DSS001 e publicação permanecem NOT_RUN. `independent: false`.
- Próxima ação: recuperar o diff v7 e o relatório de reconstrução do worktree
  Windows. Usar os textos e IDs dessa execução para revisar as cenas 1, 8, 10,
  11 e 19. Direitos da voz e aprovação do episódio continuam pendentes.

## 4.7 Recuperação CVI V1.2 a partir dos anexos Windows

- Branch de integração baseada em `dea9f0e`; PRs #71 e #72 incorporados e
  CI da base em PASS. O CVI recuperado usa regras 8 e resolver `cvi-v1.2`.
- O patch e o payload comum foram reconciliados; somente código, testes,
  fixture e prompt entraram. A implementação v5 Cloud continua separada.
  A referência documentada da v7/v1.1 é histórica. O ZIP-base do manifesto
  permanece indisponível.
- Os guards de reconstrução exigem um episódio e roteiro existente,
  bloqueiam aprovações registradas e impedem mídia e publicação na execução.
  O pacote de estabilidade cobre CANCELLED/130 e reinicialização de compliance.
- PASS: reconstrução determinística de 19 cenas do roteiro recuperado,
  categorias e evidências conferidas, cinco fallbacks distintos e SHA-256
  preservado. PASS: duas demos offline com FFmpeg e DRY_RUN.
- PASS: suíte completa, 347 testes; `git diff --check` sem erros no diff da branch.
- NOT_RUN: revisão editorial humana e homologação visual final do DSS001,
  chamadas LIVE e produção de mídia do DSS001. `independent: false`.
- Próxima ação: revisar os cinco fallbacks e a integração pela interface do PR.
  O contrato e a procedência estão em [CVI híbrido](docs/CVI-HIBRIDO.md).

## 4.8 Triagem do Diretor de Arte e propostas DSS001

- A branch de triagem parte do PR #73 e oferece `review-art` para ler
  um storyboard explícito e emitir indícios determinísticos em JSON.
  O comando não carrega configurações nem instancia o pipeline.
- PASS: 41 testes focados em triagem do Diretor de Arte, CVI e fontes;
  `git diff --check` limpo. A inspeção do storyboard recuperado sinalizou
  câmera repetida entre as cenas 9 e 10. A repetição temática entre as
  cenas 18 e 19 continua como observação editorial.
- NOT_RUN: suíte completa com fluxos de render, renderização, geração
  de mídias e publicação. `independent: false`.
- As propostas das cenas 1, 8, 10, 11 e 19 permanecem pendentes para
  revisão humana no recorte CVI de 19 cenas. Próxima ação: confirmar a
  direção de cada cena antes de editar o storyboard.

## 4.9 Auditoria do preflight do Diretor de Arte

- Base auditada: `1bac602`. A triagem agora distingue repetição adjacente
  de motivo recorrente, sinaliza campos incompletos e identifica o modo
  DRY_RUN. Câmera igual com assuntos diferentes recebe apenas o indício
  de câmera. A decisão sobre continuidade continua humana.
- PASS: 24 testes do comando e 371 testes na suíte completa. Duas demos
  isoladas produziram vídeo, áudio e legendas em DRY_RUN após o gate
  simulado. `git diff --check` passou. `independent: false`.
- PASS: triagem do DSS001 recuperado de 19 cenas. Foram emitidos seis
  indícios de câmera repetida, um de composição adjacente (10–11) e
  dois de motivo recorrente (1–10 e 11–19). Hash inalterado; o storyboard
  editorial de 27 cenas ficou fora da triagem.
- Próxima ação: revisar o PR separado. Sua base é a branch do PR #73,
  ainda aberto na verificação. Validade histórica, direitos visuais e
  aprovação do DSS001 continuam sujeitos à decisão humana.

## 4.10 CI sintético para o gate do PR #74

- A branch do Diretor de Arte incorpora a main `7a1d2a0` por merge local
  sem conflito. Os commits `1bac602` e `e843f8a` continuam no histórico.
- O check obrigatório `testes` usa namespace de rede próprio e ambiente
  limpo após instalar as dependências. A suíte continua integral. O script
  confere o gate do DEMO01, LLM fake, placeholders, silêncio, trilhas do
  MP4, publicação DRY_RUN e integridade dos arquivos de trabalho.
- PASS local: suíte e duas demos sob filtro seccomp herdado que bloqueou
  sockets e conexões. O namespace do GitHub Actions é validado no runner.
- NOT_RUN: geração de mídia real, TTS, render final e publicação DSS001.
  Nenhum arquivo editorial ou fixture DSS001 foi alterado.

## 4.11 DSS001 — revisão humana do recorte de 19 cenas

- Em 10/12/2026, o proprietário autorizou registrar REQUER AJUSTE para as
  cenas 1, 8, 10, 11 e 19. O registro preserva a transição do estado
  PENDENTE e distingue o parecer humano do histórico CVI.
- A cópia versionada altera apenas `descricao` e `prompt_imagem` dessas
  cenas. O roteiro oficial, o storyboard editorial de 27 cenas, o fixture
  CVI de 19 cenas e as demais 14 cenas do recorte permanecem intactos.
- PASS: 54 testes direcionados, comparação de estrutura e hashes, e
  `review-art` em DRY_RUN. A triagem passou de nove para seis indícios,
  todos de repetição de câmera já presente. `independent: false`.
- NOT_RUN: suíte com geração de mídia, demos, CI de mídia, chamadas a
  provedores, publicação e aprovação editorial. O workflow padrão de
  testes foi suprimido para este commit por incluir geração de mídia sintética.
- Próxima ação: revisar as cinco versões e registrar a decisão humana.
  [Registro](docs/episodes/DSS001/cvi-19/REVISAO-HUMANA.md) ·
  [Relatório e prompts](docs/episodes/DSS001/cvi-19/RELATORIO-CENAS.md).


## 4.12 Decisão editorial posterior do DSS001 — 2026-12-10

- O proprietário aprovou editorialmente as composições revisadas das cenas 1, 10, 11 e 19 do recorte CVI de 19 cenas.
- A cena 8 permanece genérica; não representar um fac-símile identificável de `1QIsaᵃ` sem referência visual autorizada e nova revisão.
- A decisão posterior foi registrada como DEC-002 em `docs/episodes/DSS001/cvi-19/REVISAO-HUMANA.md`, preservando DEC-001 (REQUER AJUSTE) como histórico.
- A aprovação é estritamente editorial. Geração de imagens, TTS/narração real, render, publicação e chamadas pagas continuam NÃO AUTORIZADOS, dependendo de autorização operacional separada do proprietário.
- Integridade vinculada: storyboard revisado SHA-256 `c2b2376e8e809ff964e895e4ea9ff833e36359ef3bd17da9fe31ab0fa2b958fa`. O hash do storyboard não substitui a aprovação operacional selada pelo pipeline.
- Verificação nesta atualização documental: registro humano versionado; nenhuma mídia ou chamada externa foi executada. A CI será observada no PR após este commit. Revisão independente: `NOT_RUN`.
- Próxima ação: concluir a revisão factual/documental do DSS001 e preparar um plano de validação sem mídia. Só solicitar autorização específica quando houver um lote de teste delimitado, estimativa de custo e direitos de voz/assets verificados.

## 4.13 Auditoria factual e documental preliminar do DSS001 — 2026-12-10

- Corrigida a referência do jarro de Qumran do Metropolitan Museum: o ID 324055 apontava para um recipiente mesopotâmico; o registro correto é 325659 (Qumran, Caverna 1Q).
- A URL foi corrigida em roteiro.json, roteiro.md, storyboard.json e AUDITORIA-STORYBOARD.txt. Somente a referência foi alterada nesses quatro arquivos.
- Adicionado AUDITORIA-FACTUAL-DOCUMENTAL.md com achados sobre a narrativa da pedra (qualificar como relato tradicional), materiais dos artefatos nos prompts CVI-19, rastreabilidade de fontes e detalhes de procedimentos de conservação.
- No recorte CVI-19, 16/19 cenas ainda usam placeholder de referências e 3/19 estão sem referências. A cópia aprovada não foi modificada para preservar a decisão humana e o hash vinculados; correções devem ocorrer em nova versão e passar por nova revisão humana.
- Os prompts CVI-19 das cenas 4, 5, 6, 7, 12, 13 e 15 identificam papiro sem evidência individual. A IAA informa aproximadamente 80% couro/pergaminho e 20% papiro.
- Nenhuma mídia, TTS, render, publicação ou chamada paga foi executada. Nenhuma alteração de runtime foi feita.
- Estado: correção documental versionada nesta branch; CI/PR ainda pendentes. Revisão acadêmica independente e revisão teológica: NOT_RUN.

## 4.14 Matriz provisória de rastreabilidade do CVI-19 — 2026-12-10

- Criada MATRIZ-RASTREABILIDADE-CVI19.md com mapeamento das 19 cenas para fontes institucionais candidatas, temas e ressalvas editoriais.
- A matriz é provisória e baseada na seção de origem de cada cena; ainda requer conferência frase a frase, trechos exatos e data de consulta.
- A matriz não altera os placeholders do storyboard revisado nem revalida a decisão humana DEC-002. Uma nova versão do CVI-19 exige novo hash e revisão humana.
- Gate de mídia permanece fechado.

## 4.15 Auditoria de integridade do Voice Lab

- A referência vocal é selada na seleção e verificada antes da consulta ao cache. A autorização de produção continua bloqueada no transporte remoto.
- Validação local com rede bloqueada: 50 testes focados, 386 testes na suíte completa e duas demos sintéticas, todos PASS. TTS real e validação do original Windows NOT_RUN.
- Antes de usar um perfil legado, revisar explicitamente o original e seus direitos. Consulte o [relatório de segurança](docs/VOICE-LAB-SEGURANCA.md).

### Configuração explícita e inspeção do Charon

- Base `6d37130`. Use `voice inspect-charon --library <biblioteca>` em modo somente leitura. A opção Charon fica em `config/pipeline.charon.example.toml`. O modelo efetivo e a voz são verificados na preparação. A síntese remota permanece bloqueada.
- Originais Windows indisponíveis no Cloud. Nenhum dos 221 WAVs correspondeu ao digest registrado. A homologação original continua NOT_RUN. Veja o [relatório e procedimento Windows](docs/VOICE-LAB-HOMOLOGACAO.md).
- O trabalho cumulativo `b86c54a` segue separado e preservado. Os originais e documentos editoriais DSS001 ficaram intactos.

### Auditoria final do Charon

- Evidência Windows recebida para referência PCM24 mono a 48 kHz, com 18,74 s e SHA-256 esperado. O selo segue NOT_RUN.
- A branch do PR #78 incorpora o orçamento cumulativo já implementado em `b86c54a`. O Charon agora exige auditoria atrelada ao digest e fonte canônica na seleção. O transporte remoto continua bloqueado.
- Submeter o [relatório de auditoria](docs/VOICE-LAB-AUDITORIA-FINAL.md) à revisão humana. Selo, procedência de mastering e direitos reais permanecem pendentes.

### PR #78 — Correção dos quatro achados P1/P2

- Destinos de fichas ancorados no diretório, commit por arquivo com registro de recuperação e serialização por perfil. Preservada a invalidação de direitos e selo.
- FFmpeg usa a cópia verificada do áudio identificado no manifesto. O pipeline protege o episódio entre cache e render, e o SQLite bloqueia PASS concorrente enquanto houver reserva ativa.
- Rede bloqueada: 60 testes focados e 419 na suíte passaram. Windows nativo NOT_RUN. PR aberto para revisão, sem merge. Veja [reproduções e recuperação](docs/VOICE-LAB-CORRECOES-P1-P2.md).

### Voice Lab multiprovedor

- Base do PR #78 em `6f1f99b`. Contrato compartilhado para Gemini, ElevenLabs, Fish e Google Cloud Chirp. O caminho de render, o ledger por episódio, o perfil Charon e os gates anteriores foram preservados.
- Fish S3 Pro tem estimativa por byte UTF-8 baseada na tabela publicada. Chirp usa caracteres e SDK opcional com ADC. Tarifas Chirp e Gemini de janeiro de 2027 precisam de verificação antes de qualquer autorização futura. Transporte remoto continua bloqueado.
- O benchmark aceita capturas locais e registra hashes, normalização e revisão humana. Consulte [arquitetura e homologação](docs/VOICE-LAB-MULTIPROVIDER.md) e [benchmark](docs/VOICE-LAB-BENCHMARK.md). Windows e provedores reais NOT_RUN.
- Evidência local offline: 80 testes focados e 430 na suíte final. Baseline: 419. Sem chamadas reais.

### PR #79 — Contagem de quadros WAV

- O validador PCM compara o chunk `fact` aos quadros do payload `data` e recusa contagens incompatíveis ou ambíguas. O fluxo existente valida antes de publicar áudio ou sidecar.
- Veja o [relatório técnico](docs/PR-79-WAV-FACT-FIX.md) para os testes offline e as reproduções. Nova auditoria independente e homologação do backend real continuam pendentes. Manter o PR bloqueado.


### Estado do PR #79 em 2026-12-16

- Candidato congelado integrado à branch: `8dfcdc164f8f3182334b209b6dcaedf2f49baca6`; avanço feito por fast-forward, sem reescrever histórico.
- CI GitHub no SHA exato: run `48879654331`, **586 testes aprovados em 15,49 s**, com rede bloqueada e transporte sintético.
- O contrato `VoiceAuthority` continua sem adapter de produção: `get_authority()` falha de forma fechada. O transporte remoto TTS permanece bloqueado no código.
- Backend real, duas instâncias, failover, homologação Windows e revisão por terceiro independente permanecem NOT_RUN. Não houve síntese real, consumo de créditos ou publicação.
- A autorização do proprietário em 2026-12-16 permite incorporar o código e os testes offline. Ela não libera o backend, o transporte TTS ou a produção audiovisual.

### Sincronização da PR #79 com main — 2026-12-16

- A branch foi sincronizada com `main` por merge commit `ce562c5378fa8cbaace9aca31ab42118aaaae58d`, preservando os dois pais: Voice Lab e `main` em `110c6b5babb87549daefe201dde5bdab2c08b100`.
- A comparação confirmou **14 commits à frente, 0 atrás** e 44 arquivos no escopo da PR. Os cinco caminhos exclusivos de `main` não se sobrepõem aos 44 caminhos da branch.
- A auditoria de CI identificou trailing whitespace em `docs/PR-79-THIRD-INDEPENDENT-AUDIT.md`; corrigido no commit `012b804fead380e969f1ae5726c3df7e72cf9c2b`.
- A validação do novo HEAD sincronizado deve concluir antes de qualquer merge da PR. O selo de backend real e Windows permanece NOT_RUN.

### Revalidação após sincronização — 2026-12-16

- HEAD final validado: `8bbae4ec1411c4f0fc84548ac7c878c853cb75c7`; `main`: `110c6b5babb87549daefe201dde5bdab2c08b100`.
- Comparação: 15 commits à frente, zero atrás; 44 arquivos alterados. O GitHub reportou `mergeable=true` e `mergeable_state=clean`.
- CI do HEAD final: run push `49902103845` e run pull request `49902115304`; ambos concluídos com sucesso. O job obrigatório `testes` aprovou **586 testes em 23,30 s**.
- Os três achados da terceira auditoria histórica (recuperação Charon, nova reserva para cena comprometida e isolamento do benchmark diante de ledger corrompido) foram reproduzidos e corrigidos na quarta rodada, commit `00200016769c346305b6add26970a2c2efde4ac4`. Regressões específicas estão em `tests/test_pr79_fourth_round.py`; a documentação da rodada registra 498 testes PASS.
- O relatório da terceira auditoria permanece preservado como registro histórico; não deve ser interpretado isoladamente como estado atual do código. A auditoria independente por terceiro continua pendente (`independent: false`).
- Bloqueios reais ainda abertos: adapter/backend externo de `VoiceAuthority`, autenticação e persistência distribuída, integração TTS real, homologação Windows nativa, evidências reais de captura/faturamento/licenciamento e revisão independente. `get_authority()` permanece fail-closed; nenhum TTS real foi habilitado.
- **Decisão:** PR pronta no nível de CI e regressão offline, mas não fazer merge até a revisão independente exigida. Não confundir CI verde com homologação operacional.


## 10. Continuidade Research Intelligence — 2026-12-16

### Objetivos autorizados
1. Concluir o primeiro documentário bíblico DSS001.
2. Integrar pesquisa real, evidências e roteiro.
3. Preparar núcleo multi-editorial sem misturar conhecimento entre domínios.

### PR #93 — Research Intelligence
- Branch: feat/research-to-script-editorial-profiles.
- PR: https://github.com/Mayerikson/Biblr/pull/93 (Draft; não fazer merge automático).
- Base: main preservada.
- Implementação: vbp/editorial_profiles.py, vbp/research_discovery.py, vbp/research_script.py, isolamento em research_store.py, knowledge_builder.py, research_cli.py, script.py e pipeline.py.
- Guia operacional: docs/RESEARCH-INTELLIGENCE-V1.md.
- ADR: docs/ADR-026-EDITORIAL-PROFILE-ISOLATION.md.

### Comandos previstos
- python scripts/vbp.py research profiles
- python scripts/vbp.py research run --topic "..." --profile biblr-biblical --episode DSS001 --confirm-llm --confirm-network
- python scripts/vbp.py research discover --topic "..." --profile biblr-biblical --episode DSS001 --confirm-llm --confirm-network
- python scripts/vbp.py research build --evidence EV_ID --episode DSS001 --profile biblr-biblical --confirm-llm
- Ativar research.require_evidence=true somente depois de revisar o corpus e gerar claims suficientes.
- Executar python scripts/vbp.py run --episode DSS001 --until ROTEIRO para validar o caminho fundamentado.

### Bloqueios e não inferir
- CI da PR #93: HEAD `96b119e4e2c49734365108a80003897ea2235054`; runs push #895 e pull-request #896 concluídos com sucesso. Job obrigatório `testes`: **616 testes PASS em 24,12 s**. A execução inclui `pypdf` real instalado via `requirements-dev.txt` e extra `dev`, além de testes para PDF sem camada textual e PDF criptografado. É validação automatizada offline/sintética, não homologação de fontes reais nem mídia DSS001.
- Pesquisa web é controlada e fontes permanecem UNVERIFIED.
- O comando research run orquestra planejamento, descoberta, ingestão, extração e avaliação. O estágio ROTEIRO também pode disparar esse fluxo quando research.auto_run, research.allow_network e research.allow_llm estiverem ativos; todos são false por padrão. A tentativa fica registrada em episodios/<id>/pesquisa.json para evitar repetição automática.
- Perfil History/Science não ativo.
- Mídia real, voz real, render integral, Shorts e distribuição do DSS001 continuam NOT_RUN até execução no ambiente com credenciais e assets reais.

## Atualização — revisão humana de fontes (2026-12-17)

- Adicionado ledger append-only `research_source_reviews`, separado da avaliação automática de suporte textual.
- Cada decisão humana (`VERIFIED`, `REJECTED`, `REVIEW_REQUIRED`, `INACCESSIBLE`) registra revisor, justificativa, timestamp, perfil e hash do conteúdo da fonte.
- A revisão não altera o registro de ingestão nem promove automaticamente `verification_status`; a proveniência original permanece preservada.
- O contexto e o manifesto do roteiro passam a expor `source_review_gate` e a decisão de revisão por fonte. Fontes cuja decisão humana mais recente seja `REJECTED` deixam de fornecer claims ao roteiro.
- A decisão humana é válida apenas para o SHA-256 exato revisado. Se o conteúdo associado à fonte mudar, a revisão passa a `STALE_REVIEW`, o gate retorna a `PENDING` e uma rejeição antiga não bloqueia conteúdo novo.
- Ausência de revisão mantém o gate em `PENDING`; avaliações `DIRECT` continuam significando apenas suporte textual, não autoridade da fonte.
- Cobertura automatizada adicionada para decisões, histórico append-only, rejeição de fontes e manifesto de rastreabilidade. Homologação depende da CI do novo HEAD.

### Operação do ledger de revisão

Registrar uma decisão humana para uma fonte capturada:

```bash
python scripts/vbp.py research review-source ^
  --source-id "src-..." ^
  --reviewer "nome-ou-id-do-revisor" ^
  --decision VERIFIED ^
  --rationale "Identidade institucional, autoria e proveniência conferidas."
```

Decisões aceitas: `VERIFIED`, `REJECTED`, `REVIEW_REQUIRED` e `INACCESSIBLE`. Cada chamada acrescenta uma decisão ao histórico; não edita nem apaga decisões anteriores. Use `python scripts/vbp.py research review-status --source-id "src-..."` para consultar a última decisão e detectar revisão obsoleta; `python scripts/vbp.py research status` mostra a cobertura agregada. Uma decisão `REJECTED` mais recente exclui aquela fonte do contexto de roteiro; o gate só fica `PASS` quando todas as fontes efetivamente usadas têm decisão humana `VERIFIED`.

### Revisão humana de afirmações (claim review)

A avaliação automática `DIRECT` comprova apenas que o trecho sustenta textualmente a afirmação. Ela não aprova a afirmação para publicação.

Registrar a decisão humana:

```bash
python scripts/vbp.py research review-claim ^
  --claim-id "claim-..." ^
  --reviewer "nome-ou-id-do-revisor" ^
  --decision APPROVED ^
  --rationale "Afirmação confrontada com o trecho original e contexto conferido."
```

Decisões: `APPROVED`, `REJECTED` e `REVISION_REQUIRED`. Consultar:

```bash
python scripts/vbp.py research claim-status --claim-id "claim-..."
python scripts/vbp.py research status
```

A revisão é append-only e vinculada ao hash conjunto da afirmação, citações, evidências e conteúdo das fontes. Qualquer alteração torna a decisão anterior `STALE_REVIEW`. Afirmações rejeitadas ou com revisão obsoleta não entram no contexto de roteiro. A liberação editorial exige, separadamente, fontes `VERIFIED` e afirmações `APPROVED`; a geração de rascunhos permanece identificada como pendente até os dois gates passarem.
A aprovação final do episódio (`vbp approve`) revalida as decisões atuais diretamente no SQLite: fontes precisam continuar `VERIFIED` e claims precisam continuar `APPROVED`. Uma decisão posterior de rejeição/revisão ou uma alteração de hash bloqueia a aprovação, mesmo que o manifesto antigo ainda mostre `PASS`. É necessário reconstruir o contexto/manifesto após as revisões humanas.
Nota de governança: o campo `--reviewer` registra a atribuição declarada no ledger, mas não autentica a identidade do operador. A autenticação/autorização do revisor deve ser fornecida pela camada de acesso operacional antes de uso multiusuário em produção.


## Atualização de continuidade — Trend Intelligence rebased (2026-12-17)

- PR #93 foi integrada à main por squash em `e9354b874c949cd1a176ed825ddbab703b2b8b09`; CI push da main ainda estava em execução no checkpoint inicial. A PR introduziu Research Intelligence, perfis editoriais, revisão append-only de fontes/claims e gates de liberação. CI exata do HEAD da PR: 673 testes PASS; homologação real de pesquisa/DSS001 permanece NOT_RUN.
- PR #92 permanece Draft e não integrada: material editorial DSS001 e CVI-19 V2 ainda requerem aprovação humana; não liberar geração de mídia com base apenas em auditoria estrutural.
- PR #56 está divergente (11 commits à frente e 35 atrás da main); não fazer merge direto. Seu módulo, testes e documentação estão sendo transplantados em branch nova baseada na main atual, preservando o CLI/Research já integrados.
- Nova branch: `feat/global-trend-intelligence-rebased-001`. Escopo: reutilizar o SQLite `State`, Google Trends RSS e CSV histórico, ranking transparente e CLI `trends`. Sem LLM, APIs pagas, criação automática de episódios ou publicação.
- Homologação real do RSS oficial ainda depende de acesso de rede autorizado; testes offline/simulados não comprovam disponibilidade dos feeds.
- Próxima ação: executar CI no HEAD exato da nova branch; corrigir falhas; depois integrar Google Alerts como ingestão de sinais monitorados, sem alegar API oficial inexistente.


## Continuidade — Alert Intelligence V1 (2026-12-17)

- Branch `feat/alert-intelligence-rss-001` baseada na main após a integração de Trend Intelligence (#94). Escopo: ingestão RSS/Atom curada, deduplicação append-only, armazenamento no SQLite existente e importação explícita de entradas para o Research Store.
- Google Alerts pode entregar alertas por RSS quando a opção estiver disponível na conta; o Biblr recebe a URL fornecida pelo operador. URL do feed é tratada como privada e não aparece em listagens/logs.
- Coleta reutiliza SafeWebFetcher com validação SSRF e limites existentes; DTD/entities XML são recusados. Entradas permanecem sinais; importação captura artigo e mantém fonte `UNVERIFIED`.
- Rede exige `--confirm-network`; nenhum LLM, episódio, mídia ou publicação é acionado. CI desta branch ainda pendente.
- PR #94 foi integrada em `95b03600b9434cf89c3a205bf8a93ed27a1c058a`; CI da PR no HEAD `afd354bd7bf4da068d4550b6d6bec7b418c515d2`: **708 testes PASS**. RSS real ainda não homologado.


## 15. Atualização — integração Charon CLI e baseline CI (2026-12-17)

- PR #103 merged na `main`: `6da4b1663219303078ff849592626859ebfa11cf`.
- Corrigida a ordem dos argumentos de `record_charon_decision(pin, decision, reference)` no adaptador CLI `voice charon-decision`; teste de regressão cobre `approve` e `revoke`.
- CI push do HEAD testado `bbe3b09b955059fad9888ce1ba41564ca39497ee`: **740 testes PASS em 28,00 s**; Ubuntu 24.04.5, Python 3.12.16, FFmpeg/FFprobe 6.1.1.1.
- Duas demos sintéticas independentes PASS: primeira execução BLOCKED no gate humano, segunda PASS com placeholders, áudio silencioso, MP4 verificado e publicação DRY_RUN. A CI executou em namespace de rede isolado.
- O SHA testado contém o mesmo conteúdo de código/documentação incorporado pelo squash merge; a execução de CI do merge commit deve ser acompanhada separadamente.
- Limite da evidência: esta CI não executou `compileall`, `doctor` ou homologação nativa Windows; esses itens permanecem NOT_RUN. Não declarar baseline local completo.
- PR #93 foi merged em `e9354b874c949cd1a176ed825ddbab703b2b8b09`; remover a indicação antiga de Draft deste handoff.
- Issue #104 aberta para provisionar autoridade externa rollback-resistant e gateway Charon. Implementação exige serviço externo, autenticação e segredo de deployment; manter fail-closed, sem serviço pago, sem chamadas TTS e sem aprovação automática.


## DSS001 — reconciliação editorial recuperada na main atual (2026-12-17)

- Recuperadas as revisões aprovadas do roteiro e storyboard de 27 cenas, mantendo sincronização entre Markdown, JSON e storyboard.
- Cenas 6, 9 e 18 receberam ajustes de narração; cenas 12 e 16 permanecem com redações aprovadas, com suas fontes ainda sujeitas à verificação factual.
- Incluídas auditoria histórica/visual de 27 cenas, matriz de evidências, auditoria estrutural do recorte CVI-19, storyboard V2 e registros de revisão editorial.
- As auditorias são triagem documental e estrutural; não equivalem a aprovação acadêmica independente, validação visual por pixels ou liberação de direitos de mídia.
- A ingestão das fontes, revisão de claims, aprovação humana final, direitos dos assets, narração, renderização e QA audiovisual permanecem pendentes.


## Charon external authority — integration candidate (2026-12-17)

- The external Cloudflare Worker and Python HTTPS adapter are integrated on the current main line.
- The service uses a SQLite-backed Durable Object for append-only streams, CAS, exact approval/evidence pinning, one-use dispatch tickets and STARTED/UNCERTAIN/COMPLETED operation states.
- The Python adapter fails closed when HTTPS configuration is absent; there is no local fallback.
- The manual deployment workflow is restricted to main and keeps TTS disabled. Generated tokens and local Worker files are gitignored.
- CI includes synthetic Worker tests, Wrangler dry-run, local Durable Object smoke coverage and Windows-native Python/Node tests.
- NOT_RUN: Cloudflare deployment, secrets provisioning, Google service-account OAuth, billable TTS, real audio output and external rollback anchoring. Do not mark Charon rights as cleared; voice rights remain pending evidence.


## Charon external authority — integration candidate (2026-12-17)

- The external Cloudflare Worker and Python HTTPS adapter are integrated on the current main line.
- The service uses a SQLite-backed Durable Object for append-only streams, CAS, exact approval/evidence pinning, one-use dispatch tickets and STARTED/UNCERTAIN/COMPLETED operation states.
- The Python adapter fails closed when HTTPS configuration is absent; there is no local fallback.
- The manual deployment workflow is restricted to main and keeps TTS disabled. Generated tokens and local Worker files are gitignored.
- CI includes synthetic Worker tests, Wrangler dry-run, local Durable Object smoke coverage and Windows-native Python/Node tests.
- NOT_RUN: Cloudflare deployment, secrets provisioning, Google service-account OAuth, billable TTS, real audio output and external rollback anchoring. Voice rights remain pending evidence.


## 18/12/2026 — encerramento MVP 1 e repriorização cinematográfica

- Registro histórico anterior à integração da AVP PR #39: o quadro central ainda registrava ICS-AFFILIATE-001 ACTIVE. A decisão do owner foi integrada em AVP PR #39; o estado atual está em docs/checkpoints/CURRENT.md. ICS permanece pausado, não concluído.
- Escopo desta PR: documentação apenas, main de referência 19b4ef4d7307ce6c906b99f9a522d2453ee33949; checkpoint draft #164 em a2d93bca0b2ca0c33afbbce8bde6821fa472919b preservado. Não há merge ou release.
- PASS (inspeção GitHub): PRs #93, #94, #95, #97, #98 e #66 merged; #56, #147 e #164 draft; issue #160 aberta; CI #2226 de #164 SUCCESS. CLI e referências Antares/Piloto Rute lidos em main.
- Avaliação do proprietário: voz e amostra ilustrada aprovadas como aprendizado, continuidade e atuação insuficientes; 27 cenas completas não produzidas. Ver documento de fechamento.
- NOT_RUN: novos testes locais, geração, render, publicação, revisão independente. Nenhuma alteração de runtime ou custo novo.
- Próxima ação histórica, agora superada: reconciliar WIP central. AVP PR #39 foi merged; M2-01A está concluída, M2-01B está BLOCKED por ausência de dados de Trends/Alerts e M2-01C está NOT_RUN. AVP PR #40 sincronizou o board central e o próximo passo. Consulte docs/checkpoints/CURRENT.md.

## 18/12/2026 — refinamento comercial do MVP 2 (PR #165)

- Owner concordou com estúdio audiovisual multi-editorial, inteligência de audiência, calendário retroativo de produção, validação externa e aprendizado medido; futura integração com ICS sem duplicação. Classificação IN-SCOPE documental da repriorização autorizada; main central ICS-AFFILIATE-001 ACTIVE, proposta BIBLR-MVP2-MOTION-001 na [AVP #39](https://github.com/Mayerikson/ai-venture-powerhouse/pull/39) ainda draft. Não ativar segundo WIP.
- Atualizados plano canônico, README raiz/app, arquitetura, roadmaps e este handoff no mesmo commit; não alterado runtime/testes. Tema público não selecionado; pesos iniciais hipóteses, janela de janeiro exemplo, métricas/feedback ainda NOT_RUN. Nenhuma inferência, publicação, compra de tráfego ou chamada paga; revisão independente NOT_RUN.
- Evidência anterior preservada: CI #2229 falhou em duas fixtures sintéticas com validade expirada (954 Python aprovados; Charon Windows e Worker PASS). Não reabrir MVP 1 para corrigir nesta entrega. CI novo não presumido aprovado; verificar HEAD na PR.
- Registro histórico supersedido: a AVP PR #39 foi merged e o WIP=1 canônico é BIBLR-MVP2-MOTION-001. A próxima dependência de M2-01 é dado histórico do Trends ou autorização para coleta pública gratuita; não iniciar M2-02 antes do shortlist.


## 18/12/2026 — Biblr Motion: prioridade e checkpoint de preparação

- Prioridade vigente: MVP 2 cinematográfico / Biblr Motion. MVP 1 permanece congelado; não reabrir DSS001 nem repetir auditorias.
- Documento canônico: [MVP1-CLOSURE-MVP2-PLAN.md](docs/MVP1-CLOSURE-MVP2-PLAN.md). Catálogo audiovisual: [BIBLR-MOTION-PRODUCTION-CATALOG.md](docs/BIBLR-MOTION-PRODUCTION-CATALOG.md).
- PR de documentação: [Biblr #165](https://github.com/Mayerikson/Biblr/pull/165), branch `docs/mvp1-closure-mvp2-cinematic-priority`, Draft. Esta atualização adiciona catálogo recuperado, cenários, estimativas, shortlist temática e gates M2-01 a M2-06. Nenhum runtime/teste/workflow foi alterado.
- M2-01A (inspeção estática de código, CLI e documentação) concluído nesta atualização. M2-01B (comandos no workspace/SQLite local do owner) NOT_RUN; não há acesso ao workspace local nesta sessão. M2-01C (ranking temático por evidência) aguarda M2-01B.
- Comandos locais de baixo risco: `python scripts\\vbp.py research profiles`; `python scripts\\vbp.py trends status`; `python scripts\\vbp.py trends report --target-month 2027-01 --limit 10`; `python scripts\\vbp.py alerts list`; `python scripts\\vbp.py topics report --profile biblr-biblical --target-month 2027-01 --limit 10`. Não coletam rede nem chamam LLM. Registrar saídas, status e cobertura; `no_data` não é demanda zero.
- Governança central: [AVP #39](https://github.com/Mayerikson/ai-venture-powerhouse/pull/39) ainda aberta em Draft; ela registra a transição WIP=1 de ICS-AFFILIATE-001 para BIBLR-MVP2-MOTION-001. Não declarar merge. Enquanto não reconciliada, limitar atividade a documentação e inspeção estática, sem iniciar implementação paralela.
- Cenários: prova 10–20 s em 3–6 semanas (base); curta 60–120 s em 10–16 semanas; ciclo com crítica externa e métricas em 12–20 semanas; plataforma ampliada em 6–9 meses. Probabilidades são estimativas subjetivas registradas no plano, não garantias.
- Candidatos temáticos (não ranking de demanda): Rute e Noemi (piloto técnico), pirâmides do Egito (evergreen), origem do Carnaval (sazonal/cultural). São Sebastião/Rio permanece alternativa local. Nenhum tema foi selecionado sem evidência.
- Restrições: R$ 0 incremental; sem troca de provedor, ativação de API, geração externa, instalação de engines ou publicação. FFmpeg continua renderer padrão. HyperFrames, Blender, Rhubarb e Mira/D3.js são candidatos sob benchmark isolado e gate de direitos.
- Próximo passo: concluir M2-01B com os relatórios locais e M2-01C com evidências; depois M2-02 comparar engines. Não repetir auditorias do MVP 1.


## 19/12/2026 — M2-01 offline Trends observation bridge

- PR #172 merged at 427f1dfad4c3c80b522a6a29e5617ca5e54abbd5; CI pós-merge #2325 SUCCESS. WIP BIBLR-MVP2-MOTION-001 ACTIVE, IN-SCOPE.
- Shared CSV parser extracted, RSS/CSV local converter binds original payload hash, market, locale, capture timestamp, window and distinct series. Unknown coverage and censored indices cannot authorize ranking; no SQLite write, activation, cost or publication.
- PASS 21 focused tests, compileall and synthetic CLI smoke; full CI pending at preparation. Independent: false. Real source data NOT_RUN. See docs/TREND-OBSERVATION-BRIDGE.md and docs/checkpoints/CURRENT.md.
- Next action: obtain actual owner export/capture metadata and run local conversion/readiness; M2-01B remains blocked, no fabricated ranking. ICS paused, PIA frozen.


## 19/12/2026 — M2-01 offline Alerts observation bridge

- PR #173 merged at f50bd22cf17c8b40c657447e715f0b0194b2c957; post-merge CI #2329 SUCCESS ([run 50441821105](https://github.com/Mayerikson/Biblr/actions/runs/50441821105)). BIBLR-MVP2-MOTION-001 ACTIVE, IN-SCOPE.
- Local curated RSS/Atom converter and shared hardened XML parser; raw payload digest, feed-scoped series, title membership (not article count/demand), no URLs/keys/summaries in local observation output. DTD rejected at any offset/UTF encoding; over-limit feed rejected rather than silently truncated. Shared manifest encoder. No migration, network in converter, account access or cost.
- Focused 28/28 tests PASS, compileall PASS; full CI pending preparation. Independent review false. Public Trends RSS file inaccessible via web retrieval; real dataset absent, no data fabricated. Details: docs/ALERT-OBSERVATION-BRIDGE.md.
- Next action: obtain real owner-held Trends CSV or raw public RSS capture with original metadata; optional Alerts RSS/Atom file kept private. Run the existing offline adapters and governed readiness. M2-01B BLOCKED; M2-01C NOT_RUN. No other delivery.


## 19/12/2026 — M2-01 multi-source candidate catalog and Wikimedia bridge

- PR #174 merged at ffd4c937be7cde407eff09c670043e5d47127616; [post-merge CI #2333](https://github.com/Mayerikson/Biblr/actions/runs/50442304298) SUCCESS. Active BIBLR-MVP2-MOTION-001, IN-SCOPE. Owner reconfirmed multi-source intent (not Google-only).
- Example registry expanded to 10 UNVERIFIED source rows, YouTube isolated, non-market ZZ cannot be scoring eligible. Offline Wikimedia daily per-article user pageviews adapter binds raw JSON hash, edition, date window and counts; missing days distinct from zero, no geographic assumption. Locale is edition-language alias selector, not market. Naver parked pending Korean locale support. Research Store remains separate factual evidence.
- 35 focused synthetic tests PASS, compileall and catalog load PASS; full CI pending at preparation; independent review false. Public Wikimedia API raw payload attempt via web retrieval not accessible, no source payload captured, no external activation or cost. See docs/MULTI-SOURCE-CATALOG-WIKIMEDIA.md.
- Next action: obtain a raw official Wikimedia Pageviews response or Trends CSV with actual request/capture context; run offline readiness. M2-01B BLOCKED on evidence, no invented ranking. ICS paused, PIA frozen.


## 19/12/2026 — M2-01 GDELT media coverage bridge

- PR #175 merged at 27dc2c423c32cee55708dc9bf6e746af28b79ffd; [post-merge CI #2337](https://github.com/Mayerikson/Biblr/actions/runs/50442818147) SUCCESS. BIBLR-MVP2-MOTION-001 ACTIVE, IN-SCOPE.
- GDELT DOC 2.0 TimelineVolRaw local converter validates original official request context, fixed whole UTC dates, unsmoothed daily article counts, denominator, raw payload and request hashes. Two distinct metrics, non-market ZZ, unknown coverage and GDELT attribution, no score or factual verification. Catalog terms reference updated, classification UNVERIFIED.
- 42 focused synthetic tests PASS and compileall PASS; full CI pending preparation; independent review false. Attempted public GDELT raw response via web retrieval not accessible; actual response schema/availability NOT_HOMOLOGATED. No account, provider activation, deployment, cost or database write. See docs/GDELT-OBSERVATION-BRIDGE.md.
- Next action: obtain actual raw GDELT, Wikimedia or Trends response/export plus capture context, run converter and registry preflight locally; source review remains required. M2-01B BLOCKED, M2-01C NOT_RUN; no fabricated demand. ICS paused, PIA frozen.

## 14. M2-01B first actual Wikimedia response (2026-12-19)

- PR #176 MERGED at d59a023bf667eaa89c300be7c46c6a4271e8d7d7; [post-merge CI #2341](https://github.com/Mayerikson/Biblr/actions/runs/50443368924) SUCCESS. BIBLR-MVP2-MOTION-001 ACTIVE, IN-SCOPE.
- Actual Wikimedia public API HTTP 200 on 2026-12-19 08:15 BRT; original CC0 aggregate response and capture context retained. 7/7 daily observations, zero missing days; offline adapter PASS. Registry readiness BLOCKED: 7 blocked, 0 eligible, ZZ non-market, Rute alias unresolved, unknown coverage. No ranking, no score or source promotion. M2-01B partial technical evidence, production homologation BLOCKED; M2-01C NOT_RUN.
- 43/43 focused tests PASS (including real-byte regression); compileall PASS; full local suite NOT_RUN (partial checkout); PR CI pending; independent review false. Transversal audit AVP/ICS/PIA/Biblr complete for this slice. No new cost, provider activation, database modification, content production or publication.
- Next action: capture actual country-scoped Trends CSV/RSS with original provenance and coverage, run converter/readiness; source review still required. ICS paused, PIA frozen; MVP1/DSS001 preserved. Detailed record: [validation and audit](docs/WIKIMEDIA-REAL-SOURCE-VALIDATION-2026-12-19.md).


## 15. 2026-12-19 — BigQuery Sandbox read-only evaluation prepared

- PR #178 MERGED at `fae707da4f96f08eccfb9c10ca7d80b3c710bd2d`; branch `docs/bigquery-trends-sandbox-readonly-001`, tested head `d9eafcb8ba5b8ebf0fb34c6efe33be0ce32eebbf`; PR CI #2352 SUCCESS (1,018 tests + 26 subtests; Authority Worker and Charon Windows PASS); post-merge CI #2353 SUCCESS.
- Checkpoint reconciliation PR #179 MERGED at `760db4eca7b005128063e77063d8966ea1193a82`; PR CI #2357 SUCCESS (1,018 tests + 26 subtests; all three jobs PASS); post-merge CI #2358 SUCCESS.
- Baseline: main `b7b291cefae02b7b7dbd86a329bb1ce1f1e40c12`; PR #177 merged and push CI #2345 SUCCESS.
- Added the read-only BigQuery Sandbox runbook and SQL query pack under `docs/BIGQUERY-SANDBOX-READONLY-RUNBOOK.md` and `docs/sql/google-trends-br-*.sql`. Queries are partition-filtered, country-scoped to BR, SELECT-only and bounded; country-level rows are attempted first, with a region inventory and explicit region-code query fallback.
- Official Google documentation confirms the public international Top 25/Top 25 Rising dataset and a Sandbox path without billing account or credit card. The documented Sandbox limit is 1 TiB/month query processing; this runbook recommends a stricter 1 GB per-query guard and no storage/table writes.
- No live BigQuery session, query, data export, billing activation, credentials or cloud resource was accessed. Live schema, bytes processed and returned data are NOT_RUN.
- Fresh cross-audit: ICS Mercado Livre Trends code SHA `4076a1044e555706259d3317003d157f273d2497` remains provider-specific/auth-gated; PIA Opportunity Learning spec SHA `d09aad50e5fc128c3cb2f22fdd12604f003c3605` requires sanitized learning and no auto-promotion; AVP active-delivery SHA `ca0bd7b297af8ec60ae62503f6c5b59cf3e7758f` retains WIP=1 Biblr active / ICS paused / PIA frozen. No other repo written.
- M2-01B remains PARTIAL/BLOCKED; M2-01C NOT_RUN. No source promotion or ranking. No new dependencies, code, API client, recurring job, provider activation or cost.
- Next action: owner runs the SQL in Sandbox, exports the actual CSV privately, and provides the file plus exact capture metadata. Build the dedicated importer only after inspecting the live CSV schema.


## 16. 2026-12-19 — Source Ingestion Engine V1

- Baseline main `250d846719ce7e2a4428448b7326a64a920273cc`; PR #180 merged; post-merge CI #2362 SUCCESS.
- PR #181 introduces a provider-neutral read-only collector: Trends RSS, registered Alerts RSS/Atom, GDELT DOC JSON, Wikimedia Pageviews REST and GitHub REST repository search. It reuses existing collectors and SafeWebFetcher, and adds append-only source run/observation tables.
- New CLI: `python scripts/vbp.py sources collect --source <source-id> ... --confirm-network`; inspect `python scripts/vbp.py sources status`. Query/page bounds, strict JSON and source-specific metrics are documented in [Source Ingestion Engine V1](docs/SOURCE-INGESTION-ENGINE-V1.md).
- No live network collection was run by CI; tests use synthetic payloads and injected fetchers. The per-run network confirmation is mandatory. No cron, recurring workflow, OAuth, cloud storage, deployment or provider activation was enabled.
- All source rows remain UNVERIFIED/not_approved. GDELT and Wikimedia metrics are not audience demand; GitHub metrics are developer ecosystem signals; Google Trends traffic labels are not exact counts. No ranking.
- Cross-audit: ICS remains paused and its provider gates remain intact; PIA frozen; AVP decision boundary unchanged. No code/data copied across repositories.
- Exact-head CI and PR merge are pending. After merge: build canonical query planner, then design privacy-safe durable scheduling/storage before any recurring activation.


## 17. 2026-12-19 — Transversal audit correction for PR #181

- Confirmed the remembered ICS component is SIRO-001 (PR #194 merged 17/12), a documentation-only post-MVP source-intelligence architecture, not a deployed search engine.
- Audited ICS provider ports, authorization, Brazil-only Mercado Livre Trends adapter; Biblr Trends, Research Discovery, Research Store, Global Topic, SourceRegistry and canonical Observation; PIA frozen/read-only knowledge-reuse specification; AVP active-delivery and authorization controls.
- India was already in Biblr's original seven-market Trends RSS default. The first PR #181 draft narrowed it accidentally. The corrected branch reuses `trend_intelligence.DEFAULT_GEOS`, includes IN and JP, and extends intelligence query locales with `ja`.
- Removed GitHub repository search as irrelevant to Biblr editorial demand. Replaced the custom observation schema with canonical `Observation` fields and added registry metadata-readiness integration.
- Added India-specific BigQuery Sandbox Top/Rising and region-inventory SQL. No query, export or live API call was performed. Country-targeted web search is still blocked by current no-card/R$0 provider constraints; no provider is activated.
- No ICS, PIA or AVP repository was modified. AVP's machine-readable active-delivery YAML records Biblr WIP=1 active / ICS paused; its human-readable board remains stale from 12/15 and is recorded for a separate AVP documentation reconciliation.
- Initial PR #181 head `36ddf1dea3644f9aeda8736f3da9be69cd54c731` CI run #2365 failed at `git diff --check` due trailing whitespace in the new engine document; no test assertion failure was reported. Revised head `cabd0c8e898c444a0d2f4e13fa15df89a52f2f29` run #2366 also found trailing whitespace in the audit document. Both Markdown files have been cleaned; exact-head CI must be rerun before merge.
- Full findings and source references: [SOURCE-INGESTION-TRANSVERSAL-AUDIT-2026-12-19.md](docs/SOURCE-INGESTION-TRANSVERSAL-AUDIT-2026-12-19.md).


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

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE; baseline PR #181, `ab8e2ee29065674c04d331e3b1eb325f0e3ef480`, CI #2377 PASS. Benchmark documental: [matriz, gates e recorte](docs/M2-01B-FREE-SOURCE-BENCHMARK.md).
- Wikimedia Pageviews e GDELT DOC selecionados para avaliação técnica de atenção e cobertura. Cota operacional DOC não verificada; bloqueio de chamadas mantido. Sem CSV como dependência, ranking ou implantação. A prova proposta limita a rodada a 4 chamadas, sem retry e com reserva prévia; esses limites ainda não estão implementados nesta PR.
- Reuso: benchmark e orçamento do Biblr MVP 1, políticas SIRO/AVP e aprendizado sanitizado PIA. 60 testes offline e 26 subtestes PASS na base; nenhuma nova captura de dados, credencial, ativação ou gasto incremental.
- Próxima ação (Biblr): validar e registrar a cota operacional da segunda API gratuita antes da rodada na nuvem.

## 2026-12-20 — M2-01B: piloto Brasil executável offline

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE. Base da PR #182: 620c8fa9f9d78efbe905e91b3ff212eadac2c2b1, CI #2379 PASS. [Recorte, controles e uso da CLI](docs/M2-01B-FREE-SOURCE-BENCHMARK.md).
- Novo sources pilot-plan gera quatro pedidos determinísticos e hashes; replay em fixtures reutiliza os conversores, reserva antes de cada leitura e interrompe a fonte em erro. Não carrega configuração, não abre SQLite e não faz rede. É um teto de replay, não reserva durável no provedor.
- Verificado: suite Python 1.045 testes e 26 subtestes PASS; smoke pelo scripts/vbp.py com quatro fixtures, quatro tentativas offline e 0 chamadas de rede. git diff --check e compileall PASS. Independent: false. CI do novo commit pendente na preparação.
- Reuso da auditoria Biblr/ICS/PIA/AVP da #182: casos fixos, reserva antecipada, escopo limitado e trilha com dados sanitizados. Não há alteração transversal, custo, deploy, credencial, produção ou publicação. M2-01B segue parcial, M2-01C NOT_RUN.
- Próxima ação (Biblr): validar e registrar cota e termos da segunda API gratuita antes de habilitar uma rodada de rede.

## 2026-12-20 — M2-01B: trava persistente de cota, sem coleta

- [Checkpoint, evidência e retomada](docs/checkpoints/MVP2-RETOMADA-2026-12-20.md). Biblr MVP 2 ACTIVE; cota de uma rodada reservada no State antes do futuro transporte. Quatro tentativas totais, sem reset nem retry; tentativa pendente bloqueia novo despacho.
- Testes offline: 1.066 testes e 26 subtestes aprovados. Nenhuma API chamada; a integração HTTP permanece pendente. Próxima ação: acoplar a trava e verificar com transporte simulado.

## 2026-12-20 — M2-01B: integração simulada e decisão editorial aprovada

- Base PR #184, `40e47aeb96e9b5de8e436b77f82fabab68bc1ed5`, CI #2387 SUCCESS.
  Conectar reserva durável ao cliente em simulação: plano canônico, zero
  redirects, uma tentativa, validação de resposta e resultado de cota. Testes
  focalizados 56 PASS; suíte completa 1.075 testes + 26 subtestes PASS (pytest 9.2; um aviso de depreciação não bloqueante); compileall e diff PASS.
  Independent: false; CI novo head pendente. Sem coleta real, custo, deploy,
  credencial, homologação ou ranking.
- Owner aprovou descoberta automática + parecer/comparação de pauta própria,
  override humano registrado e experimento mínimo no MVP 2. Critérios no
  [roadmap editorial](docs/EDITORIAL-OPPORTUNITY-AND-EXPERIMENT-INTELLIGENCE-001.md);
  aprendizado avançado futuro. Nenhuma implementação editorial iniciada.
- [Registro da retomada](docs/checkpoints/MVP2-RETOMADA-2026-12-20.md).
  Biblr ACTIVE WIP=1; ICS pausado, PIA congelado; AVP read-only e
  next_action central defasada, sem mudança de foco.
- Próxima ação única: confirmar termos, disponibilidade, quota/cadência e custo
  zero de duas fontes aptas antes de avaliar coleta real. M2-01B parcial,
  M2-01C NOT_RUN; nenhum tema definitivo.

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

## 2026-12-21 — M2-01 confirmação da rodada RSS

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE; WIP=1, R$0. Baseline #196
  f2096d8cbc57d5778eed089c42718138229a9a89, CI push #2434 e PR #2435 PASS.
- Reuso de `source_ingestion._collect_trends` e do ledger existente: a
  projeção exige sucesso do país e ID exato da captura desta chamada, além
  do timestamp. Confirmação por leitura dos registros canônicos no mesmo
  país/dia/payload; duplicata no mesmo dia pode ter zero registros novos.
  Resultado agregado inclui contagens e status separados por país, sem
  termos, título, URL, conteúdo privado ou alegação de transporte atestado.
  Não promove captura antiga a sucesso novo. O histórico permanece intacto.
- 24 testes market e 13 country PASS via unittest; pytest completo local
  NOT_RUN (não instalado), CI do novo head pendente. Independent: false.
  Nenhuma coleta real, publicação, custo ou alteração da sequência.
- Auditoria transversal #197/#198 e AVP #41/#42 permanece válida; ICS
  pausado, PIA congelado. Rollback por revert deste delta, sem migração.
  M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN. Próxima ação única: executar a
  rodada BR/US já autorizada em runtime permitido com State privado
  persistente e verificar o resumo emitido pela coleta.

## 2026-12-21 — M2-01 descrição histórica de interesse relativo

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE; WIP=1, R$0. Baseline #196
  8e9d9ec625bcf6a61cb5383e9aa050e9b8b32f31, CI #2436/#2437 PASS.
- Reuso de `opportunity_evidence._series` e `trend_observations.convert`.
  Duas janelas consecutivas de períodos completos de uma única série
  comparável: 14+14 dias, 4+4 semanas, 6+6 meses. Mínimo, mediana,
  máximo, contagem no máximo, índices zero/positivo, diferença pico-mediana
  e mudança de mediana; idade do fim da série explícita. Limiar de
  comprimento descritivo, não regra calibrada de demanda ou sazonalidade.
  Lacunas/censura/série curta não geram comparação. Atenção de edição
  não é interesse de busca. Mesmo cartão para descoberta ou tema livre.
- 27 testes market + 13 country PASS via unittest, 3 regressões adicionais
  usando CSV sintético convertido. Full local pytest NOT_RUN (ausente),
  hosted CI pendente, independent false. Sem nova coleta, provedor,
  dependência, migração, ranking, tema comercial ou dado operacional
  privado incluído. Auditoria #197/#198 e AVP #41/#42 preservada.
- Próxima ação: validar uma série histórica comparável autorizada no
  conversor existente e nos cartões offline; não concluir demanda
  consistente ou escolher tema sem evidência apropriada.

## 2026-12-21 — M2-01 múltiplas exportações históricas independentes

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1, R$0. Baseline #196
  8ae44e29632301bb1d86d37275ce437714863d10, CI #2438/#2439 PASS.
- `--observations` repetível em market/country opportunities; quatro
  bundles no máximo, 500 linhas totais, hash e proveniência por bundle
  e série. Rejeitar arquivo duplicado ou identidade de exportação repetida,
  sem colar séries entre bundles; ordenação determinística e compatibilidade
  com arquivo único. Nenhum coletor/registro paralelo.
- Benchmark documental oficial: API Trends alpha depende de acesso,
  condições/custo não comprovados; exportação CSV é fallback de validação,
  não automação; BigQuery top/rising não fornece série completa arbitrária.
  30 market + 14 country + 7 trend-observations unittest PASS; compileall
  e diff check PASS; pytest local NOT_RUN, CI pendente, independent false.
- Auditoria #197/#198 e AVP #41/#42 preservada, ICS/PIA sem ativação.
  Nenhum dado privado, nova consulta, conta, dependência, custo, ranking ou
  tema escolhido. Próxima ação: validar entrada histórica por país
  permitida em bundles independentes no relatório offline.

## 2026-12-21 — M2-01 conferência de contexto de CSV histórico

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1, R$0; baseline PR #196
  285b560562633ef6b25260b1ddfe5c5b68d9606d, CI #2440/#2441 SUCCESS.
- `trend_observations --export-context` opcional reutiliza CSV parser,
  validação JSON e schema v1. Confere hash, mercado explícito no cabeçalho,
  consulta única, série diária completa, janela/horário, categorias e
  configurações suportadas declaradas; rejeita lacunas/duplicatas/ausências.
  Censura não vira zero. Auditoria associa hashes do contexto, CSV e
  bundle, inclusive no Windows. Não comprova origem/configurações do site;
  contexto e relatório ficam privados. Legacy CSV/RSS continuam aceitos.
- 14 trend-observations + 30 market + 14 country unittest PASS (7 regressões
  sintéticas novas), compileall/diff check PASS; pytest local NOT_RUN
  (ausente), CI novo head pendente, independent false. Sem provedor,
  dependência, custo, rede, alteração de banco ou score. Revert para rollback.
- Auditoria #197/#198 e AVP #41/#42 reutilizada, YAML/board/policy AVP
  relidos; WIP inalterado, ICS pausado, PIA congelado. Próxima ação:
  validar exportação histórica autêntica permitida com declaração original,
  converter offline e revisar cartões privados; M2-01C NOT_RUN.

## 2026-12-21 — M2-01 estimativas mensais publicadas, experimento isolado

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE; WIP=1; R$0. Baseline PR #196
  990d205de1cd5312c947b3ad22876e4d5c493245, CI #2442/#2443 SUCCESS.
- Benchmark documental: acervo Google Trends curado não equivale a série
  arbitrária; Cleanor Labs Search Index publica estimativas mensais de
  vocabulário fixo, com configuração de idioma inglês, licença declarada
  e proveniência não atestada. Ver referências e limites em
  COUNTRY-OPPORTUNITY-BRIEFS.md. Fonte candidata não homologada.
- Adaptador experimental puramente offline, reutiliza JSON/bundle v1,
  registry e briefing. Exige hash, país BR/US e geo-ID, consulta exata,
  12 meses completos, configurações conhecidas e cobertura desconhecida.
  Perfil separado 6+6 meses para estimativas, sem confundir índice
  relativo, bibliografia, demanda real ou mercado de audiência.
- 6 novos testes sintéticos PASS; 30 market, 14 country e 14 Trends PASS;
  compileall/diff PASS. Full pytest local NOT_RUN; CI novo head pendente;
  independent false. Nenhuma ativação de provedor, custo, dependência,
  publicação de evidência operacional ou migração. Rollback por revert.
- Auditoria #197/#198 e AVP #41/#42 reutilizada; controle AVP relido,
  WIP inalterado. Próxima ação: avaliar direitos/proveniência e escopo
  de fonte histórica sustentada para consultas arbitrárias antes de
  homologar ou recomendar; M2-01C NOT_RUN.

## 2026-12-21 — M2-01 revisão histórica de tema livre

- BIBLR-MVP2-MOTION-001 ACTIVE / IN-SCOPE, WIP=1, R$0. Base #196
  24e13cf41c619b6459a8d6cabd653ee27aceb902; CI #2444/#2445 PASS.
- O cartão de proposta nova/ambígua nos relatórios market e country
  apresenta `historical_exact_query_review_series` separado da evidência
  canônica: consulta literal, locale exato, mercados selecionados e
  semântica nacional reconhecida. Excluídas capturas futuras; sem
  tradução, fusão de séries ou associação de bibliografia. Nenhuma
  promoção de identidade, demanda, metadados elegíveis, score ou ranking.
- 32 market + 15 country + 6 published + 14 Trends unittest PASS
  (3 regressões sintéticas novas); compileall/diff PASS. Full pytest
  local NOT_RUN (ausente); CI novo head pendente; independent false.
- Documentação oficial: API Trends alfa adequada em princípio para
  histórico arbitrário; acesso/limites/custo/termos não verificados.
  BigQuery top/rising e DMA dos EUA é descoberta complementar, não
  histórico nacional arbitrário; reusar runbook existente, sem adaptador
  duplicado. Publicações estáticas de vocabulário fixo não adotadas.
- Auditorias #197/#198 e AVP #41/#42 reaproveitadas; AVP relido, ICS
  pausado, PIA congelado. Sem nova coleta, provedor, custo, publicação,
  dependência ou mudança de escopo. Rollback por revert.
- Próxima ação única: verificar acesso e condições aplicáveis de custo
  zero da API oficial Trends alfa antes de coleta/adaptador real.
  M2-01B PARTIAL/BLOCKED; M2-01C NOT_RUN; nenhuma escolha comercial.


## 2026-12-23 - MVP2 native hybrid pilot

Implemented roadmap 09.06 initial integration. Local hybrid render PASS; 58 targeted tests passed after final fixes. Full suite before final fixes: 1858 tests and 183 subtests passed. Final CI pending. See docs/checkpoints/MVP2-NATIVE-PILOT-INTEGRATION-2026-12-23.md. Next: approved route-to-asset binding (09.05).

- 2026-12-23: Native route binding locally verified; 25 new tests and 89 targeted tests passed. Renderer enforcement remains pending. See docs/checkpoints/MVP2-APPROVED-ROUTE-BINDING-2026-12-23.md.
### 2026-12-23 — MVP2: integração experimental audiovisual Windows–Colab

Executor reutilizável LTX T2V implementado com workers T5 e LTX isolados, cache persistente, controle de duplicidade, validação técnica e pacote de retorno.

Evidências: 61 testes direcionados aprovados, execução integrada PR337-T2V-003 com código de saída zero, LOCAL_TECHNICAL_PASS no Windows e SHA-256 idêntico ao resultado manual PR337-T2V-002.

Checkpoint: docs/checkpoints/MVP2-COLAB-AUDIOVISUAL-EXECUTION-2026-12-23.md.

Próxima ação: concluir regressão completa e CI, encerrar a integração experimental T2V e avançar para LTX I2V.

Homologação artística, direitos comerciais, recuperação em ambiente novo e autorização de produção permanecem pendentes.