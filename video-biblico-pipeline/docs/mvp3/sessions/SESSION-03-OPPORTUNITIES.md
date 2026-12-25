# Sessão 03 — OPPORTUNITIES

Data: 25/12/2026. Entrega ativa: BIBLR-MVP3-ENGINE-001, ACTIVE no AVP (`e781eba`). Classificação: IN-SCOPE.

**Status: PARTIAL.** Os dois modos funcionam com a mesma regra e dão uma decisão com motivo. A demanda por vídeo continua sem medida, então nenhum tema recebe "produzir".

| Item | Valor |
|---|---|
| SHA inicial | `a6632d4` (`main`, com a PR #359 integrada) |
| SHA final | O do merge, se o Founder integrar |
| Mercado | YouTube horizontal, Brasil, pt-BR, evangélicos adultos |
| Coleta nova | Nenhuma |
| Gasto | R$ 0 |
| Independência | `independent: false`: o Claude escreveu a lista de temas, a leitura, a regra e este relatório |

## 1. Decisão proposta

**Testar Paulo de Tarso, com o recorte de uma única viagem.** É indício de interesse, não demanda comprovada.

- **A favor:** maior leitura constante dos 30 temas (296,5 por dia, contra 223 do segundo) e história que anda pelo mapa, como o Atlas pede.
- **Contra:** Wikipédia não é YouTube; a concorrência tem canais grandes; uma viagem por mar pede cenas que o Atlas ainda não tem.
- **Se a prioridade for o menor esforço:** Moisés, no recorte da travessia do mar, porque as seis cenas do teste do G0 já existem. A leitura alta é do artigo "Moisés"; o da travessia tem só 17 por dia.

O público evangélico só orientou a lista de temas. **Nenhuma fonte mede religião ou idade.**

## 2. Ranking

Temas com a decisão "testar". Fonte da leitura: Wikimedia, Wikipédia em português, outubro e novembro de 2026, coletado em 25/12/2026. O número é a menor das duas medianas mensais.

| Ordem | Tema | Leitura por dia | Diferenciação (hipótese) | Esforço | Risco |
|---:|---|---:|---|---|---|
| 1 | Paulo de Tarso | 296,5 | Uma viagem no mapa; vi mais biografias e cartas do que viagens | Médio; pede navio | Médio: vida longa; o martírio vem da tradição |
| 2 | Moisés | 134,5 | A vida em mapa | Menor, só no recorte da travessia | Médio: rota e data discutidas |
| 2 | Abraão | 131 | De Ur a Canaã em até 60 s | Médio; roteiro de Gênesis 12 já testado na sessão 01 | Baixo no recorte do chamado |
| 4 | Jericó | 73,5 | A travessia do Jordão e as sete voltas | Médio | Médio: guerra e arqueologia discutida |
| 5 | Arca da Aliança | 61 | De Siló a Jerusalém | Médio | Médio: o tema atrai especulação |
| 6 | José do Egito | 59,5 | De Canaã ao Egito | Médio | Baixo; pede recorte |

- **Moisés e Abraão estão empatados.** Com a mediana dos 61 dias juntos, Abraão passa à frente (138 contra 137).
- **José e Arca da Aliança estão no limite.** O corte é 59, o meio do grupo de 29 temas com sinal válido.
- **Não sei (16 temas):** entre eles Salomão (223) e Davi (154), que têm leitura alta e falta de recorte para o mapa.
- **Não produzir agora (5):** Nascimento de Jesus e Reis Magos, de Natal; Crucificação, Ressurreição e Última Ceia, de Páscoa.
- **Não produzir (4):** Dez Mandamentos, Jó, Dez Pragas e Ester. Vale para o estilo Atlas, não para sempre.

A lista completa, com concorrência e pertinência de cada tema, sai do comando da seção 5.

**Candidatos fora dos 30, não validados:** Raabe, Eliseu, Samuel, Rainha de Sabá, Ezequiel e Enoque. Vi esses nomes ao ler as listas do YouTube. Não têm sinal nem avaliação. A lista do país e as buscas em alta não trouxeram nenhum candidato.

## 3. Temas do Founder

O Founder citou dois assuntos para o tema 1, sem escolher; avaliei ambos. O tema 2 é Neemias.

| | Paciência de Jó | Apocalipse | Neemias |
|---|---|---|---|
| **Decisão** | **Não produzir no Atlas** | **Não sei** | **Não sei** |
| Demanda | Não medida. Indício fraco: 34 leituras por dia, no artigo "Livro de Jó" | Não medida. O sinal guardado é do artigo errado, o do conceito geral | Não medida. Tema nunca coletado |
| Concorrência | Forte: Bíblia narrada, pregações e podcasts | Muito forte: Bíblia narrada, estudos e fim dos tempos | Desconhecida |
| Diferenciação | Fraca: a força está no diálogo e no sofrimento | Só o recorte das sete igrejas tem mapa | Boa: de Susã a Jerusalém e a volta da muralha |
| Esforço | Não estimado; o estilo não serve | Alto | Médio |
| Risco | Médio: luto e promessa de recompensa | Alto: interpretações divergentes | Baixo |
| Incerteza | Alta | Muito alta | Muito alta |
| O que mudaria | Outro estilo visual aprovado | Coletar o artigo certo e aprovar o recorte | Uma coleta autorizada, a R$ 0 |

Neemias é o que mais combina com o Atlas entre os três. Falta só o dado.

## 4. A regra

A mesma função decide nos dois modos, nesta ordem:

1. Tema de Natal ou Páscoa: não produzir agora.
2. História sem percurso para o Atlas: não produzir.
3. Sem sinal válido: não sei.
4. Leitura constante abaixo do meio do grupo: não sei.
5. Só funciona com recorte: não sei.
6. Passou em tudo: testar.

A ordem dentro de "testar" é a da leitura. Esforço e risco aparecem ao lado, sem peso escondido. **A regra é proposta minha e não foi calibrada com resultado de vídeo.**

A pontuação existente do Biblr continua mandando na nota. Ela exige demanda e público, e hoje só recebe atenção: 15% do peso. Por isso responde "dados insuficientes" para todos, e eu não criei uma nota paralela.

## 5. Como usar

```
python scripts/theme_opportunities.py recomendar --mercado br-youtube-horizontal --data 2026-12-25
python scripts/theme_opportunities.py avaliar --mercado br-youtube-horizontal --data 2026-12-25 --tema "Neemias"
```

Com `--youtube youtube.json`, mostra na tela um quadro separado, com a fonte e as linhas na ordem do YouTube. Ele não altera a decisão, não grava nada e recusa dados vencidos.

## 6. Evidências e contraevidências

- **Sinais guardados:** refeitos sem rede; resultado idêntico ao arquivo da sessão 02.
- **Sazonalidade:** em dezembro, a leitura de Reis Magos foi 3,7 vezes a de outubro e novembro; a de Nascimento de Jesus, 3 vezes. Dez Mandamentos e Davi e Golias caíram pela metade.
- **Contra todos os temas:** nenhum entrou nos mais vistos do Brasil em 28 dias. Isso significa abaixo do corte, não zero interesse.
- **Leitura mundial:** o número inclui Portugal e outros países.
- **Buscas em alta:** nenhuma das 10 era bíblica, em pleno Natal.

### YouTube: o que li

Li título, canal, data e duração nas 60 listas do anexo. **Não assisti a nenhum vídeo** nem li descrições ou comentários. Os números ficam fora deste arquivo por causa da política da API.

| Pertinência | Temas |
|---|---|
| Boa (11) | Abraão, Dez Pragas, Davi e Golias, Jó, José, Mar Vermelho, Paulo, Reis Magos, Rute, Salomão, Sansão |
| Parcial (18) | Os demais, exceto o da linha abaixo |
| Ruim (1) | Templo de Salomão: confunde com o templo de uma igreja em São Paulo |

- As listas por relevância são, em geral, sobre o tema.
- As listas recentes trazem muito vídeo infantil, em espanhol ou em inglês. Servem pouco para adultos no Brasil.
- **Correção à sessão 02:** a lista recente deveria ter só vídeos dos últimos 365 dias. Em sete temas veio também vídeo mais antigo: Apocalipse, Davi e Golias, José, Nascimento, Ressurreição, Sodoma e Última Ceia.
- Título não revela se o vídeo usa mapa animado. Por isso, a diferenciação é hipótese.

## 7. Reuso e mudanças

| Reaproveitado | Uso |
|---|---|
| `vbp/editorial_opportunity.py` | Nota, recusa do YouTube e viabilidade, sem alteração |
| Códigos de decisão de `EDITORIAL-OPPORTUNITY-AND-EXPERIMENT-INTELLIGENCE-001.md` | "Testar", "aguardar", "pesquisar mais" |
| `data/mercados/` da sessão 02 | Sinais, sem alteração |

**Lacuna comprovada.** Rodei o painel existente (`market_opportunities`) com os sinais reais. Ele só lista as 10 buscas em alta, nenhuma bíblica. Para Neemias, Paulo e Jó, respondeu "pesquisar mais", com 0% de cobertura. Ele não lê a Wikipédia por tema.

| Novo | Para quê |
|---|---|
| `scripts/theme_opportunities.py` | Liga os sinais à pontuação e aplica a regra |
| `data/mercados/br-youtube-horizontal/2026-12-25/leitura.toml` | Leitura editorial de 31 temas, datada e editável |
| `tests/test_theme_opportunities.py` | Os dois modos, falta de dado, YouTube separado, outro mercado |

Nada em `vbp/` mudou. Rollback: reverter a PR.

## 8. O que impede o sistema de recomendar sozinho

1. **Não há medida de demanda por vídeo.** O YouTube não pode entrar em nota calculada.
2. **O público não é medido.** A pontuação exige essa dimensão.
3. **A leitura editorial é manual.** Encaixe, risco e concorrência foram escritos por mim, tema a tema.
4. **Tema novo não tem dado.** Neemias mostrou isso: cada tema novo exige uma coleta autorizada.
5. **A regra não aprendeu com nada.** Só os resultados de vídeos próprios, na sessão 13, permitem calibrá-la.

Hoje o sistema faz triagem. A recomendação ainda depende de leitura e do OK do Founder.

## 9. Verificação

- Suíte completa, Linux, Python 3.13: PASS, 2.133 testes e 183 subtestes.
- Os dois modos executados com os dados reais, inclusive os três temas do Founder.
- Busca por dados do YouTube nos arquivos da PR: nenhum número, título, canal ou link de vídeo.
- CI: ver os checks da PR.

NOT_RUN: vídeos assistidos, coleta de Neemias e do artigo certo do Apocalipse, comparação com o ano anterior, notícias (GDELT), Windows, avaliação do Founder sobre a leitura editorial.

## 10. Custos e esforço humano

R$ 0, sem pedido a fonte externa. O Founder respondeu a uma pergunta; o tempo dele não foi medido. O esforço de produção é estimativa qualitativa: nenhum tema novo foi produzido no Atlas.

## 11. Riscos e bloqueios

| Risco | Tratamento |
|---|---|
| Tratar "testar" como demanda provada | O comando repete o aviso em toda resposta |
| Minha leitura editorial estar errada | O Founder corrige `leitura.toml`; a decisão se refaz |
| O Atlas só conhece o Mar Vermelho | Sessões 06 a 08; vale para qualquer tema escolhido |
| Direito comercial da voz Charon | Continua pendente; bloqueia publicação, não o teste |
| Dados do YouTube vencem em 19/01/2027 | A cópia de trabalho foi apagada; o Founder apaga o anexo e o pacote dele até lá |

## 12. Aprovação

**PENDENTE.** A sessão 04 não foi iniciada. Nenhum título, roteiro ou miniatura foi produzido.

**Próxima ação única:** o Founder revisa esta PR e diz qual tema segue para a sessão 04.
