
# Research Retrieval Benchmark V1

## Objetivo

Medir a qualidade da recuperação documental do ResearchStore
utilizando um conjunto controlado de consultas e evidências relevantes.

## Métricas

- Precision@K: proporção de resultados relevantes entre os K resultados.
- Recall@K: proporção das evidências relevantes recuperadas.
- MRR: posição do primeiro resultado relevante, em média recíproca.
- NDCG@K: qualidade do ranking considerando graus de relevância.

## Execução

```bat
python scripts\vbp.py research benchmark
```

## Resultado

O relatório padrão é salvo em:

workspace/reports/retrieval-v1.json

## Características

- Execução offline.
- Sem chamadas de LLM.
- Sem consumo de orçamento.
- Utiliza o ResearchStore existente.
- Avalia o corpus DSS001.
- Preserva as evidências originais.

## Limitação

O benchmark inicial utiliza somente cinco evidências
e cinco consultas. Seus resultados são uma linha de base,
não uma validação estatística abrangente.
