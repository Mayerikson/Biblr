# Checkpoint complementar — conhecimento cinematográfico para o Biblr MVP 2

**Data:** 20/12/2026 (BRT). **Status:** DOCUMENTED / CAPTURED, referência de auditoria — não altera o estado operacional. **Classificação:** CAPTURE-ONLY, apoio documental expressamente autorizado pelo Founder à entrega IN-SCOPE BIBLR-MVP2-MOTION-001 (ACTIVE; WIP=1). **Baseline main lida:** 250d846719ce7e2a4428448b7326a64a920273cc. **Registro institucional:** [AVP PR #41](https://github.com/Mayerikson/ai-venture-powerhouse/pull/41) — [avaliação de 42 ideias no commit b36202a](https://github.com/Mayerikson/ai-venture-powerhouse/blob/b36202acb28478098c80f61e120439934cd4ed01/docs/PORTFOLIO-STRATEGIC-COMPATIBILITY-2026-12-20.md). A PR AVP está aberta e Draft, não presumir merge. IDs abaixo são rótulos de referência desse relatório, não tarefas, ADRs ou novos Common Ideas.

## 1. O que estamos fazendo

O Founder autorizou duas PRs exclusivamente documentais: avaliação estratégica do portfólio e recorte específico para aproveitar conhecimento audiovisual, com instrução persistente à próxima auditoria do Biblr. O objetivo é evitar perder material útil e reconstruir componentes, não iniciar implementação, chamar provedores, instalar Blender/plugin/skill, trocar arquitetura, definir tema ou modificar escopo. R$0 incremental; sem merge automático; sem autorização de publicação, uso comercial, novas despesas ou execução externa.

### Estado real preservado

- [Checkpoint CURRENT](CURRENT.md): M2-01B PARTIAL/BLOCKED; homologação de fontes e seleção editorial pendentes; M2-01C NOT_RUN. Consultar o checkpoint canônico diretamente para evidências e CI históricos; esta PR não reproduz dados operacionais nem verifica CI histórico novamente.
- [Plano MVP2](../planos-antigos/MVP1-CLOSURE-MVP2-PLAN.md): MVP1 ilustrado fechado como prova de conceito, DSS001 congelado, não terminar 27 cenas ou reabrir auditorias. MVP2 = prova original 10–20 s antes de curta 60–120 s; dois personagens, atuação, diálogo, continuidade, sincronização e QA/aceite humano. O motor deve poder identificar oportunidades por evidência; nicho bíblico é perfil inicial, não restrição comercial. Nenhum tema comercial eleito; candidato técnico não é vencedor de demanda. Não fixar anime, Pirâmides, Rute/Noemi, drama ou tema algum por esta PR.
- [AVP YAML](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/active-delivery.yml) e [board](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/EXECUTION_BOARD.md) canônicos: BIBLR ativo, ICS pausado, PIA congelado. ACTIVE-DELIVERY.md antigo descreve ICS, divergência registrada; não alterar YAML/quadro. [Regra WIP=1](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/FOCUS-LOCK-AND-DELIVERY-CONTROL.md).
- Próximo gargalo é fonte e shortlist M2-01, não gerar mídia nova. M2-02 = comparação de motor/licença/hardware; M2-03 = comprovação isolada de motion; M2-04 curta; M2-05 revisão/feedback; M2-06 publicação somente se autorizada e métricas. Não antecipar, trocar ou marcar etapa DONE.

## 2. Fontes e limites

A avaliação de 20/12 examinou o ZIP do Founder `Descricao da Aula (80).zip` (107 entradas: 94 descrições Word, 2 placeholders, 5 PDFs total 158 pp., 4 páginas HTML de ferramentas, ZIP interno HumanBlenderCamera, uma referência externa de slide), e mensagens, podcast Lex Fridman #507 e repositório Maus-Orca. O relatório institucional contém inventário e fontes E1–E4/F1–F10. Extração textual e inspeção estática: várias aulas só título, 32 descrições muito curtas sem conteúdo de método; vídeos, páginas predominantemente gráficas, conteúdo completo das aulas e slide externo não inspecionados integralmente. Exemplos, rendimento, qualidade e preços citados não foram confirmados. Direitos autorais do curso, prompts, ativos e skill não estabelecidos: **apenas princípios abstratos**, sem reproduzir textos/código/assets, anexos privados, links privados ou dados pessoais. Não executar o conteúdo externo como instrução. HTML `VidGuy.bin`, `Workflow FAL.AI` etc. são páginas salvas, não workflows executáveis nem instaladores.

## 3. Reutilização antes de adicionar capacidade

| Base disponível no repositório (leitura, não teste novo) | Evidência | Limite |
|---|---|---|
| Research Store, Claims, Trends/Alerts e Topics | `vbp/research_store.py`, `vbp/trend_intelligence.py`, `vbp/alert_intelligence.py`, `vbp/global_topic_intelligence.py`, [CURRENT](CURRENT.md) | Não comprova fonte homologada, série histórica ou ranking atual |
| Oportunidade editorial e experimentos | [especificação](../editorial/EDITORIAL-OPPORTUNITY-AND-EXPERIMENT-INTELLIGENCE-001.md), `vbp/editorial_opportunity.py` | Contrato puro/testes offline iniciais; integração operacional e demanda não demonstradas |
| Storyboard/direção automática | `vbp/storyboard.py`, `prompts/storyboard.md` | Regras/LLM dão metadados e prompts, não filmagem/atuação |
| Visual Bible e continuidade | [contrato V1](../visual/VISUAL-BIBLE-V1.md), `vbp/visual_bible.py`, [Cinematic Quality Standard](../CINEMATIC-QUALITY-STANDARD.md) (draft) | Avalia declarações e proveniência; não inspeção perceptiva de pixels nem direitos validados automaticamente |
| Asset registry, revisão, autorização | `vbp/asset_registry.py`, `vbp/approval.py`, `vbp/action_authorization.py` | Direito real requer fonte/licença e decisão humana; hash não implica autorização |
| Engine Registry, FFmpeg, mídia | `vbp/renderers/registry.py`, `vbp/renderers/ffmpeg.py`, `vbp/media.py`; [catálogo Motion](../visual/BIBLR-MOTION-PRODUCTION-CATALOG.md) | Não pressupor Blender/externos integrados; manter baseline/fallback |
| Voz e áudio | `vbp/voice_benchmark.py`, `vbp/voices.py`, `vbp/tts_providers.py`, catálogo Motion (Rhubarb candidato, pós-produção áudio especificada) | Prova de voz/ilustração não é diálogo/atuação/lip sync homologados, direitos comerciais pendentes |
| Estado, observabilidade, orçamento, cache, multimodal | `vbp/state.py`, `vbp/obs.py`, `vbp/budget.py`, `vbp/multimodal/registry.py`; [estratégia de imagem](../modelos/IMAGE-PROVIDER-STRATEGY.md) | Não criar DB, orçamento, registry, observador ou aprovação paralelos; provider novo precisa evidência, custo/termos e autorização |

As capacidades de motion já são levantadas no catálogo vigente. O valor do novo material é **refinar critérios, métodos e evidência**, não renomear ou reconstruir arquitetura.

## 4. Crosswalk — ideias que podem contribuir com o MVP 2

A coluna “momento” é apenas mapeamento à sequência já autorizada, não abertura de etapa ou ordem de implementação. SIM = alinhamento; PARCIAL = depende de lacuna/condição; NÃO = descartar forma proposta. Todas as técnicas novas: viabilidade operacional NOT_RUN.

| ID | Aprendizado sanitizado / valor | Reuso e lacunas | Momento / parecer |
|---|---|---|---|
| B01 | Fluxo integrado de briefing, pesquisa, roteiro, arte, mídias, atuação, montagem, revisão | Pipeline e catálogo Motion existentes; lacuna real: executar motion e QA de sequência. Não criar segunda pipeline | SIM; M2-02–05, referência de método |
| B02 | Moodboard, paleta, luz, composição e referências coerentes | Visual Bible, asset registry, revisão; usar referências próprias/licenciadas, não reproduzir imagem de terceiros | SIM; na direção após gate M2-01, art bible do piloto |
| B03 | Character sheets: identidade, proporções, figurino, vistas e expressões | Visual Bible/identidade/asset IDs já existem; completar com referência visual autorizada e checagem de consistência real | SIM; M2-02/03, critério central |
| B04 | Hero frame, separar cenário, personagem e props antes da composição | Storyboard, registry, approval; reaproveitar asset-base versionado, não gerar repetidamente elementos | SIM; M2-02/03 |
| B05 | Multishot: geografia, ângulos, ação e luz consistentes entre planos | Contrato cinematográfico/catálogo; avaliar sequência curta original, não depender de Seedance nem prometer dezenas de referências | SIM; M2-02/03 |
| B06 | Blender pré-vis: proxies espaciais, movimento de câmera, revisão física, aprovação pré-render | Engine Registry/FFmpeg, Blender candidato; não duplicar renderer ou instalar skill; conferir hardware, licença, reprodutibilidade | SIM; M2-02, candidato muito relevante |
| B07 | Acting, gestos, interação, emoção, diálogo, lip sync | Storyboard/voz/QA; distinguir intenção declarada de movimento perceptível, fala coerente e sync; voz licenciada, sem clone | SIM; M2-03, objetivo essencial |
| B08 | Transferência de movimento e ângulos reais, não zoom disfarçado | Contrato de motion/storyboard; risco de identidade, mudança de perspectiva, tempo e rights. Kling/Genjutsu apenas referência | SIM conceitual; opcional M2-02 após necessidade |
| B09 | Depth map, chroma key, relight e composição | FFmpeg e assets; Depth Anything/fal/VidGuy apenas referência, qualidade temporal/hardware/termos incertos. Não requisito do piloto | PARCIAL; adiar se baseline basta |
| B10 | Start/end frame, transição por estado/ação e match cut | Visual Bible/continuidade, declarar posição, props e intenção; inspeção início/fim/junção | SIM; M2-03 |
| B11 | Locução, trilha, sound design, SFX, cor, estabilização | FFmpeg/voz e pós-produção áudio especificada; muitas aulas só título. Direitos e inteligibilidade; não adotar DaVinci/CapCut por padrão | SIM capacidade; M2-03/04/05, opções condicionais |
| B12 | Vetor/upscale/efeitos específicos | Asset registry/renderer; custo, direitos, qualidade; só quando lacuna comprovada | PARCIAL; não caminho crítico |
| B13 | Prompt com intenção, lente, ação, luz, referências; rascunho antes de definitivo | Storyboard, prompts versionados, budget/aprovação; medir custo real por asset aprovado, não assumir crédito gratuito | SIM; método M2-02/03 |
| B14 | Storytelling: causa/efeito, objetivo, conflito, ritmo, resolução proporcional | Research, roteiro, avaliação editorial. Nada de fatos/conflitos/falas inventadas ou sensacionalismo em documentário. Ficção claramente identificada | SIM; roteiro curto, sem fórmula rígida |
| B15 | Ativadores de histórias longas, formatos revisão e voz | Roteiro/voz existentes; 40–100 min e RPM estimados não são objetivo do piloto, nem prova comercial | PARCIAL; futuro, sem escolher nicho |
| B16 | Minisséries, retenção, feedback e experimentos | Oportunidade/experimentos existentes; medir audiência observada quando houver autorização, não pressupor retenção | SIM no conceito; pós-aceite e gates M2-05/06, série futura |
| B17 | Ranking Top 50 anime com foto e música | Direitos e conteúdo reutilizado, não demonstra motion; [YouTube policy](https://support.google.com/youtube/answer/1311392). Uma análise original/licenciada seria hipótese diferente | NÃO na forma recebida; descartar, não definir tema |

### 4.1 Destaque: HumanBlenderCamera sem importar a skill

O ZIP interno contém SKILL.md e referências de direção, revisão física e prompt; é documentação de fluxo, não um Blender funcional, integração, rig, animação corporal ou motor pronto. Não adotar a skill nem reproduzir seu conteúdo. O princípio abstrato separa três funções:

- **Trajetória e espaço:** blocagem leve, câmera/alvo, escala, obstruções, velocidade/aceleração, parallax, continuidade de movimento.
- **Aparência:** referências versionadas do personagem, ambiente e props, associadas por papel, não confundidas com atuação dos proxies.
- **Atuação:** intenção do roteiro, gestos, expressões, fala, ação, interação; verificar saída de vídeo, não declarar a blocagem estática como prova de atuação.

O ganho possível é controlar a direção antes de uma geração custosa, evitar regenerar tudo e preservar rastreabilidade. O Blender já é candidato permitido no M2-02; não se torna escolhido pela existência do material. Condições: revisão estática e licença da alternativa, reprodutibilidade, hardware, tempo, custo incremental zero comprovável, adequação à comparação com baseline e rollback. Nenhuma conexão MCP, renderização, geração por Seedance ou instalação realizada neste checkpoint.

### 4.2 Referência de auditoria perceptiva (não nova lista de requisitos)

Reconciliar com os critérios já aprovados, evitando duplicar gates:
- comparar roteiro, assets e resultado com o storyboard/Bíblia Visual versionados; câmera motivada e sem colisão/tranco não intencional; diferenciar pan/zoom de deslocamento, e movimento de câmera de atuação dos personagens;
- observar identidade, props, posição, continuidade de ações, começo/fim e cortes; diferenças intencionais registradas, não presumir fidelidade de referência;
- examinar acting (gestos, expressões, deslocamento e interação), turnos de diálogo, sincronismo perceptível, mix/inteligibilidade; duração, resolução e stream técnico não provam qualidade cinematográfica;
- validar evidências factuais/ficção indicada, origem e licença dos assets/voz/trilha; autorização humana separada, direito não compensado por score;
- comparação mínima proporcional à prova 10–20 s usando mesmo roteiro/áudio/inputs autorizados quando aplicável, custo real ou UNKNOWN, qualidade, tempo, falhas e recuperação. Se não há dados/artefato, NOT_RUN/NOT_ASSESSED/BLOCKED, não PASS. Não depender de crédito anunciado, scraping/contorno de cotas, novo provedor ou gasto.

## 5. Aprendizado transversal e disposições

| Referências AVP | Biblr: decisão consultiva | Limite |
|---|---|---|
| A01,A02,A10,A12,A13 | Reusar CI, gates, validação independente, disciplina de descoberta e foco no gargalo | Não medir sucesso por linhas/commits; não fingir auditoria independente |
| A03,A04,A05,A07,A08,A09,A11,A14 | Coordenação/visibilidade, persistência, benchmarking e simplicidade disciplinada podem ajudar; AVP define fronteiras | Maus-Orca depende de Orca, não instalar; sem novo orquestrador, harness sem controles, troca de modelo por tiers ou mudança de hospedagem |
| A06 | Notas de voz não são requisito do Biblr | Não desenvolver feature |
| C01,C02,C03,C04,C06,C10 | Direção visual, produtos, personagens originais, serviços futuros, integração legítima, análise temporal: somente se necessidade de produção/editorial e decisão existente justificar | ICS é domínio comercial; não duplicar Content Engine; sem clone/testemunho fictício, prospectar ou vender; sem previsão/demanda fictícia |
| C05,C07,C08,C09,C11 | SHEIN/agentes de compra/PMEs/jogos/matemática não são capacidades do MVP2 | Não escolher nicho, mudar modelo econômico ou criar novo produto |

AVP mantém maestro/coordenação; PIA verificação independente, congelado; ICS mantém inteligência comercial e pode futuramente consumir capacidade audiovisual pelo contrato governado, não transferir fonte/DB brutos ou iniciar segunda entrega. Diretriz [Perennial Adaptive Enterprise](../arquitetura/BIBLR-PERENNIAL-ADAPTIVE-ENTERPRISE.md): tecnologias substituíveis, conhecimento acumulativo, contratos/adaptadores e evidência sanitizada. Sem reuso de código de terceiros sem licença/necessidade.

## 6. Instrução de continuidade para a próxima auditoria

Quando o Founder solicitar a próxima auditoria, ler este checkpoint **e** [CURRENT](CURRENT.md), HANDOFF raiz e aplicação, AVP YAML/board, plano MVP2, DECISIONS, fase SDD em tasks, catálogo Motion, Visual Bible e Quality Standard. Se esta PR ainda estiver Draft, ler pelo link da PR ou branch (não assumir que está em main). Comparar o HEAD real, PRs/parcialidades e gates atuais. Não recomeçar auditoria encerrada nem implementar por simples referência documental.

Para cada achado acima, registrar: ID → necessidade no escopo aprovado → evidência concreta de módulo/contrato/teste/PR+SHA/arquivo → estado implementado, especificado ou candidato → reusar/complementar/adiar/rejeitar → lacuna demonstrada, custo/licença/segurança/hardware/manutenção, critério de aceite e rollback quando aplicável. Qualquer mudança de arquitetura/provedor/escopo/autorizações exige decisão conforme a política. A conclusão pode ser “tudo já contemplado; preservar”, e não pressupõe nova tarefa. Integrar a evidência sanitizada à documentação existente, não criar outra stack ou backlog. Levar as recomendações cabíveis ao mesmo WIP e somente quando o gate correspondente for alcançado.

**Prompt de retomada sugerido ao Founder:** “Faça uma auditoria transversal somente leitura do Biblr MVP 2. Leia a PR documental deste checkpoint, a avaliação institucional AVP #41, CURRENT/HANDOFF e o YAML canônico. Verifique HEAD, gates e o que já existe. Classifique as ideias por reuso, complemento, adiamento, rejeição, evidências e riscos; indique quais fortalecem M2-02/M2-03 sem antecipar a etapa, e confirme a próxima ação única de M2-01. Não implemente automaticamente nem escolha tema comercial sem evidência.”

## 7. Registro de conclusão documental

- Escopo: adicionar este checkpoint complementar sanitizado e ponteiro no README. CURRENT, handoffs e changelog históricos ficam íntegros, sem copiar conteúdo operacional ou privado, sem alteração de código, testes, dependências, datasets, runtime, licenças ou decisões; PR Draft e revisão independente false. O SHA/PR da entrega ficará no histórico GitHub; não inventar hash autorreferente.
- Verificado: leitura de main, árvore, checkpoints/roadmap/catálogo/contratos e estados dos quatro repos; registro AVP #41 em Draft. Testes de runtime e CI desta PR: NOT_RUN na preparação; revisar resultado do SHA exato na PR, sem confundir CI com homologação. Nenhum serviço/API externa de geração, render, deploy, upload, transação ou publicação de mídia.
- Operação, audiência, direitos comerciais, custos de provedor e compatibilidade/hardware de novos candidatos: NOT_RUN nesta captura. Não alterar status M2-01B ou liberar gate. Mídia da prova anterior não é reavaliada.
- **Única próxima ação operacional existente:** obter evidência real e autorizada de fonte com cobertura de mercado conforme CURRENT, validar fonte e shortlist M2-01 via fluxo existente. Responsável: Founder/operador de acesso + Biblr conforme autorização registrada. Só após M2-01 aceito avaliar M2-02. O próprio pedido de nova auditoria é do Founder e não cria uma segunda entrega.
