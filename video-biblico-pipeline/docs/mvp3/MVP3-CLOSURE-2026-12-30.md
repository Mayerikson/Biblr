# Encerramento do MVP 3 e aprendizados

> **Reaberto no mesmo dia, só para os salmos desenhados** (FD-037): ver [SALMOS.md](SALMOS.md). O resto deste encerramento continua valendo.

Data: 30/12/2026. Decisão do fundador, efetiva quando ele integrar a PR que traz este registro. Segue o [modelo de relatório final do AVP](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/PROJECT-CLOSURE-REPORT-TEMPLATE.md).

**O MVP 3 termina como PARTIAL e é absorvido pelo MVP 7.** Ele entregou roteiro, storyboard e nove cenas com nota 4, mas não chegou a um vídeo completo aceito. O que faltava já faz parte do MVP 7, e continuar os dois repetiria trabalho.

Este documento só registra. Não autoriza código, gasto nem publicação.

## A. Identificação

| Item | Registro |
|---|---|
| Entrega | BIBLR-MVP3-ENGINE-001 |
| Início e pausa | 25/12/2026; pausada no mesmo dia (FD-017) |
| Encerramento | 30/12/2026 |
| Executor e revisão | Claude; `independent: false` |
| Objetivo no AVP | Um vídeo horizontal curto a partir de um tema, no estilo Atlas e com a voz Charon, parando só para o fundador aprovar roteiro e vídeo final |
| Objetivo maior no roadmap | Repetir o ciclo completo: pesquisar, produzir, publicar, medir e melhorar |
| Último estado integrado | PR #372, commit `4a76499` |
| Decisão do fundador | Na conversa com o Claude de 30/12/2026, aceitou encerrar o MVP 3 como absorvido pelo MVP 7 |

## B. Planejado e realizado

| Item | Planejado | Realizado |
|---|---|---|
| Sessões | 15 (00 a 14) | 9 (00 a 08). 02 e 03 ficaram PARTIAL; 09 a 14 NOT_STARTED |
| Vídeo | Completo, com voz, som e legenda | Nove cenas mudas, 55,0 s, todas com nota 4 |
| Voz | Charon | Não gerada neste MVP |
| Publicação e medição | Uma publicação autorizada e dados reais | NOT_RUN |
| Prazo | Até 24/01/2027 | Encerrado antes, por decisão |
| Horas do fundador | Teto de 10 | UNKNOWN |
| Gasto | R$ 0 | R$ 0 registrado |

## C. Gates

| Gate | Situação | Evidência ou limite |
|---|---|---|
| Escopo aprovado | PARTIAL | Sessões 09 a 14 não feitas |
| Testes e regressão | PASS até a sessão 08 | [Checkpoint](sessions/CHECKPOINT-SESSAO-08.md); não repetidos neste encerramento |
| Integração e recuperação | PASS | A PR #413 informa cenas refeitas com o mesmo SHA-256 |
| Demonstração do tema ao vídeo final | NOT_RUN | Sem vídeo com som neste MVP |
| Direitos e segurança | PARTIAL | Uso comercial da Charon sem confirmação; crédito à Pleiades pendente |
| Limitações e continuidade | PASS | Seção G |
| Aceite do vídeo final | NOT_RUN | Só as cenas mudas receberam nota |
| Validação comercial | NOT_RUN | Nada publicado; procura não medida |

## D. Nota do processo

Proposta do Claude, feita depois do trabalho e sem critérios fixados no início. Confiança baixa. Falta a revisão do fundador.

| Dimensão | Peso | Nota (0 a 5) | Motivo |
|---|---:|---:|---|
| Escopo e aceite | 20 | 2 | 9 de 15 sessões; sem vídeo final |
| Qualidade | 20 | 3 | Nove cenas no mínimo exigido |
| Segurança e direitos | 15 | 3 | Sem gasto nem publicação; pendências registradas |
| Prazo e foco | 10 | 2 | Outra fase começou antes do som |
| Recursos | 10 | UNKNOWN | Horas não medidas |
| Valor entregue | 15 | 2 | Base reaproveitada, sem público |
| Aprendizado | 10 | 3 | Notas, recusas e causas registradas |

Cobertura: 90%. **Nota final: INDETERMINATE**, entre 45 e 55. Nota parcial: 50.

## E. O que aprendemos

| Pergunta | Resposta |
|---|---|
| O que deu certo | Animar por código, com dados da cena. Nove cenas chegaram à nota 4, a R$ 0, e podem ser refeitas |
| O que deu errado | O som ficou para o fim, e a entrega parou antes dele. Não houve vídeo completo para avaliar |
| O que repetir | Nota por cena, causa anotada e parada depois de duas notas abaixo de 4. Trava que recusa fato omitido, repetido ou inventado |
| O que não repetir | Abrir outra fase com a anterior sem um vídeo que se possa assistir |
| O que melhorar | Montar cedo uma versão simples com voz, som e legenda, e depois refinar |
| O que pioraria se ampliado | Mais sessões e relatórios antes de um vídeo completo |
| O que surpreendeu | Várias notas baixas vieram do corpo: passos, giro e gesto. No vídeo com som, já no MVP 7, a voz derrubou a nota para 3,2, mesmo com as cenas aprovadas |

### O que ainda não sabemos

- Se existe público e procura para o tema. Nenhum tema chegou à decisão "produzir".
- Se o motor faz outros temas sem cenas desenhadas à mão.
- Quantas horas do fundador custa cada vídeo.
- Como o vídeo fica em um celular real.

### Lições enviadas ao AVP

1. As cenas ficaram prontas, mas o vídeo com som não. **Quando sai a primeira versão completa para assistir?**
2. A Kokoro já tinha sido recusada no ICS e foi usada de novo na primeira versão do MVP 7. **Isto já foi testado ou recusado em outro projeto?**

As lições L2 e L3 do AVP já cobrem fases atropeladas e trabalho repetido.

## F. O que será reaproveitado

| Peça | Destino |
|---|---|
| `scripts/mvp3_atlas.py` e as nove cenas | Etapa 1 do MVP 7, já em uso na PR #413 |
| `vbp/story_facts.py` | Trava de fatos dos próximos roteiros |
| Sinais de mercado das sessões 02 e 03 | Etapa 6. Os dados do YouTube vencem em 19/01/2027 |
| Critérios da sessão 11 | [Checklist de qualidade do MVP 7](../mvp7/MVP7-PRODUCT-SCOPE.md#checklist-de-qualidade-herdado-do-mvp-3) |
| 15 conversas separadas e relatórios longos | Não seguem |

## G. Para onde vai o que faltou

| Falta no MVP 3 | Destino |
|---|---|
| Sessões 09 e 10: áudio e montagem | Etapa 1 do MVP 7; segunda versão aguarda nota na PR #413 |
| Sessão 11: qualidade | Checklist do MVP 7 |
| Sessões 12 e 13: publicação e aprendizado | Etapa 4 do MVP 7 |
| Sessão 14: repetir o ciclo | Etapas 2 e 4 do MVP 7 |
| Celular, Windows, revisão teológica e crédito à Pleiades | Antes de publicar, no MVP 7 |
| Manifesto desatualizado nas cenas 2 a 9 | Só se o MVP 7 precisar; os dados aprovados estão em `evidence/s08-video/` |
| Regra da garrafa, que recusa verbos neutros | Sem data, por decisão anterior do fundador |
| Autorização da Charon para o episódio | Perde o objeto: o vídeo usa a VoxCPM2 |
| Branches `lab/mvp3-*` | Preservadas; não integrar |

Nenhum código, branch ou histórico foi apagado. O MVP 4 não muda.

**Próxima ação única:** o fundador assistir à segunda versão do vídeo da PR #413 e dar a nota.
