# Checkpoint complementar — inteligência editorial competitiva e referências cinematográficas, MVP 2

**Data:** 21/12/2026 BRT. **Estado:** DOCUMENTED / CAPTURED — handoff de auditoria, não checkpoint operacional. **Classificação:** CAPTURE-ONLY, expressamente autorizado pelo Founder em apoio à única entrega BIBLR-MVP2-MOTION-001 (ACTIVE, WIP=1). **Main Biblr observada:** `4567ec44a7f63671c7bb653eef539ace76080278`; **main AVP:** `fb813139faa65c3a05b22840a8b3595db1a39ee5`. **Orçamento incremental R$ 0.** Sem alteração de código, tema, fase, prioridade, permissões, ferramentas, coleta, banco, publicação, aceite ou direitos.

**Registro institucional:** [AVP PR #42](https://github.com/Mayerikson/ai-venture-powerhouse/pull/42) ([parecer de 32 unidades e 18 referências no HEAD documental 4e87712](https://github.com/Mayerikson/ai-venture-powerhouse/blob/4e87712bf457bcdcc473d5fc5fcf2dca1b59695a/docs/PORTFOLIO-STRATEGIC-COMPATIBILITY-2026-12-21.md)), draft/aberta na consulta. Complementa [checkpoint cinematográfico de 20/12](MVP2-CINEMATIC-KNOWLEDGE-2026-12-20.md), [Biblr PR #197](https://github.com/Mayerikson/Biblr/pull/197) e [AVP PR #41](https://github.com/Mayerikson/ai-venture-powerhouse/pull/41), ambas anteriores incorporadas à main. D01–D32/M01–M18 são rótulos de estudo, não requisitos, ADRs, Common Ideas ou tarefas.

## 1. Preflight, estado e continuidade

- [YAML do AVP](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/active-delivery.yml), [board](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/EXECUTION_BOARD.md), [WIP lock](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/FOCUS-LOCK-AND-DELIVERY-CONTROL.md): Biblr ativo, ICS pausado, PIA congelado. [CURRENT](CURRENT.md) integrado registra M2-01B PARTIAL/BLOCKED, validação de fonte e ranking real pendentes, M2-01C NOT_RUN. Não atualizar estado neste registro.
- [Plano MVP2](../planos-antigos/MVP1-CLOSURE-MVP2-PLAN.md): preservar MVP1 congelado e DSS001; prova original 10–20 s de movimento, depois curta 60–120 s com dois personagens, atuação, diálogo, continuidade, sincronismo e revisão. Nenhum tema comercial eleito. Perfil bíblico inicial não limita a finalidade; não fixar anime, gameplay, SCP ou outro tema a partir desta captura.
- [PR #196](https://github.com/Mayerikson/Biblr/pull/196) observada OPEN/DRAFT, head `9f300e89829e41f80f5e66f35a5a737447ae2310`, branch `feat/m2-country-opportunity-briefs`, base `feat/m2-ledger-integrity-anchor` (não main). Trata briefs offline nos dois sentidos, incluindo `country_opportunities.py`, `opportunity_evidence.py`, diagnóstico, CLI, testes, CURRENT e handoffs. Esta PR documental não altera a PR #196, não declara merge/validação e não reimplementa seus componentes. Revalidar o HEAD real antes de agir.
- Leitura transversal [ICS README](https://github.com/Mayerikson/intelligence-commerce-studio/blob/main/README.md) (main `d796e5502a20195e22555f3babdf0904168c8e67`), [Content Engine](https://github.com/Mayerikson/intelligence-commerce-studio/blob/main/src/affiliate_automation/content_engine.py), [AVP Harness](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/engineering/AI-ENGINEERING-HARNESS.md) e [PIA mandato fiscal](https://github.com/Mayerikson/Portfolio-Intelligence-Agent/blob/main/docs/audits/enterprise-360/MANDATE.md) (main `92ff71910300bbbb750fb4e7afdb1c6e11861a7e`): aprendizado sanitizado, não duplicar inteligência comercial, governança ou auditoria; nenhum software nesses projetos alterado.
- [Development Cycle](../DEVELOPMENT-CYCLE.md), [Perennial Adaptive Enterprise](../arquitetura/BIBLR-PERENNIAL-ADAPTIVE-ENTERPRISE.md), AGENTS: conservar históricos, contratos e gates. Este novo handoff complementar e seu pointer substituem apenas a necessidade de replicar handoffs/CURRENT inteiros na PR documental; a PR #196 toca esses arquivos operacionais, que devem ficar preservados. Não reproduzir conteúdo operacional ou privado.

## 2. Cinco frentes para auditoria

| Frente | Disposição | Evidência/reuso e limite | Fase/gate vigente |
|---|---|---|---|
| D20 — inteligência competitiva relativa | SIM, prioridade consultiva | [Editorial Opportunity & Experiment Intelligence](../editorial/EDITORIAL-OPPORTUNITY-AND-EXPERIMENT-INTELLIGENCE-001.md) e `vbp/editorial_opportunity.py` já cobrem demanda/momentum, atenção, fit, concorrência, viabilidade, confiança/cobertura e experimentos. PR #196 em linha própria. Verificar lacuna relativa sem novo motor/coletor. | M2-01 se fontes/dados reais permitirem; não contornar bloqueio |
| D21/D04/D05 — estrutura narrativa e decisão com evidências | SIM, reuso | Research Store, Claims, storyboard, Visual Bible e perfis; separar fato, hipótese, interpretação e decisão. Recomendação verificável, não relatório isolado. | M2-01 evidências; M2-03/04 narrativa/prova após gates |
| D03/D07–D09 — seleção por tarefa, contexto e avaliação | SIM, reforço | [ADR-019](../arquitetura/ADR-019-MODEL-BENCHMARK.md), `scripts/benchmark_models.py`, `vbp/budget.py`, ledger e QA. Qualidade, latência, custo por resultado aceito, retries, privacidade/licença; preservar proveniência na compressão de contexto. | Benchmark isolado no momento autorizado, sem ativar provedor |
| M03/M07/M09/M10 e D27–D29 — motion | PARCIALMENTE para ferramentas novas; SIM princípios/reuso | FFmpeg integrado; candidatos existentes Blender/Antares/Mira/HyperFrames/Rhubarb preservados. Unreal MCP experimental somente referência, MoneyPrinterTurbo/Fetra benchmarks de sobreposição. | M2-02 após M2-01 reconciliado; M2-03 após gates |
| M15/M16/M17 — áudio/tempo/direitos | SIM como candidatas | Librosa, WhisperX, Openverse; comparar com voz, timestamps, áudio, QA e FFmpeg; verificar hardware e licença. | M2-02 e M2-03/04 se necessário, sem download agora |

Prioridades P0/P1/P2 consultivas do AVP não são novos itens do roadmap, tarefas, prazo ou autorização.

## 3. Inteligência competitiva e narrativa — hipótese, não capacidade homologada

O material educativo de UGC apresenta uma razão de desempenho relativa candidata: `views do vídeo / mediana de views de amostra comparável do mesmo criador`. Exemplo sintético: 150 mil / 10 mil = 15x; 1,2 milhão / 1 milhão = 1,2x. Menor volume absoluto pode ser mais excepcional relativamente. Limiar de 5x é heurística, não regra universal. Não prova alcance orgânico, causalidade, retenção nem viralização.

Condições para eventual reuso no evaluator existente:
- Mesma plataforma, fonte autorizada, mercado/idioma, idade do vídeo, formato/duração, janela e amostra comparáveis; mediana > 0, N e cobertura explícitos; distinguir publicidade paga, orgânica e desconhecida.
- Preservar numerador, denominador, unidade, janela, proveniência, captura, contexto, limitações e valores ausentes; ausência != zero. Não inventar métricas de concorrentes ou retenção privada.
- Gate de fonte/contrato/termos antes de qualquer normalização. YouTube API/Analytics isolados conforme política do contrato; não agregar métricas proibidas ou buscar por métodos contrários aos termos. Sem coleta.
- Separar demanda de atenção, momentum, adequação, lacuna e qualidade; razão não é probabilidade nem garantia de receita. Viés de sobrevivência e promoção são confusores.
- Reutilizar arquitetura existente apenas se auditoria confirmar lacuna, utilidade e viabilidade; não criar segundo motor, crawler, score, banco ou pacote de agentes, nem fixar novos pesos/thresholds.

Oito papéis abstratos (descoberta, decomposição, roteiro, avaliação, edição, storyboard, briefing, mensuração) são método de trabalho, não oito agentes novos. O caso educacional mapEDU ilustra recomendação orientada à decisão: tema, fonte, razões, risco, viabilidade, lacuna e alternativa de teste. Preservar dois modos do motor (descoberta automática e avaliação da ideia do owner); tema escolhido não constitui prova de demanda. Experimentos falsificáveis, métrica primária, amostra, horizonte e stop rule; feedback só após publicação autorizada.

## 4. Referências editoriais — nenhuma eleição de tema

| Hipótese | Referências de pesquisa | Potencial e condições |
|---|---|---|
| Humor, gameplay Minecraft/Roblox | [Jazzghost](https://www.youtube.com/@Jazzghost), [Bitgamer](https://www.youtube.com/bitgamer), [Kauazy](https://www.youtube.com/@kauazy) | Timing, conflito cômico, resolução, gameplay próprio/autorizado, contribuição original e termos de cada jogo. Não reutilizar gravações de criadores sem direitos. |
| Fantasia e histórias animadas | [Anime em Minutos](https://www.youtube.com/@AnimeEmMinutos-nnbt), [Torkim Gacha](https://www.youtube.com/@Torkim-gacha) | Progressão, arco, personagens originais, reviravoltas. Não redublar anime ou copiar cenas, música, personagens e ativos protegidos. |
| Terror e ficção | [Portal Lendas](https://www.youtube.com/@PortalLendas), [Fundação SCP](https://scp-wiki.wikidot.com/) | Suspense e história episódica, conteúdo original/licenciado; SCP: atribuição, CC BY-SA 3.0 quando aplicável a derivações e exceções de mídia de terceiros. Verificar licença por ativo. |

Páginas públicas Anime em Minutos/Jazzghost/Bitgamer recuperadas; acesso direto às outras três páginas indisponível; nenhum catálogo integral assistido ou retenção extraída. A fórmula específica, demanda, audiência e rentabilidade dos nichos permanecem INCONCLUSIVAS. Estudar princípios de humor e narrativa por quadros/transcrição/áudio autorizados; separar observação de hipótese. Produzir roteiro/voz/mídia originais; não copiar série, personagem, identidade visual, jogo/nível/asset, clonar voz de criador ou baixar/republicar terceiros sem autorização. [YouTube reuso e monetização](https://support.google.com/youtube/answer/1311392), [Minecraft Usage Guidelines](https://www.minecraft.net/en-us/usage-guidelines), [SCP Licensing Guide](https://scp-wiki.wikidot.com/licensing-guide). Monetização não equivale a permissão de copyright; Roblox e cada ativo exigem verificação de termos. Não constitui aconselhamento jurídico.

## 5. Catálogo comparativo de motion — 18 referências

| ID | Repositório/API | Licença indicada | Fit Biblr | Disposição |
|---|---|---|---|---|
| M01 | [Reanimate](https://github.com/NiazMorshed2007/reanimate) | MIT | PARCIALMENTE | Estudo de movimento próprio/autorizado; não copiar obras ou animação alheia. |
| M02 | [Remotion Skills](https://github.com/remotion-dev/skills) | não confirmada nos metadados | PARCIALMENTE | Avaliar apenas se renderer React for justificado; não trocar baseline. |
| M03 | [Motion Design Skill](https://github.com/LottieFiles/motion-design-skill) | MIT | SIM | Princípios de timing, easing e coreografia; referência, não adoção. |
| M04 | [Motionmaxxing](https://github.com/Tejashmakwana/motionmaxxing) | Apache-2.0 | PARCIALMENTE | Acabamento visual; mérito ainda não medido. |
| M05 | [Cinetic](https://github.com/Leonxlnx/cinetic) | MIT | PARCIALMENTE | Concepção de launch/demo, roteiro e corte; adaptação comercial. |
| M06 | [Huashu Art Motion](https://github.com/alchaincyf/huashu-art-motion) | MIT | PARCIALMENTE | Estudo de variedade estilística; não replicar ativos. |
| M07 | [Blender Skills](https://github.com/EL4CTEO/blender-skills) | MIT | SIM | Referência prioritária M2-02: modelagem, rig, animação e export/QA, compatibilidade pendente. |
| M08 | [Anidoodle](https://github.com/alexgreensh/anidoodle) | Apache-2.0 | PARCIALMENTE | Animação programática, não comprova atuação. |
| M09 | [MG Styles 15](https://github.com/Vincentwei1021/mg-styles-15) | MIT | SIM | Referência abstrata para direção visual; não copiar filmes ou prompts. |
| M10 | [FFmpeg](https://github.com/FFmpeg/FFmpeg) | NOASSERTION (varia por build) | SIM | Reusar renderer existente; confirmar licença/build/dependências. |
| M11 | [Manim](https://github.com/ManimCommunity/manim) | MIT | PARCIALMENTE | Animação matemática/explicativa fora da prova de atuação. |
| M12 | [EffectCraft](https://github.com/storytold/effectcraft) | Apache-2.0 | PARCIALMENTE | Composição Rust: custo de outra engine exige comparação. |
| M13 | [React Postprocessing](https://github.com/pmndrs/react-postprocessing) | MIT | PARCIALMENTE | Somente se arquitetura 3D web demonstrar necessidade. |
| M14 | [Three.Quarks](https://github.com/Alchemist0823/three.quarks) | MIT | PARCIALMENTE | VFX/partículas em three.js; não necessário agora. |
| M15 | [Librosa](https://github.com/librosa/librosa) | ISC | SIM | Áudio/ritmo/sincronismo, comparar contra QA atual. |
| M16 | [WhisperX](https://github.com/m-bain/whisperX) | BSD-2-Clause | SIM | Transcrição, alinhamento temporal e diarização; verificar compatibilidade, modelo, direitos e dependências. |
| M17 | [Openverse](https://api.openverse.org/v1/) | API; licença de cada ativo | SIM | Descoberta de mídias; metadados não são prova de licença comercial. |
| M18 | [Tweakpane](https://github.com/cocopon/tweakpane) | MIT | PARCIALMENTE | Ajuste visual em tempo real se necessário, não prioridade. |

Guia recebido de 4 páginas; metadados públicos dos 17 repositórios consultados; Openverse API referenciada, não testada. Licenças indicadas por metadados, não auditoria de dependências, modelos e ativos. Não houve instalação, download, renderização, teste de hardware/qualidade ou custo comprovado. Em M2-02, comparar só quando fase/gates permitirem: atuação, controle de câmera, continuidade, sync, render/export, reprodutibilidade, compatibilidade Python/FFmpeg, licença comercial, hardware, tempo, orçamento, segurança/manutenção e rollback. Não instalar outra stack, engine ou plugin por esta captura.

- [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo): MIT indicado e 150.026 estrelas na consulta; README anuncia roteiro, narração, montagem, legendas e provedores. Código livre != operação grátis ou direitos de mídia; algumas opções externas exigem credencial e custo. Benchmark pontual de edição/legendas/alinhamento; sobreposição elevada com MVP1. Não substituir Biblr nem duplicar pipeline, nem adotar áudio não liberado.
- [Fetra AI](https://fetra.ai/): diretor e fluxo integrado, benchmark de experiência, qualidade/planos/gratuidade/watermark não comprovados. Não contratar/ativar.
- [Unreal Engine 5.9](https://www.unrealengine.com/news/unreal-engine-5-9-is-now-available): Epic anuncia MCP experimental e automação Python/Sequencer/animação/render, não comprova hardware/qualidade/gratuidade irrestrita. Alternativa conceitual M2-02, não substituição de Blender/FFmpeg, instalação ou MCP ativo.
- [GPT-OSS 20B](https://developers.openai.com/api/docs/models/gpt-oss-20b): modelo textual aberto especializado via ferramentas, sem vídeo nativo. Relato de edição não é benchmark Biblr. [Epoch AI](https://epoch.ai/publications/evidence-of-distillation): similaridade textual não prova destilação/capacidade. Compare tarefa, custo, qualidade e direitos, não tamanho/ranking; sem troca de provedor.
- [Knowing When to Intervene](https://arxiv.org/abs/2611.09792): futuros estudos de intervenções em agentes com dados e controle; não remover revisão humana, segurança ou direitos. Paper consultado, benefício no Biblr não homologado.
- Curator, ModelScout, Yardstick, MirageWatch e demais referências educacionais: modelos, contexto, eval, reclamações factuais, budgets; previews sem código/notebooks avaliados. Não treinar LLM próprio, reimplementar vLLM/transformer ou trocar orquestrador. MCP é protocolo de referência, não servidor aprovado.

## 6. Handoff: achados, limites e próxima ação

Referências e limites completos no [parecer AVP](https://github.com/Mayerikson/ai-venture-powerhouse/pull/42). Captura sanitizada de princípios, não republicação de anexos, privados, dados pessoais, transcrições, prompts, mídia, links rastreáveis ou evidências locais.

- **PASS**: inspeção read-only transversal das main; 32 ideias/18 referências no AVP; comparação com #196/#197, contrato, ADR-019 e FFmpeg; catálogo público; registro documental complementar.
- **NOT_RUN**: código/runtime, instalação, execução de benchmark, QA audiovisual, auditoria de segurança, prova de fonte/direitos, integração e revisão independente. independent: false. Conferir CI no SHA exato da PR; green CI documental não equivale a capacidade homologada.
- **BLOCKED preservado**: dados/homologação de M2-01 conforme CURRENT, PR #196 separada e não presumida integrada. Nenhum marco DONE, tema eleito, gasto ou nova autorização.
- **NÃO ADOTAR agora**: pacote integral de ferramentas/skills, oito agentes redundantes, novo editor ou coordinator, cópia/redublagem sem direitos, assinatura, treino de modelo, scraping ou publicação não autorizados, reabertura do DSS001. Não mudar roadmap, iniciar outro projeto ou interromper a entrega.
- **Próxima ação única do agente de retomada (read-only):** reconciliar este checkpoint, anterior de 20/12, PR #196 e parecer AVP com HEAD real, handoffs, CURRENT, estado canônico e evidências M2-01. Para cada ideia relevante, declarar JÁ EXISTE / COMPLEMENTO IN-SCOPE / POST-MVP / NÃO ADOTAR / INCONCLUSIVO com arquivo+commit, capacidade verificada, gate, esforço/benefício e dependência. Preservar a única próxima ação operacional canônica até evidência e decisão aplicável.

**Instrução persistente à próxima auditoria:** Founder aprovou documentação, não adoção integral. Reutilizar o que já existe; propor complemento apenas se estiver no escopo autorizado e apresentar benefício demonstrável. Se não houver evidência ou necessidade, registrar para investigação posterior. Não presumir merge nem reabrir o desenvolvimento já encerrado.
