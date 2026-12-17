# ADR-019 — Benchmark de modelos antes de adoção

- **Status:** APROVADA PARA EXPERIMENTO — benchmark isolado; promoção de modelo continua pendente de resultados e aprovação do owner.
- **Data:** 2026-12-07.
- **Contexto:** o Biblr usa adaptadores e configuração de provedores. Novos modelos e serviços são anunciados continuamente, mas nome, tamanho ou benchmark externo não demonstram adequação às tarefas reais do pipeline.
- **Problema:** adotar um provedor sem comparar qualidade, custo, latência, limites, privacidade e compatibilidade pode aumentar lock-in e custo operacional.

## Opções

1. Adotar imediatamente cada modelo promissor.
2. Manter apenas os provedores atuais sem avaliação de alternativas.
3. Usar benchmark versionado e reproduzível antes de qualquer promoção.

## Decisão

Adotar a opção 3. Nenhum modelo novo se torna dependência padrão ou substitui o atual sem benchmark representativo do Biblr e aprovação do owner.

O benchmark registra tarefa e conjunto de avaliação versionado, modelo, provedor e parâmetros, hash do prompt, saída e resultado, avaliador, latência, falhas, retries, intervenção humana, custo estimado separado de custo informado pelo provedor, e política de dados, retenção, licença e restrições comerciais.

## Candidatos

O experimento sintético usa os identificadores listados no MODEL-BENCHMARK-RUNBOOK.md. Identidade, disponibilidade, documentação oficial, API, preço, limites, licença e condições de uso precisam ser verificados novamente antes de cada execução. Identificadores :free não comprovam custo zero.

## Controles de execução

- O harness é offline por padrão; chamada externa exige --execute.
- A execução real exige manifesto local de preços BRL, fonte, horário de verificação e validade; também exige revisão vigente de documentação, API, licença, política de privacidade, tratamento de dados e termos comerciais.
- Preço ausente, vencido ou desconhecido bloqueia o modelo.
- Custo zero exige base documental explícita.
- Budget reserva chamada, tokens estimados e custo antes de cada requisição.
- Teto padrão de custo: R$ 0; limite absoluto de 9 chamadas e sem retries.
- Fixtures sintéticas; nenhuma evidência privada de DSS001 é enviada.
- Resultados não alteram llm.cadeia nem promovem modelos automaticamente.

## Consequências

A comparação será orientada por tarefa, não por pontuação geral opaca. O benchmark pode ser executado offline em CI; chamadas reais ficam separadas dos testes unitários. Resultados externos publicados não substituem teste próprio. A revisão humana permanece obrigatória e nenhuma pontuação compensa falha factual, ética, de direitos ou de privacidade.

## Critério de revisão

Revisar esta ADR quando houver relatório reproduzível, mudança de termos/preços ou necessidade concreta de novo provedor.

- **Risco:** benchmark pequeno ou enviesado pode favorecer um modelo.
- **Mitigação:** casos fixos, diversidade de tarefas, avaliação humana amostral e publicação das limitações.
- **Aprovador:** owner — pendente.
