# MVP2 — Auditoria-mestra e plano de entrega

Data: 2026-12-22. Baseline observada: edf1749e1f5b9d6c7024c175681fbf090cf76d9e (PR #222 MERGED).
Status: PROPOSTA documental, auditoria PARCIAL; não equivale a homologação ou autorização de publicação.
Entrega ativa BIBLR-MVP2-MOTION-001; WIP=1; ICS pausado; PIA congelado; custo externo incremental R$0.
Biblr MVP1 e MVP2 são gerações do mesmo repositório. MVP1 preservado; DSS001 integral fora do caminho crítico. Tema comercial indefinido.

## Objetivo e definição de pronto

Motor audiovisual modular, adaptativo e multi-editorial: ideia do owner ou oportunidade editorial -> pesquisa -> roteiro -> storyboard -> identidade visual -> seleção de técnicas/modelos -> produção híbrida -> áudio/montagem -> revisão humana -> plano de publicação e aprendizado.
Piloto original 60–120s, dois personagens, pelo menos três planos, atuação perceptível, diálogo, continuidade, voz natural, sincronismo, direitos e qualidade artística aprovados. Não exigir todos os estilos, todos os provedores ou lip sync quando a cena não o requer; quando diálogo visível exigir, validar sincronismo labial. Publicação real depende de autorização específica; dry-run e replay de aprendizado com dados identificados como sintéticos não comprovam publicação/analytics reais. M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN: não declarar encerramento integral sem resolver gates canônicos ou decisão explícita de escopo do owner.

## Passado e presente

- MVP1: prova ilustrada, Research/Trends/Alerts/Topics, roteiro, storyboard, Visual Bible, voz, FFmpeg, estado/cache, orçamento, observabilidade, gates. PR #165 preserva legado; não completar DSS001.
- #196: consolidação de #181–196; dados reais e ranking não homologados.
- #197–200: conhecimento cinematográfico, editorial, áudio e visual; ideias não equivalem a implementação.
- #213–215: benchmark de modelos, qualidade e viabilidade; sem autorização automática de dispatch.
- #216: piloto técnico ~102s Full HD; não artístico.
- #217–222: renderer, continuidade declarada, câmera suave, parallax, motion, rigging e multi-rig. #222: 123 testes locais PASS; CI inicial 9/9 PASS; 100 frames Full HD em 6.872s; piloto sintético 300 frames em 36.412s, 12.024s final, áudio silencioso, gestos manuais. Merge confirmado por log do owner. CI final do SHA exato não consultado nesta auditoria.
- Voz Microsoft Maria rejeitada pelo owner; Charon preservado, direitos e homologação operacional pendentes.

## Matriz de reutilização (baseline documental, não inspeção integral de código)

| ID | Capacidade | Fonte existente | Decisão / lacuna |
|---|---|---|---|
| R01 | Pesquisa e oportunidade | research_store, trend_intelligence, alert_intelligence, global_topic_intelligence, editorial_opportunity; #93–98, #196, #208–212 | Evoluir; fontes reais, dois modos de entrada, cobertura e concorrência |
| R02 | Narrativa e direção | storyboard.py, prompts/storyboard.md, #198/#218 | Evoluir; intenção independente de renderer, não novo storyboard |
| R03 | Identidade visual | visual_bible.py, asset_registry.py, #197/#200/#217 | Evoluir; character sheet, referências autorizadas, inspeção real |
| R04 | Assets e movimento | character_motion.py, character_rigging.py, layered_motion.py, #219–222 | Preservar; preparar assets reais, máscaras/pivôs/oclusão; não confundir sprite com 3D |
| R05 | Roteamento | multimodal/registry.py, renderers/registry.py, #213–217 | Evoluir; qualidade/custo/latência/licença por cena, fallback |
| R06 | Composição | media.py, renderers/ffmpeg.py | Preservar; adaptadores opcionais sob contrato |
| R07 | Áudio | voices.py, voice_benchmark.py, tts_providers.py, media.py, #199 | Evoluir; voz autorizada, A/B, mastering, diálogo/sync |
| R08 | Governança | state.py, budget.py, obs.py, approval.py, action_authorization.py | Preservar; sem serviços paralelos, gates e cache |
| R09 | Publicação/aprendizado | pipeline MVP1, AVP/PIA | Reutilizar metodologia; dry-run, evidência real só autorizada |
| R10 | Ideias e portfólio | AVP #41/#42, ICS, PIA, Digisystem, Fitness Manager | Reutilizar padrões; compatibilidade/licença de código ainda NOT_RUN |
| R11 | Referências externas | Sandeco/Antares, templates, Blender, HyperFrames, Rhubarb, image-to-video | Candidatos; sem instalação/adoção automática; comparar somente lacunas críticas |

Fontes canônicas: MVP1-CLOSURE-MVP2-PLAN.md, BIBLR-MOTION-PRODUCTION-CATALOG.md, DEVELOPMENT-CYCLE.md, BIBLR-PERENNIAL-ADAPTIVE-ENTERPRISE.md, checkpoints/CURRENT.md, checkpoints/MVP2-TRANSVERSAL-REUSE-AUDIT.md, checkpoints/MVP2-CINEMATIC-KNOWLEDGE-2026-12-20.md, checkpoints/MVP2-EDITORIAL-INTELLIGENCE-2026-12-21.md, checkpoints/MVP2-MULTI-CHARACTER-ACTING.md. AVP PRs https://github.com/Mayerikson/ai-venture-powerhouse/pull/41 e /42. Checkpoints anteriores indexam ideias B01– etc., D01–32/M01–18; preservar IDs e fontes, não duplicar catálogo. Não publicar materiais privados ou protegidos.

## Arquitetura proposta

AVP como memória/governança, sem dependência runtime. Biblr único pipeline: Research/Opportunity -> roteiro/Storyboard -> Visual Bible/Asset Registry -> seletor multimodal e renderer registry -> FFmpeg/2D/2.5D/adaptadores qualificados -> Voice Lab/mastering -> QA -> publicação autorizada. Atuação como intenção narrativa independente da técnica. Budget/Observer/State/Approval transversais. Blender/IA generativa opcionais; não criar novo orquestrador, banco, registry ou agente sem lacuna comprovada. ICS/PIA não reativados.

## Roadmap proposto — caminho crítico, 30 dias corridos

| Marco | Janela | Esforço h | Reuso | Aceite |
|---|---|---:|---|---|
| A0 | 22–24 dez | 5–8 | R01–11 | Inventário MVP1/histórico, AVP e PRs, matriz com fonte/SHA e lacunas; reconciliar #202/#206 e gates |
| A1 | 25–28 dez | 8–12 | R02–04 | Dois personagens originais com sheets, assets autorizados e consistência em 3 planos |
| A2 | 29 dez–2 jan | 10–16 | R04–06/R11 | Benchmark mesma cena 10–20s; baseline 2D/2.5D e candidatos viáveis; registrar custo, tempo, qualidade, direitos, bloqueios |
| A3 | 3–6 jan | 8–14 | R02/R05 | Seletor por cena e atuação independente de renderer; fallback determinístico, sem dispatch não autorizado |
| A4 | 7–11 jan | 10–16 | R07 | Voz natural autorizada, A/B, mastering, diálogo e sincronismo conforme cena |
| A5 | 12–16 jan | 12–20 | R01–09 | Piloto 60–120s, dois personagens, 3+ planos, áudio, continuidade e QA; reexecução e hashes |
| A6 | 17–21 jan | 7–14 | R08–09 | Correções, regressão/CI, avaliação humana, runbook, dry-run publicação e aprendizado, reconciliação M2-01 e aceite final |

Total estimado 60–100 horas efetivas (soma 60–100). Meta 21/01/2027; acelerado 05/01, contingência 05/02. Estimativa não medida; depende de disponibilidade ~14–24h/semana, assets, hardware, fontes, direitos e revisão. Não prometer prazo se gates bloqueados. Não expandir escopo para todos os candidatos; experimentos timeboxed, fallback ou BLOCKED. Não inferir 90% global; maturidade do motor não é prontidão do produto.

## Processo permanente

Consultar este mapa e catálogos existentes antes de cada PR. Registrar apenas delta: ID de reuso, fonte/commit/linha, lacuna, decisão reuse/evoluir/adiar/rejeitar, licença, custo, teste/aceite, rollback, próxima ação. Auditoria proporcional ao risco conforme DEVELOPMENT-CYCLE, sem repetir inventário fechado. WIP=1. Atualizar CURRENT/HANDOFF/CHANGELOG e ADR quando aplicável. Não apagar histórico. CI verde não substitui avaliação artística.

## Estado desta auditoria

PASS: leitura documental de baseline, AGENTS, CURRENT, HANDOFF (trecho), DECISIONS (trecho), plano MVP1/MVP2 (trecho), DEVELOPMENT-CYCLE, checkpoints de reuso, cinematográfico/editorial e multi-rig (consultas desta sessão e anterior).
NOT_RUN: leitura integral de todos os commits/branches MVP1, todos os lotes de ideias AVP, código dos demais repos, materiais externos completos, licenças, inspeção visual, testes novos, revisão independente. independent: false.
Próxima ação única: completar A0 com inventário histórico e conciliação das ideias por ID, sem reabrir DSS001. Depois A1. Este documento é proposta de execução, não substitui gates ou plano canônico até revisão/merge.

## A0 — delta de retomada 22/12/2026

PR #223 MERGED em 69ea0239f58ed1f6c60d487411beea6ebf53e0e0, head 72243ddd. O commit de pausa 80ce94a4 não consta no documento main consultado; recuperar suas decisões aqui: piloto 60–120s não limita duração do produto; ensaio 5–10min proposto, impacto no prazo pendente; música, anime original e dublagem especializada pós-MVP2, direitos obrigatórios. Documentário longo não homologado. Sem reabrir DSS001.

### Evidências reconciliadas

PRs Biblr #165, #196–200, #222 e #223 MERGED, consultadas diretamente. #202 OPEN head c55e5d504e46: coleta privada, execução remota e quota NOT_RUN; reutilizar branch existente, não ativar serviço. #206 OPEN head 322c57b456f9: roadmap editorial documental; comparar com #208–212 e plano vigente antes de integrar, não duplicar. M2-01B PARTIAL/BLOCKED e M2-01C NOT_RUN preservados.

AVP #27–32, #41–42 MERGED. Registro central portfolio/FUTURE-IDEA-REGISTER.md blob 92937d2b40bd225c80c866e583b202123b3f5bb0. Matrizes consultadas por IDs (não reavaliação integral de justificativas):
- Fifth Batch blob 016e812c05aa87abf5ca05bab014f7c134812326: I01–30; I07–09/I17/I21/I23 -> R05/R07/R08; I11/I24 não adotar.
- Sixth Batch blob 7fc33e5410798ebe2076850aec34d0d6abc5a58b: N01–19; N01–02/AVP-21–22 -> A0/A6; N07–11 -> A1/A3; N12–14/N19 -> A2/A4; N16 futuro.
- Seventh Batch blob cf886359a4bcf8931ebe46a7000575868f1285d5: S01–20; S02–06/S12/AVP-29–33 -> A2/A3; S14–15 -> A4/A2; S09/S11/AVP-35–36 -> A6.
- Eighth Batch blob ccbe752268a4969b0517a4caca7ac3e1d4836786: E01–27; AVP-37–40 -> A0/A6; AVP-41–44 -> R01/R05/R08; AVP-47 -> foco; E14 Sandeco referência; E23 mangá licenciado futuro.
- Compatibility 20/12 blob e5b244b18541f2fa015fdb67d74cde28f2fc3fba: A01–14/B01–17/C01–11; B02–05 -> A1; B06/B08–10 -> A2; B07/B14 -> A3; B11 -> A4; B01 -> A5; B17 ranking anime com músicas de terceiros rejeitado.
- Compatibility 21/12 blob 9e00eba16c804de680c02dadefb7e9d0e54cca66: D01–32/M01–18; D03/D07–09 -> A3; D04–05/D20–21 -> R01/R02; D11/D13–15 -> A6; demais consultar matriz original quando pertinente.
- Biblr catálogo motion blob f7d2be42e798a86ff0f4e94efdc44492bce1c390: Antares e templates já indexados; não reinstalar/reimportar. #199 áudio blob a1930fb3ffc33c158116283ae4d353d8e9f972c6: E09/E11 direção musical como referência para trilha; E12/E13 -> A4; E21/E22 -> A1; CompilaTube apenas referência FFmpeg; cortes e upscale posteriores.
- Auditoria de branches histórica blob d44506f8b1ddaa223d98845cd621586b1bf93302 (07/12): não presumir atual; preservar branches, não mesclar automaticamente.

### Prazo e governança

AVP portfolio/active-delivery.yml blob ca0bd7b297af8ec60ae62503f6c5b59cf3e7758f confirma WIP=1, objetivo piloto original 60–120s, janela de referência 7h/semana, sem prazo total comprometido. Meta 21/01 exige 14–24h/semana; a 7h/semana, 60–100h equivalem a ~9–15 semanas efetivas, sem contar bloqueios. Não alterar AVP unilateralmente nem declarar compromisso de prazo.

### Estado A0

PASS documental: reconciliação PRs, lotes AVP selecionados, catálogo motion, divergência de prazo e recuperação de decisões da pausa. PARCIAL: inventário integral histórico MVP1, leitura dos demais lotes e justificativas individuais, inspeção código/licenças dos outros repos, verificação CI exato. Sem novos testes ou revisão independente. Próxima ação: fechar lacunas de inventário relevantes ao caminho crítico (R03/R04 primeiro), consultar código atual e evidências de outros repos; somente então fechar A0 e iniciar A1. Nenhum novo runtime, custo ou publicação.

## A0 — inspeção técnica complementar

Main consultada: inventário de funções e trechos dos nove módulos abaixo (não revisão linha a linha de todo o repo).
| Módulo vbp | Blob SHA | Decisão e lacuna |
|---|---|---|
| visual_bible.py | f96642507389ae84a5303fab99752e52627dc7ff | Reusar schema versionado, proveniência, referências e checks; adicionar vínculo estável de personagem e ficha, sem segundo registro de direitos; avaliação visual humana permanece necessária |
| asset_registry.py | db61fdd972f4034d3ca540a321894ecca470a72d | Reusar hashes, origem, licença; validar cobertura de assets efetivamente renderizados, rejeitar status desconhecido e testar registros malformados (validate_registry não verifica explicitamente enum completo de rights_status) |
| character_motion.py | 86ae2de69d0a3d95488f3cba8cd27a62f9b1afb4 | Preservar PNG RGBA, limites, hashes, cache e encoder; 2GiB raw por cena limita FullHD25fps a 258 frames (~10.32s); dividir planos, não remover proteção |
| character_rigging.py | 9c656d6327348e423bc1786d49ab83651b2f3c1d | Preservar pivôs, hierarquia, até dois atores e 16 partes por ator; adaptar fichas para contrato existente; não criar rig paralelo |
| storyboard.py | 2c94fabe962aef6f5fe2d8246835dbee92e42d6d | Reusar characters_in, image_prompt, direct_storyboard; ligar IDs e intenção à ficha, sem presumir atuação automática |
| pipeline.py | da9c8bcfe0b4273a68e335b0516d1ebc3336b3a1 | Preservar estágios e gates; integração A1–A5 |
| media.py | 9407fdf333a879be5f0095c006cd311f5475a74e | Preservar composição por cena e concatenação; benchmark escalabilidade e áudio |
| approval.py | 5348c9912956b5105c850ab101e379a1b2e84e03 | Aprovação editorial não substitui aceite de assets/render final; testar invalidação de evidências quando mídia muda |
| publish.py | 96c3162b8c0b57c38f06d05883e61a738e72a054 | Preservar dry-run e autorização; não publicar |

### Reuso transversal complementar
READMEs consultados: Digisystem (preflight, estados de publicação incerta, hash e idempotência), Fitness Manager (blob 571367556c161ac503d4568abccb1d5f78da1974: parser determinístico, confirmação, SQLite, transcrição opcional), ICS (db4c3dc3208130fc317277a8edd9bf4b84b07fa7: briefing, sinais e claims, draft-only), PIA (c3e2760041f90fa387825eea5bdebd5df51e36a7: mandato fiscal, aprendizado sanitizado, congelado). Reusar padrões, não importar runtime; inspeção de código/licenças externos ainda NOT_RUN.
AVP primeiros três lotes consultados: blobs 655dbfec605251f7cc2b13254c2b993a1d691bb4, e820e54c306ba4165959ed290f906e8b1dbbfd80, 2599b72140fc8bc8bcd74163eb3598b6b63b3242. Reusar custo por aceite, proveniência, avaliação e segurança; WhisperX somente se alinhamento for gargalo A4; Docling/GROBID somente se extração for gargalo R01; não criar Dify/Activepieces/novo runtime, ledger ou wiki paralelos. Source Integrity Sentinel e Creator Rights Ledger: aproveitar Research Store e Asset Registry.
### Bloqueio de sequência
Plano canônico MVP1-CLOSURE-MVP2-PLAN.md blob 6097abd34612ced9c617339364ed3ec7d56f79b1 contém regra explícita de não iniciar M2-02 antes de aceite M2-01. Roadmap A0–A6 não revoga essa regra. M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN. Reconciliar evidências e autoridade antes de avançar A1; não executar coleta live sem runtime e autorização aplicáveis.
### Critérios A1 propostos (não implementação)
Dois personagens originais, IDs estáveis, versão e referência com hash/direitos, vistas frontal/perfil/3/4 quando necessárias, figurino e atributos consistentes, vínculo com storyboard e assets existentes; revisão humana em três planos; testes negativos de ID duplicado, referência ausente, hash alterado, direitos inválidos e compatibilidade legado. Não exigir segmentação automática nem novo gerador.
### Estado
A0 PARCIAL: inspeção focal e comparação documental realizadas; histórico integral MVP1 (busca de commits retornou apenas um resultado), demais lotes não indexados, código/licenças transversais, CI/revisão independente e reconciliação do gate ainda pendentes. Não declarar A0 concluída. Nenhuma alteração runtime, execução de testes, custo ou publicação. Próxima ação única: reconciliar gate e fechar inventário crítico com evidência, na PR #224.

## Handoff operacional — consolidação 22/12

Comparação direta baseline MVP1 5f4f40248046c843a30945358aee581972ed82c2 (#165) versus main: visual_bible, asset_registry, approval e pyproject idênticos por blob; storyboard 048e9ac -> 2c94fab; media 712624c -> 9407fdf; rigging atual 9c656d6, baseline não verificada. Preservar dependências atuais; nenhum pacote novo necessário para desenhar A1. CI pull_request do head anterior #224 490d8498 SUCCESS; novo head exige CI próprio. AVP active-delivery confirma WIP=1, #165/#166/AVP#39 merged, 7h/semana, gate editorial/direitos e autorização de merge condicionada.

### Rota operacional única
1. A0: concluir revisão focal e reconciliar M2-01. Não repetir auditorias encerradas; histórico exaustivo não comprovado. Comparação integral externa e licenças ficam condicionadas a importação concreta; não importar código sem verificar.
2. M2-01B: recuperar evidências BR/US existentes, completar somente mercado faltante no runtime autorizado, sem retry cego; M2-01C: shortlist sustentada ou decisão explícita de separar homologação técnica neutra de homologação editorial. Não assumir essa decisão.
3. A1: estender Visual Bible e Asset Registry, IDs estáveis e referências autorizadas; dois personagens e três planos, testes de integridade.
4. A2: reutilizar motion/rigging e renderer registry, benchmark comparável; manter limites por cena.
5. A3: direção e seleção por cena, fallback e orçamento.
6. A4: voz autorizada, A/B, mastering e sincronismo.
7. A5: piloto original 60–120s; ensaio 5–10min proposto, não requisito aprovado.
8. A6: revisão artística, regressão, CI, runbook, dry-run e aceite; publicação real separadamente autorizada.

Owner: nenhuma ação CMD para revisão documental; somente quando execução local ou revisão perceptiva exigir. Decisão reservada se gate editorial não puder ser resolvido: aprovar ou não separação entre piloto técnico neutro e entrega editorial. Não iniciar A1 enquanto conflito de gate permanecer. Meta 21/01 condicional; a 7h/semana ~9–15 semanas de esforço. A0 ainda PARCIAL, sem revisão independente, sem novos testes locais, sem declaração de auditoria exaustiva. Este handoff é consolidado, não certificado de conclusão.

## Disposição final das pendências documentais — 22/12/2026

CI #2619 SUCCESS no head d9bc766caafe1b44d5f88c7167e396b3520d259a (corrigido whitespace linha 122; CI #2617 falhou antes do pytest). Novo head exige CI próprio.
- #202 OPEN: preservar implementação privada e piloto BR/US; não mesclar nem ativar infraestrutura nesta PR. Qualificação do canal privado, execução remota e quota real pendentes.
- #206 OPEN: preservar §12 proposto; #208–212 MERGED cobrem classificação temporal, histórico, integração operacional, evidência competitiva e contratos de experimentos. Não duplicar implementação. Comparar diff documental antes de decidir destino de #206; não fechar automaticamente.
- Adventures/Randy: busca GitHub por ambos retornou zero resultados; isso não prova inexistência. Referências não recuperadas, registrar como lacuna não crítica para desenho A1; não inventar conteúdo. Reavaliar somente se fonte aparecer ou requisito depender delas.
- Código/licenças de terceiros: não importar nesta entrega. Qualificar por candidato no ponto de adoção; padrões abstratos já mapeados. Histórico integral e revisão independente não realizados.
- Gate M2-01: continua bloqueado; aprovação geral de continuidade não equivale a revogação explícita do gate. Próxima ação operacional: recuperar evidência BR/US e verificar runtime autorizado; se indisponível, solicitar decisão específica sobre piloto técnico neutro separado da homologação editorial. Sem produção live.
A0: documentação consolidada para revisão, não auditoria exaustiva certificada. PR documental pode ser avaliada independentemente da homologação do produto, preservando bloqueios. Não declarar A0 integral PASS nem iniciar A1 contra gate vigente.

## 2026-12-22 — A0 encerramento operacional / A1 liberação técnica

Decisão explícita do owner em 22/12/2026: separar homologação técnica neutra da editorial, encerrar A0 operacionalmente e iniciar A1 sem tema comercial. A regra anterior M2-01 antes de M2-02 permanece para seleção editorial/comercial, mas não bloqueia A1–A5 técnicos neutros. M2-01B PARTIAL/BLOCKED e M2-01C NOT_RUN permanecem requisitos de homologação final; publicação real exige autorização separada. WIP=1, R$0, MVP1 congelado. A0 encerrada no escopo focal, não auditoria exaustiva ou independente; Adventures/Randy não recuperados, licenças externas condicionadas à adoção. Nenhuma nova auditoria geral sem mudança material.

PR #224 MERGED e13f6d56, CI #2621 PASS. Próxima entrega A1: reutilizar Visual Bible, Asset Registry, storyboard e rigging; dois personagens originais, IDs estáveis, fichas versionadas, referências com hash/direitos, três planos, revisão humana e testes negativos de duplicidade, referência ausente, hash alterado, direitos inválidos e legado. Sem novo banco, gerador ou dependência. Implementação A1 ainda NOT_RUN; aguardar integração desta decisão.

## A1 — sequência original recuperada e explicitada (22/12/2026)

Fonte: conversa original recuperada pelo owner, roadmap Sandeco/Antares aprovado. Bonecos são protótipos de engenharia, não identidade do produto. A1.1 Character Bible: identidade independente de técnica, dois personagens originais, IDs estáveis, atributos e figurino versionados. A1.2 Character Sheet: referências consistentes de rosto/corpo, vistas e expressões, hashes e direitos, três planos com revisão humana. A1.3 Engenharia automatizada de assets: avaliar e implementar preparação de imagens geradas por IA para técnicas aplicáveis (máscaras, transparência, segmentação, profundidade, reconstrução de áreas ocultas, pivôs e articulações); reutilizar registry e rigging, não exigir rigging para vídeo generativo. Validar integridade, compatibilidade, qualidade visual e custo zero; automação ainda NOT_RUN. Não prometer segmentação universal; registrar limites e fallback manual. A2 compara 2D/2.5D/3D/image-to-video e IA generativa elegível; A3 seletor por cena e Acting Director independente da técnica; A4 voz, expressões e sincronização labial quando aplicável; A5 piloto 60–120s; A6 homologação. Sem nova auditoria geral. Próxima ação após merge: implementar A1.1, não apenas documentar. Tema e estilo comerciais indefinidos.
