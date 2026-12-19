# Biblr — Roadmap de Evolução da Inteligência

> **Registro de 18/12/2026:** ver [MVP 1 encerrado / MVP 2](MVP1-CLOSURE-MVP2-PLAN.md) para a prioridade e estado GitHub dos motores. O owner aceitou o protocolo mínimo de inteligência de audiência, calendário, feedback externo e aprendizado do [plano canônico, seção 2.1–2.3](MVP1-CLOSURE-MVP2-PLAN.md#21-audience-intelligence--decisão-aceita-pelo-owner-em-18122026); não implica implementação ou nova integração. A sequência histórica abaixo não autoriza nova execução DSS001.

**Status:** proposta de planejamento para revisão do owner  
**Base:** `main` em `1b550a387dc31b06d61f2a413cce26fc611983ca`  
**Escopo desta entrega:** documentação; nenhuma funcionalidade de runtime é declarada como implementada.

## 1. Direção do produto

O Biblr continua priorizando a entrega de um episódio audiovisual completo, verificável e reproduzível. A evolução de inteligência deve fortalecer o fluxo existente:

`pauta → pesquisa rastreável → claims/citações → roteiro → storyboard → assets/voz → edição/render → QC → pacote de publicação`

As novas capacidades devem ser incrementais, local-first, model-portable e supervisionadas. Não devem criar um segundo pipeline, duplicar Observer/Budget/approval, nem atrasar o episódio-piloto.

## 2. Regras de priorização

1. Corrigir ou validar primeiro o que já está no caminho crítico.
2. Reutilizar contratos e módulos existentes antes de criar abstrações.
3. Separar capacidade documentada, código implementado, teste automatizado e homologação real.
4. Toda avaliação automatizada deve expor critérios, evidências, limitações e estado.
5. LLM pode recomendar; não pode conceder aprovação editorial final nem publicar.
6. DRY_RUN, Budget, Observer, sandbox e aprovação humana permanecem invariantes.
7. Não adicionar dependência, provedor ou agente apenas por novidade.

## 3. Backlog priorizado

### P0 — Fechar a base de pesquisa e produção (primeiro)

**Objetivo:** estabelecer uma linha de base confiável para avançar sem reabrir arbitrariamente a versão consolidada.

- [ ] Auditar o estado real de Research Store, contracts, ingestion, chunking, claims, citations e workflow na branch `main`.
- [ ] Executar a suíte completa e registrar o resultado com SHA do commit, ambiente e comando.
- [ ] Conferir a integração do Knowledge Engine v0.1.2 e os testes associados; não considerar resultados de conversas locais como prova de publicação no GitHub.
- [ ] Validar ingestão → recuperação → claim → citation → relatório em um corpus pequeno e versionado.
- [ ] Confirmar que citações apontam para localizadores verificáveis e que ausência de evidência é representada como ausência, não inferida.
- [ ] Executar demo/render de referência em modo seguro, quando o ambiente e os assets permitirem.
- [ ] Atualizar handoff com `PASS`, `FAIL`, `NOT_RUN` e limitações.

**Saída:** baseline reproduzível e lista de lacunas comprovadas. Não iniciar refatoração ampla sem defeito demonstrado.

### P1 — Editorial Intelligence

**Objetivo:** avaliar utilidade narrativa sem otimizar retenção a qualquer custo.

- [ ] Definir um contrato versionado de avaliação editorial, separado da validação factual e da revisão ética.
- [ ] Avaliar abertura, clareza, progressão narrativa, coerência, repetição, ritmo, contribuição de cada seção e adequação ao formato.
- [ ] Registrar trecho avaliado, critério, status, justificativa observável e recomendação.
- [ ] Distinguir avaliação determinística, avaliação assistida por LLM e decisão humana.
- [ ] Criar corpus de avaliação com exemplos positivos, negativos e ambíguos, revisados pelo owner.
- [ ] Comparar versões de prompt/modelo por experimento controlado; preservar baseline e registrar custo/latência.

**Critério de aceite:** relatórios reproduzíveis que ajudem o revisor a localizar problemas; nenhuma nota agregada pode compensar falha factual, ética ou de direitos.

**Fora do escopo:** inferir intenção psicológica do autor, prometer retenção ou usar métricas de uma pesquisa externa como metas universais.

### P1 — Visual Intelligence

**Objetivo:** operacionalizar o sistema visual e o padrão cinematográfico já documentados.

- [ ] Inventariar `config/pipeline.toml`, estilo, fichas, seeds, presets e contratos atuais.
- [ ] Definir contrato de Bíblia Visual por episódio, com versão e proveniência das referências.
- [ ] Extrair/registrar atributos visuais de referências autorizadas: paleta, iluminação, composição, materiais, figurino e traços de personagem.
- [ ] Diferenciar atributos observados, inferidos e aprovados pelo diretor/editorial.
- [ ] Relacionar cena, função narrativa, enquadramento, movimento motivado, referências e dependências de continuidade.
- [ ] Criar Quality Gate por dimensão com `PASS`, `WARN`, `FAIL` e `NOT_ASSESSED`.
- [ ] Testar continuidade em um episódio-piloto antes de automatizar correções ou regenerações.

**Critério de aceite:** relatório por cena com evidências e limitações; consistência não deve produzir repetição automática de enquadramentos ou templates.

**Reuso obrigatório:** `VISUAL-DESIGN-SYSTEM.md`, `CINEMATIC-QUALITY-STANDARD.md` e contratos existentes.

### P1 — Model Intelligence e benchmark de provedores

**Objetivo:** selecionar modelos por desempenho observado na tarefa, e não por anúncio ou tamanho nominal.

- [ ] Definir benchmark fixo com tarefas representativas do Biblr: extração de claims, citação, roteiro, revisão editorial e tarefas de código.
- [ ] Registrar versão do modelo, provedor, parâmetros, prompt, conjunto de teste, latência, erros, custo estimado e custo efetivamente informado.
- [ ] Medir qualidade por tarefa, taxa de conclusão e necessidade de intervenção humana.
- [ ] Avaliar o candidato chamado “Amazon Ergo” somente após confirmar identidade exata, disponibilidade, documentação oficial, API, preço, limites, licença e condições de dados.
- [ ] Comparar com os modelos/provedores já configurados, mantendo OpenRouter e adaptadores existentes como baseline.
- [ ] Promover um modelo apenas após benchmark reproduzível e revisão do owner.

**Critério de aceite:** relatório comparativo reproduzível e decisão documentada. Um candidato não se torna dependência do núcleo por vencer um único teste.

**Não decisão:** este roadmap não afirma compatibilidade, disponibilidade, preço ou superioridade do Ergo; esses pontos permanecem `NOT_VERIFIED` até a pesquisa e o teste.

### P2 — Segurança operacional de agentes e ferramentas

**Objetivo:** consolidar limites de execução para ferramentas e agentes que venham a ser autorizados.

- [ ] Inventariar permissões e pontos de execução existentes.
- [ ] Definir capabilities explícitas por ferramenta e operação.
- [ ] Aplicar allowlist, limites de tempo/tamanho/chamadas, workspace confinado e logs redigidos.
- [ ] Separar leitura, escrita, execução externa e ações irreversíveis.
- [ ] Exigir aprovação específica para ações externas, publicação, alteração de produção ou elevação de permissões.
- [ ] Criar testes negativos para traversal, symlink escape, prompt injection em conteúdo recuperado, vazamento de segredos e abuso de ferramentas.
- [ ] Manter kill switch e DRY_RUN nos fluxos aplicáveis.

**Critério de aceite:** testes demonstram que ações fora do escopo são bloqueadas e registradas.

**Fora do escopo:** incorporar ferramentas de pentest ofensivo como dependência do pipeline ou testar sistemas de terceiros. Materiais como ARTEX podem inspirar perguntas de governança, não justificar importação de código ou execução ofensiva.

### P3 — Pesquisa experimental: modelos de memória alternativos

**Objetivo:** acompanhar propostas experimentais sem comprometer a arquitetura atual.

- [ ] Manter um registro de hipótese, fonte, maturidade, implementação pública e resultados independentes.
- [ ] Exigir comparação com a memória/armazenamento atual em tarefa representativa.
- [ ] Avaliar custo, latência, reprodutibilidade, portabilidade e recuperação de evidências.
- [ ] Não implementar WSM ou arquitetura semelhante sem especificação verificável, código reproduzível e benchmark independente.

**Critério de aceite:** decisão explícita de adotar, testar em sandbox ou rejeitar. Até lá, status `RESEARCH_ONLY`.

## 4. Sequência recomendada

| Ordem | Entrega | Dependência | Evidência para avançar |
|---|---|---|---|
| 1 | Baseline P0 | Estado atual da main | Testes, demo e handoff |
| 2 | Editorial Intelligence mínima | Baseline P0 | Corpus e relatórios revisados |
| 3 | Visual Intelligence mínima | Bíblia visual e storyboard | Piloto com continuidade avaliada |
| 4 | Benchmark de modelos | Tarefas e corpus fixos | Relatório comparativo |
| 5 | Segurança operacional ampliada | Inventário de ferramentas | Testes negativos e política |
| 6 | Pesquisa de memória alternativa | Evidência independente | Benchmark em sandbox |

A ordem pode ser alterada se uma falha P0 bloquear o fluxo audiovisual. Não há estimativas de prazo nesta proposta; reestimar após medir a disponibilidade real do owner e o resultado do baseline.

## 5. Métricas mínimas

- **Pesquisa:** cobertura de claims com suporte, precisão de localizador, citações inválidas, latência e custo.
- **Editorial:** problemas por dimensão, concordância entre avaliadores, falsos positivos/negativos e tempo de revisão.
- **Visual:** continuidade por dimensão, falhas críticas, retrabalho por cena e custo de regeneração.
- **Modelos:** qualidade por tarefa, taxa de conclusão, latência, custo medido/estimado e intervenção humana.
- **Segurança:** bloqueios corretos, operações negadas, incidentes e cobertura de testes negativos.
- **Produção:** episódio concluído, QC, tempo/custo total e quantidade de retrabalho.

Métricas indisponíveis devem ser registradas como indisponíveis, nunca como zero. Não comparar resultados de conjuntos, períodos ou definições diferentes sem explicitar a diferença.

## 6. Governança e Definition of Done

Uma iniciativa só pode ser marcada como concluída quando houver:

1. problema e escopo definidos;
2. contrato e comportamento documentados;
3. testes automatizados relevantes;
4. execução demonstrável em ambiente representativo;
5. resultado, custo e limitações registrados;
6. revisão de segurança e direitos quando aplicável;
7. handoff atualizado;
8. aprovação humana para mudança de produção.

Estados padronizados: `PROPOSED`, `IN_PROGRESS`, `IMPLEMENTED`, `TESTED`, `HOMOLOGATED`, `DEFERRED` e `REJECTED`. Documentação não equivale a implementação; teste unitário não equivale a homologação de episódio.

## 7. Relação com os documentos existentes

Este documento complementa, não substitui:

- `ROADMAP-MVP.md`
- `ROADMAP-MVP-STRATEGIC-REVISION.md`
- `ARCHITECTURE-EXTENSION-0.4.0.md`
- `VISUAL-DESIGN-SYSTEM.md`
- `CINEMATIC-QUALITY-STANDARD.md`
- `VOICE-LAB.md`
- `DECISIONS.md`
- `BIBLR-PERENNIAL-ADAPTIVE-ENTERPRISE.md`

Se houver conflito, prevalecem os invariantes arquiteturais e decisões aceitas em `DECISIONS.md`; o conflito deve ser registrado para resolução, não corrigido silenciosamente.

## Priorização vigente — 09/12/2026

Este roadmap é subordinado ao caminho crítico do MVP audiovisual. Enquanto o MVP não estiver homologado em duas execuções consecutivas, as iniciativas de inteligência abaixo permanecem em planejamento, pesquisa isolada ou manutenção necessária; não devem abrir novas frentes de runtime que atrasem a produção do primeiro documentário.

### Fase 2 — Trend Intelligence internacional (DEFERRED)

**Estado:** planejado / adiado; não é requisito do MVP.

**Objetivo futuro:** descobrir pautas com potencial brasileiro a partir de tendências locais e internacionais, considerando idioma, mercado, sazonalidade e velocidade de crescimento. O sistema deverá cruzar fontes independentes, distinguir hype passageiro de interesse recorrente e monitorar a relevância durante o ciclo de produção de aproximadamente 30 dias.

**Fontes candidatas, sujeitas a validação de acesso, cobertura e custo:** Google Trends/YouTube para mercados atendidos; Baidu Index/Top para China; Yandex Wordstat para Rússia; Naver DataLab para Coreia do Sul; Bing e Brave Search como fontes complementares; notícias e comunidades públicas como sinais contextuais. Yahoo e DuckDuckGo não devem ser tratados automaticamente como fontes independentes quando seus resultados dependem de outros índices.

**Histórico:** análise de até 15 anos somente quando houver série histórica comparável e exportável. Não inferir dados ausentes nem comparar índices normalizados de mercados diferentes sem metodologia explícita. Distinguir dados observados, estimativas, inferências e recomendações editoriais.

**Gate para iniciar:** MVP audiovisual homologado; episódio real publicado ou pacote pronto para publicação; custos e tempo de produção medidos; capacidade de manter monitoramento sem interromper o pipeline.

**Entrega futura:** ranking editorial com evidências, país, idioma, fonte, data, janela, confiança, potencial de adaptação ao Brasil, esforço de produção e risco de perda de relevância; revisão humana obrigatória. A branch `feature/trend-intelligence-v1` / PR #56 permanece isolada até nova decisão do owner.

### Regra de precedência

Até a aprovação do gate acima, a prioridade é concluir o P0 de produção audiovisual. Editorial Intelligence, Visual Intelligence, benchmarks ampliados, novos agentes e integrações de tendências não podem deslocar voz real, mídia licenciada, render 16:9, Shorts 9:16, QC e repetibilidade do MVP.

