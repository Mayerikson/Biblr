# Biblr — Ideas Adoption & Engineering Roadmap

**Status:** proposta documental aprovada para revisão; não declara implementação.
**Data:** 2026-12-09
**Escopo:** incorporar ideias de engenharia de agentes, avaliação, conteúdo e eficiência sem ampliar prematuramente o MVP audiovisual.

## 1. Decisão executiva

Biblr deve preservar o foco na homologação do primeiro episódio/documentário. As ideias novas entram como melhorias incrementais e experimentos controlados, não como uma reconstrução da arquitetura.

A base existente de Bounded Efficiency e Explainability & Observability deve ser reutilizada. Não criar um segundo orçamento, uma plataforma de observabilidade ou um runtime multiagente.

## 2. Capacidades existentes a preservar

- Orçamento por execução para chamadas LLM, tokens estimados, custo, tentativas, cenas e duração.
- Idempotência por hash, cache, circuit breaker, render incremental e limites de payload.
- Correlação por `run_id`, eventos JSONL, resumo por execução, métricas e explicações por artefato.
- Health checks sem chamadas pagas.
- Gates humanos e estados explícitos de execução.
- Explicabilidade baseada em critérios, regras acionadas, proveniência, checks, evidências e incertezas.

Essas capacidades são a fundação. Qualquer evolução deve estender os contratos atuais, não duplicá-los.

## 3. Adoção por prioridade

### P0 — Aplicação imediata, sem expansão do MVP

- [ ] Usar um protocolo de decisão estruturada para tarefas complexas: problema, dados disponíveis, evidências, alternativas, critérios, riscos, incertezas e recomendação.
- [ ] Registrar a justificativa verificável da decisão; não armazenar cadeia de pensamento privada do modelo.
- [ ] Manter a distinção entre dados medidos, estimados e não medidos nos relatórios.
- [ ] Usar o benchmark e o corpus piloto existentes antes de promover mudanças de prompt, modelo ou workflow.
- [ ] Manter a homologação do episódio como prioridade superior a novas capacidades experimentais.

### P1 — Experimentos controlados após baseline

- [ ] Avaliar Few-shot em tarefas delimitadas (extração de claims, pesquisa, roteiro e revisão), comparando com o baseline.
- [ ] Avaliar raciocínio contrastante: apresentar recomendação, alternativa plausível, critérios comparativos e evidências, sem expor raciocínio privado.
- [ ] Criar rubricas editoriais específicas para abertura, clareza, progressão, coerência, repetição, ritmo e adequação ao formato.
- [ ] Especializar instruções/Skills por etapa (pesquisa, roteiro, storyboard, revisão factual, revisão editorial e direitos), mantendo execução no pipeline existente.
- [ ] Medir qualidade, taxa de retrabalho, latência e custo antes de aceitar cada técnica.

### P2 — Evolução posterior, condicionada a evidência

- [ ] Avaliar orquestração multiagente somente se benchmarks mostrarem ganho consistente sobre workflows determinísticos ou um único agente.
- [ ] Avaliar analytics pós-publicação quando houver volume suficiente de vídeos e dados autorizados.
- [ ] Avaliar automações de notificação somente quando houver necessidade operacional demonstrada.
- [ ] Avaliar aceleração AMD AMF como otimização do renderer; manter fallback CPU e validar com render real do pipeline, não apenas padrões sintéticos.

### DEFERRED — Não implementar agora

- Runtime multiagente/squads.
- Nova plataforma de APM, dashboard ou serviço central de observabilidade.
- Nova camada de orçamento ou cache paralela.
- Automação autônoma de publicação ou ações externas.
- Otimização de render baseada apenas em microbenchmarks sintéticos.

## 4. Protocolo de decisão explicável

Para recomendações relevantes, registrar um objeto de decisão com:

- `decision_id`, `run_id`, etapa e versão do workflow.
- Problema e objetivo.
- Evidências e referências utilizadas.
- Alternativas consideradas e critérios de comparação.
- Resultado recomendado e justificativa resumida.
- Riscos, limitações e incertezas.
- Aprovação humana, quando exigida.

Não registrar cadeia de pensamento privada, segredos, prompts sensíveis ou conteúdo pessoal desnecessário.

## 5. Bounded Efficiency — critérios de aceitação

Toda nova técnica deve respeitar o orçamento existente e demonstrar benefício proporcional. Registrar, quando aplicável:

- Chamadas e tokens estimados/medidos.
- Custo estimado/medido.
- Latência e duração por etapa.
- Tentativas, cache hits, fallbacks e falhas.
- Impacto na qualidade e no retrabalho.

Uma técnica não entra em produção se ultrapassar limites sem autorização explícita ou se aumentar complexidade sem ganho demonstrável.

## 6. Explainability & Observability — critérios de aceitação

- Reutilizar `run_id`, eventos JSONL, `run_summary.json` e artefatos `.explain.json`.
- Identificar versão do prompt, modelo/provedor, parâmetros e dataset/fixture quando aplicável.
- Separar evidência observada, inferência do modelo e decisão humana.
- Registrar motivo de PASS/WARN/FAIL/BLOCKED e a evidência correspondente.
- Não tratar score de LLM como verdade objetiva.
- Não adicionar infraestrutura de observabilidade enquanto os mecanismos locais existentes forem suficientes.

## 7. Gate para adoção

Uma proposta só avança quando:

1. Tem problema e usuário/etapa claramente identificados.
2. Possui baseline reproduzível.
3. Tem dataset/casos de avaliação adequados e versionados.
4. Define custo, latência e risco aceitáveis.
5. Demonstra ganho mensurável ou redução de risco.
6. Preserva segurança, direitos, proveniência e aprovação humana.
7. Possui testes, documentação e plano de rollback.

## 8. Relação com documentos existentes

Este documento complementa, sem substituir:
- `docs/ROADMAP.md`
- `docs/EFFICIENCY.md`
- `docs/OBSERVABILITY.md`
- `docs/ARCHITECTURE-EXTENSION-0.4.0.md`
- os documentos de benchmark, editorial intelligence, visual intelligence e governança já existentes.

**Regra final:** Biblr não deve virar uma coleção de agentes. Deve continuar sendo um pipeline rastreável, eficiente e verificável, que adota novas técnicas somente quando avaliações demonstram valor.
