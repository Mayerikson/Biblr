# Biblr — Cognitive Framework Implementation Handoff

**Versão:** 1.0  
**Público:** próxima sessão de IA, operador e contribuidores  
**Status atual:** documentação proposta; código ainda não implementado

## 1. Contexto do projeto

Biblr é um pipeline local-first para produzir vídeos bíblicos educativos, com roteiro, storyboard, narração, renderização, revisão humana, observabilidade e evolução para distribuição multiplataforma.

Direção aprovada:
- autonomia: `Supervised`;
- mercado: `Platform`;
- FFmpeg continua como renderer padrão;
- plugins externos exigem allowlist;
- publicação externa permanece em `DRY_RUN` por padrão;
- o proprietário trabalha com IA, sem contratar desenvolvedores;
- disponibilidade estimada: 10 horas por semana.

## 2. Documentos de referência

Leia antes de alterar código:
1. `docs/AGENTIC-ARCHITECTURE.md`
2. `docs/AGENTIC-CONTRACTS.md`
3. `docs/AGENTIC-DECISIONS.md`
4. `docs/AGENTIC-IMPLEMENTATION-HANDOFF.md`
5. `docs/ROADMAP-MVP-AGENTIC-REVISION.md`
6. `docs/COGNITIVE-FRAMEWORK.md`
7. `docs/COGNITIVE-TASK-CONTRACTS.md`
8. `docs/COGNITIVE-EVALUATION.md`
9. `docs/COGNITIVE-GOVERNANCE.md`
10. `docs/ROADMAP-MVP-COGNITIVE-REVISION.md`

## 3. Decisão cognitiva

Usar a Taxonomia de Bloom revisada como classificação de tarefas:
`remember`, `understand`, `apply`, `analyze`, `evaluate`, `create`.

Não apresentar a taxonomia como medida de inteligência do modelo. Não confundir com Anthropic Bloom: este último é somente inspiração para desenhar avaliações comportamentais reproduzíveis.

## 4. Primeira tarefa de implementação

Antes de criar novos agentes:
1. Inspecionar o código atual, testes, dependências e contratos.
2. Identificar o ponto correto de integração com o Orchestrator.
3. Criar enum/modelo `CognitiveTask` compatível com a base.
4. Validar campos obrigatórios e enums.
5. Adicionar testes unitários e casos inválidos.
6. Atualizar documentação e changelog.
7. Executar a suíte completa e registrar resultados reais.

Não criar arquivos ou módulos duplicados antes de inspecionar a estrutura existente.

## 5. Restrições obrigatórias

- Não refatorar o pipeline inteiro nesta etapa.
- Não trocar FFmpeg como padrão sem decisão explícita.
- Não adicionar dependências sem necessidade demonstrada.
- Não publicar em redes sociais.
- Não usar credenciais reais em testes.
- Não comprar, gastar, impulsionar ou excluir recursos externos.
- Não afirmar que um teste passou sem executá-lo.
- Não inventar métricas, fontes ou resultados.
- Não permitir que o agente avaliador aprove ações externas.

## 6. Critérios de aceite da primeira implementação

- Enum dos seis níveis existe e é validado.
- Contrato registra nível principal e níveis secundários.
- Risco e autonomia permanecem independentes.
- Casos inválidos são rejeitados.
- Testes automatizados cobrem os seis níveis.
- A integração preserva a suíte de testes existente.
- Nenhuma ação externa é executada.

## 7. Procedimento de trabalho

- Fazer uma alteração pequena por vez.
- Antes de editar, verificar `git status`, branch e estado do repositório.
- Trabalhar em branch de feature, nunca diretamente em `main`.
- Rodar testes direcionados e depois a suíte completa.
- Revisar `git diff --check` e `git diff`.
- Criar commits pequenos e descritivos.
- Abrir PR; integrar somente após CI verde e revisão.

## 8. Próximo passo recomendado

Começar pelo Marco C0 do `ROADMAP-MVP-COGNITIVE-REVISION.md`: inspecionar a arquitetura atual e implementar somente o contrato cognitivo mínimo, com testes. Não iniciar ainda agentes de marketing, analytics ou publicação.
