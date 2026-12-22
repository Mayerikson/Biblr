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

## Checkpoint de pausa — 22/12/2026

Owner encerra a sessão para descanso; retomar em 23/12, mediante retorno. PR #222 merged edf1749; PR #223 draft, auditoria parcial, sem novos testes. Próxima ação única A0: inventário histórico MVP1 no mesmo repo, ideias AVP e referências já registradas; reconciliar #202/#206, fontes e gates. Não repetir auditorias fechadas. Depois A1–A6 conforme tabela. O piloto de 60–120s é teste de qualidade, não limite do produto. Proposta adicional: ensaio de escalabilidade 5–10min, medir continuidade, cache, tempo, armazenamento e sincronismo; impacto no prazo a estimar antes de incorporar ao aceite. Documentários 20–60min são objetivo de evolução, não capacidade cinematográfica já homologada. Música, anime original e dublagem especializada ficam no backlog pós-MVP2, sujeitos a direitos e viabilidade; localizar registros anteriores no AVP, sem ampliar escopo. Meta 21/01/2027 permanece estimativa condicionada. Nenhum trabalho em background durante a pausa.
