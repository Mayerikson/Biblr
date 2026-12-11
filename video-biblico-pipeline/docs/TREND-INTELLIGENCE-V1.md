# Trend Intelligence V1

O módulo de descoberta editorial do Biblr usa o SQLite do workspace pelos contratos de `State`. A coleta, a importação e o relatório são comandos independentes das etapas de produção. Não há LLM, API paga, dependência nova, episódio automático ou publicação.

## Auditoria do PR #56

| Prioridade | Achado em `6835601` | Correção |
| --- | --- | --- |
| P0 | Nenhum achado crítico confirmado no escopo auditado. | — |
| P1 | CSV condensava observações diárias ou semanais no mês, sobrescrevia séries e confundia vazio com zero. | Datas preservadas, validação de todo o arquivo, conflito rejeitado e transação atômica. |
| P1 | Correspondência removia acentos, pontuação e caracteres de outros alfabetos, fundindo termos distintos. | NFC, caixa e espaços normalizados. Identidade original, diacríticos, alfabetos e pontuação preservados. |
| P1 | Snapshot e itens podiam ficar inconsistentes após falha, e janela de rede mantinha transação aberta entre mercados. | Rede antes da transação por mercado, rollback isolado, deduplicação transacional e checagem de consistência do relatório. |
| P2 | RSS vazio, XML estranho e códigos inexistentes podiam parecer coleta válida. Repetir payload em outro horário gerava cópia. | Validação RSS, ISO alpha-2, limite de bytes, sem DTD, redirecionamentos negados e identidade por conteúdo e mercado. |
| P2 | Ranking dava bônus-base a um só mercado, duplicava sinais de notícias e combinava índices independentes. | Componentes com pesos explícitos e séries descritivas separadas por exportação e mercado. |
| P2 | Relatório anunciava mercados fixos; CLI ocultava sucesso parcial e podia sobrescrever JSON alheio. | Mercados observados, IDs e tempos de coleta, cobertura verificada, códigos de saída distintos e saída atômica com proteção de arquivos. |
| P3 | Cobertura, origem, regras de correspondência e tratamento de erros estavam pouco documentados. | Contrato de entrada e critérios editoriais abaixo. |

A integração trouxe a `main` em `6d37130` por merge na branch do PR. O conflito ficou no bloco de imports de `vbp/cli.py` e foi resolvido mantendo Trend Intelligence, Diretor de Arte e os comandos já disponíveis de Voice Lab, Evidence, Research e Knowledge Engine. Nenhum arquivo editorial do DSS001 faz parte do diff do PR contra a base.

## Fontes e armazenamento

- **Atual:** RSS público Trending Now do Google Trends, `https://trends.google.com/trending/rss?geo=BR`. BR, US, GB, CA, AU, IN e JP por padrão. Cada mercado bem-sucedido é salvo atomicamente. O payload é identificado por SHA-256 por mercado. Nova leitura do mesmo payload atualiza a referência à observação sem duplicar itens. Uma falha mantém a última leitura bem-sucedida, cuja data consta no relatório. Até 32 mercados por execução, 2 MB por resposta e timeout padrão de 20 s. A cobertura depende da disponibilidade de cada mercado no RSS.
- **Histórico:** exportação manual da interface oficial do Google Trends em `https://trends.google.com/trends/explore`. Selecione o mercado e use um intervalo que cubra o período necessário. Prefira uma exportação mensal única por termo e mercado ao estudar recorrência. O sistema preserva dias ou meses, a grafia original, o cabeçalho exportado e o hash do arquivo. Dados legados permanecem no banco. Linhas sem procedência verificada aparecem na contagem de legado e ficam fora da série até uma importação compatível. Conflitos com observações anteriores exigem revisão da fonte.
- A coleta mantém a data da observação e o conteúdo original identificado, inclusive em reexecuções. O relatório usa uma leitura consistente do SQLite e um único snapshot por mercado. O hash e a URL permitem rastrear a origem, mas o sistema não arquiva o RSS bruto.

## Importação CSV

Use UTF‑8 com ou sem BOM, até 10 MB, 100 termos e 250 mil observações. Aceita vírgula, ponto e vírgula ou tabulação. O cabeçalho deve começar com `Month`, `Week`, `Day`, `Date` ou equivalente em português. Linhas iniciais de categoria e linhas vazias são aceitas. Sufixos de mercado reconhecidos, como `Ancient Rome: (Brazil)`, devem corresponder a `--geo`. Outros qualificadores permanecem parte do termo.

Prefira datas ISO `YYYY-MM` ou `YYYY-MM-DD`. Datas numéricas com barras só são aceitas quando a interpretação é inequívoca. O índice vai de 0 a 100. Valores vazios, `-`, `NA`, `N/A` e `null` são ausências contabilizadas, sem criar observações. `<1` preserva a categoria abaixo do limite e usa 0,5 como ponto médio meramente descritivo. Zero informado permanece zero. Se uma linha for inválida, a importação falha integralmente, indicando a posição ou o período em conflito. Importar novamente o mesmo conteúdo preserva observações e procedência. Sobreposições idênticas preservam a primeira origem registrada.

## Ranking editorial

| Componente | Regra | Máximo |
| --- | --- | --- |
| Diversidade internacional | 10 por mercado internacional distinto além do primeiro | 40 |
| Presença no Brasil e no exterior | 20 quando ambos estão presentes | 20 |
| Recorrência histórica | 30 × fração de meses-alvo com interesse registrado acima de zero, na melhor série elegível | 30 |
| Notícias distintas | 2 por URL distinta, deduplicada por domínio e caminho, até cinco | 10 |

Uma série elegível tem pelo menos três anos anteriores ao alvo, com observação mensal do mês-alvo, no mesmo mercado presente no RSS e na mesma exportação verificada. Amostras diárias ou semanais são descritivas. Cada ano pesa igual na média da sua série. Se houver múltiplas séries, consulte as médias individuais. Ausência ou cobertura insuficiente é mostrada separadamente do zero observado. O tráfego aproximado do RSS é exibido por mercado e não entra na soma. O índice histórico expressa interesse relativo ao recorte exportado. A pontuação ordena sinais preliminares e não prevê visualizações.

### Revisão editorial

Confirme a atualidade do snapshot, relevância para o público brasileiro, identidade do termo, cobertura e comparabilidade da série. Confira fontes originais das notícias antes de usar qualquer afirmação. Examine cada candidato com o gate editorial existente.

## Uso e erros

```console
python scripts/vbp.py trends collect --geo BR --geo US
python scripts/vbp.py trends import-history --file ancient-rome.csv --geo BR
python scripts/vbp.py trends report --target-month 2027-01 --limit 10
python scripts/vbp.py trends status
```

Somente `collect` acessa a rede. Saídas da CLI: **0** sucesso, **1** falha total da coleta ou erro de E/S/SQLite, **2** argumento ou dados inválidos, **3** sucesso parcial por mercado e **4** relatório sem snapshots utilizáveis. O relatório sem dados não grava arquivo. A saída padrão fica em `workspace/reports/`; `--output` aceita arquivo JSON novo ou relatório de tendências existente. Não é necessário coletar novamente para importar, consultar status ou gerar um relatório de snapshots já armazenados.

## Evidências de verificação

- Baseline `6835601`: 7 testes existentes passaram. Nas 11 regressões selecionadas, 9 falharam e 2 passaram, confirmando problemas de RSS, idempotência, CSV, identidade de termos e cobertura.
- Resultado posterior: 35 testes do Trend Intelligence e 421 na suíte completa, com sockets bloqueados e RSS simulado. A sondagem do RSS oficial para BR e US foi bloqueada pelo proxy HTTP 403. A validação de conteúdo com coleta real segue pendente.
- O check do primeiro push após o merge da base detectou espaços e linhas em branco já presentes na main, no intervalo entre o antigo head do PR e o novo. O diff do PR contra a main passou em `git diff --check`. Os documentos herdados ficaram preservados.
- Limitações para homologação: séries históricas importadas dependem do recorte e da preparação humana. Paridade com exportações reais ainda não verificadas nesta rodada e cobertura mundial do RSS segue fora da garantia de V1.

`independent: false`
