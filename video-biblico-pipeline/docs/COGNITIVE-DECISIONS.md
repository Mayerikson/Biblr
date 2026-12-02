# Biblr Cognitive Decisions

**Versão:** 1.0  
**Status:** decisões aprovadas para orientar implementação futura

## ADR-C01 — Taxonomia de Bloom para classificação de tarefas

**Status:** APROVADA

Adotar os seis níveis da Taxonomia de Bloom revisada como vocabulário de classificação das tarefas cognitivas dos agentes.

**Consequência:** cada tarefa pode registrar um nível principal e níveis secundários. A classificação não representa uma medida geral da inteligência do modelo.

## ADR-C02 — Bloom não controla autonomia

**Status:** APROVADA

Manter separados nível cognitivo, risco operacional e autonomia.

**Consequência:** uma tarefa `create` não recebe permissão de publicação; uma tarefa `remember` não é automaticamente considerada segura.

## ADR-C03 — Classificação simples no MVP

**Status:** APROVADA

Começar com regras determinísticas e configuração. Classificação assistida por LLM pode ser introduzida como sugestão sujeita a validação.

**Consequência:** menor custo, comportamento mais previsível e testes mais fáceis.

## ADR-C04 — Avaliação híbrida

**Status:** APROVADA

Combinar validação determinística, verificação de evidências, rubricas e julgamento assistido. Manter revisão humana nos gates de risco.

**Consequência:** nenhum avaliador LLM tem autoridade para aprovar sua própria ação externa.

## ADR-C05 — Anthropic Bloom como inspiração, não dependência

**Status:** APROVADA

Usar a ideia de cenários de comportamento, execução reproduzível e julgamento estruturado como inspiração para avaliações do Biblr. Não confundir com a Taxonomia de Bloom nem prometer equivalência de implementação.

## ADR-C06 — Escopo de MVP

**Status:** APROVADA

Implementar primeiro contrato, classificador, encaminhamento, evidências e testes. Adiar benchmark amplo, publicação automática, marketing autônomo e operações comerciais.

## ADR-C07 — Autonomia supervisionada

**Status:** APROVADA

Manter `Supervised`, allowlist de ferramentas, publicação em `DRY_RUN` por padrão e aprovação humana explícita para ações externas sensíveis.

## ADR-C08 — Implementação pendente

**Status:** NÃO IMPLEMENTADO

Esta documentação registra decisões e plano. Nenhuma capacidade cognitiva, agente, benchmark ou automação é considerada implementada até existir código, testes e evidência de execução.
