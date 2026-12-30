# OpenRouter Knowledge Benchmark — relatório experimental

**Data do experimento:** 4 de dezembro de 2026  
**Status:** evidência experimental; não constitui homologação de modelo nem release do produto  
**Escopo:** execução do Knowledge Engine sobre uma única evidência textual do episódio DSS001, com revisão cruzada entre dois modelos OpenRouter.

## Objetivo

Registrar os resultados observados no benchmark manual e preservar a distinção entre:
- sucesso de transporte e conclusão técnica da chamada;
- qualidade da extração de claims;
- revisão independente de atomicidade;
- cobertura das informações presentes na evidência;
- aprovação humana e homologação do resultado.

## Configuração observada

Foram executados dois modelos como candidatos, com revisão independente pelo outro modelo:

| Candidato | Revisor independente |
|---|---|
| `baidu/ernie-5.5-flash-preview:free` | `nvidia/nemotron-3.5-lightning:free` |
| `nvidia/nemotron-3.5-lightning:free` | `baidu/ernie-5.5-flash-preview:free` |

A evidência usada foi um único trecho da seção Introduction sobre a descoberta dos Manuscritos do Mar Morto, contendo duas ações coordenadas: entrada em uma caverna e descoberta de jarros com pergaminhos.

## Resultados observados

### Execução com ERNIE como candidato

- A execução e a revisão independente foram concluídas.
- Foram produzidas duas claims.
- O revisor Nemotron classificou ambas como `ATOMIC`.
- A revisão de cobertura identificou dois fatos e marcou ambos como `COVERED`.
- Não foram registrados fatos omitidos ou incertos nessa revisão.

### Execução com Nemotron como candidato

- A execução e a revisão independente foram concluídas.
- Foram produzidas duas claims.
- O revisor ERNIE classificou ambas como `COMPOUND`, pois entendeu que a oração contextual sobre a busca pela cabra acrescentava outro predicado verificável.
- A revisão de cobertura identificou dois fatos e marcou ambos como `COVERED`.
- Não foram registrados fatos omitidos ou incertos nessa revisão.

## Interpretação

O experimento demonstra que o fluxo executou extração, revisão cruzada e cobertura de evidências com os dois modelos. Também expõe uma divergência relevante de interpretação sobre atomicidade: os revisores não aplicaram o mesmo critério às claims que continham a oração contextual sobre a busca.

A divergência é útil como sinal de revisão e como caso de teste para refinamento dos contratos e prompts. Ela não permite concluir que um modelo é globalmente superior ao outro.

## Limitações

1. O benchmark cobre uma única evidência e duas claims; não representa avaliação estatística.
2. Os resultados são específicos aos modelos, versões e prompts usados na execução.
3. As respostas registram `human_review_required: true` e status de revisão humana pendente nas avaliações; portanto, não equivalem a aprovação editorial ou factual final.
4. A classificação de atomicidade depende da definição operacional adotada e precisa de casos de referência adicionais.
5. Não foram medidos aqui latência comparativa, custo real completo, estabilidade em múltiplas repetições ou desempenho em corpus amplo.

## Decisões e próximos passos

- Manter ambos os modelos como opções experimentais, sem declarar vencedor.
- Acrescentar casos de benchmark com orações subordinadas, qualificadores contextuais e ações coordenadas.
- Criar um conjunto de referência revisado por humanos para avaliar atomicidade e cobertura.
- Preservar a exigência de revisão humana antes de qualquer homologação.
- Converter verificações de integração em testes automatizados com transporte simulado; testes que chamam a API real devem permanecer como smoke tests manuais, explicitamente identificados.

## Proveniência

Este relatório consolida a saída local do benchmark de 4 de dezembro de 2026 (`result.json`, `peer_review.json` e `coverage_review.json` das duas execuções). Os artefatos brutos e respostas completas não são copiados para o repositório nesta PR, pois podem conter dados de execução, payloads extensos ou informações operacionais locais.
