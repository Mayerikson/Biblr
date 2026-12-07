# ADR-020 — Editorial Intelligence explicável

- **Status:** `PROPOSTA` — aguarda revisão/aprovação do owner.
- **Data:** 2026-12-07.
- **Contexto:** o Biblr já possui validações de roteiro, prompts editoriais, governança e revisão humana. A evolução desejada é avaliar melhor a qualidade narrativa sem duplicar compliance ou converter retenção em objetivo absoluto.

## Opções

1. Usar uma nota única gerada por LLM.
2. Criar um agente autônomo que reescreve e aprova roteiros.
3. Criar avaliações separadas, explicáveis e sujeitas à revisão humana.

## Decisão proposta

Adotar a opção 3. Editorial Intelligence deve avaliar dimensões independentes, como:
- clareza e compreensão;
- abertura e promessa narrativa;
- progressão, coerência e ritmo;
- especificidade e contribuição de cada seção;
- repetição, clichês e sinais de conteúdo genérico;
- adequação ao formato e ao público;
- alinhamento entre título/thumbnail e conteúdo entregue.

Cada observação deve apontar o trecho ou artefato, critério, status, justificativa observável e recomendação. Incerteza deve ser explícita. Uma nota agregada não pode compensar falha factual, ética, de direitos ou segurança.

## Separação de responsabilidades

- Qualidade editorial: utilidade, clareza e construção narrativa.
- Credibilidade: suporte das afirmações e adequação das citações.
- Ética/compliance: riscos de manipulação, promessas infundadas e políticas de plataforma.
- Aprovação: decisão humana já prevista em `vbp.approval` e `vbp.compliance`.

A avaliação por LLM é consultiva. Não substitui validações determinísticas, não concede aprovação final e não publica conteúdo.

## Experimentos

Comparações de prompts/modelos devem usar corpus versionado, hipótese, variável, métrica primária, guardrails e regra de parada. Resultados de audiência só podem ser usados quando houver dados legítimos, agregados e contextualizados; correlação não será apresentada como causalidade.

## Consequências

- Reutilizar Observer, Budget, contratos e aprovação existentes.
- Evitar duplicar Quality Gate já implementado; primeiro auditar o código e estender o necessário.
- Materiais externos sobre atenção, storytelling ou tendências servem como hipóteses editoriais, não como leis universais ou metas numéricas.

- **Risco:** avaliações automatizadas podem reproduzir preferências estilísticas ou falsos positivos de “slop”.
- **Mitigação:** exemplos revisados pelo owner, dimensão `NOT_ASSESSED`, revisão humana e métricas de concordância.
- **Aprovador:** owner — pendente.
