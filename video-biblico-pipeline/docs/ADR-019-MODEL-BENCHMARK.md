# ADR-019 — Benchmark de modelos antes de adoção

- **Status:** `PROPOSTA` — aguarda revisão/aprovação do owner.
- **Data:** 2026-12-07.
- **Contexto:** o Biblr usa adaptadores e configuração de provedores. Novos modelos e serviços são anunciados continuamente, mas nome, tamanho ou benchmark externo não demonstram adequação às tarefas reais do pipeline.
- **Problema:** adotar um provedor sem comparar qualidade, custo, latência, limites, privacidade e compatibilidade pode aumentar lock-in e custo operacional.

## Opções

1. Adotar imediatamente cada modelo promissor.
2. Manter apenas os provedores atuais sem avaliação de alternativas.
3. Usar benchmark versionado e reproduzível antes de qualquer promoção.

## Decisão proposta

Adotar a opção 3. Nenhum modelo novo se torna dependência padrão ou substitui o atual sem benchmark representativo do Biblr e aprovação do owner.

O benchmark deve registrar:
- tarefa e conjunto de avaliação versionado;
- modelo, versão, provedor e parâmetros;
- prompt/template e hash do caso;
- saída, resultado e avaliador;
- latência, falhas, retries e intervenção humana;
- custo estimado separado de custo faturado/medido;
- política de dados, retenção, licença e restrições comerciais.

## Candidato “Amazon Ergo”

A menção ao nome “Amazon Ergo” em material de referência é tratada apenas como pista de pesquisa. Identidade exata, disponibilidade, documentação oficial, API, preço, limites, licença e condições de uso ainda precisam ser confirmados. Até essa verificação, o status é `NOT_VERIFIED` e não há decisão de integração.

## Consequências

- A comparação será orientada por tarefa, não por uma pontuação geral opaca.
- OpenRouter e os adaptadores já presentes permanecem como baseline até evidência contrária.
- O benchmark deve ser executável offline quando possível; chamadas pagas ficam explicitamente habilitadas, limitadas por Budget e separadas dos testes unitários.
- Resultados externos publicados não substituem teste próprio.

## Critério de revisão

Revisar esta ADR quando houver relatório reproduzível, mudança de termos/preços ou necessidade concreta de novo provedor.

- **Risco:** benchmark pequeno ou enviesado pode favorecer um modelo.
- **Mitigação:** casos fixos, diversidade de tarefas, avaliação humana amostral e publicação das limitações.
- **Aprovador:** owner — pendente.
