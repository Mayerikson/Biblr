# Global Topic Intelligence V1

## Objetivo

Unificar, em uma visão determinística e sem custo de inferência, três sinais existentes: tendências do Google Trends, entradas dos feeds RSS/Atom monitorados e evidências do Research Store.

## Fluxo

1. Lê o ranking atual do Trend Intelligence.
2. Restringe feeds de alerta ao perfil editorial ativo selecionado.
3. Pesquisa evidências no Research Store usando o mesmo namespace editorial.
4. Associa entradas de alerta por correspondência normalizada de título.
5. Produz relatório de triagem com cobertura e estados de verificação.

## Contrato

- Somente leitura sobre tendências, alertas e evidências existentes.
- Sem coleta de rede, LLM, geração de roteiro, criação de episódio, mídia ou publicação.
- Não atribui aprovação automática a fontes ou afirmações.
- Evidência não verificada continua identificada como UNVERIFIED.
- Perfis inativos/draft são recusados.
- O score do Trends não é recalculado nem tratado como previsão de audiência.
- Correspondência de alertas é heurística simples por título; não representa independência de fontes.

## CLI

```bat
python scripts/vbp.py topics report --profile biblr-biblical --target-month 2027-01 --limit 10
```

O comando lê o estado local e imprime JSON. Ele não faz chamadas externas nem consome orçamento de LLM.

## Interpretação

- `prioritize_for_human_review`: tendência com evidência de pesquisa e pelo menos um alerta correspondente.
- `research_coverage_available`: evidência encontrada, sem alerta correspondente.
- `alert_signal_only`: alerta correspondente, sem evidência recuperada.
- `trend_signal_only`: apenas sinal do Trends.

Todas as disposições são triagem, nunca aprovação editorial.
