# Sessão 02 — MARKET

Data: 25/12/2026. Entrega ativa: BIBLR-MVP3-ENGINE-001, ACTIVE no AVP (`e781eba`). Classificação: IN-SCOPE.

**Status: PARTIAL.** Há sinais reais, datados e guardados para o mercado aprovado. Faltam três coisas: notícias (a GDELT recusou o pedido), dados do YouTube (exigem chave) e qualquer medida do público evangélico.

| Item | Valor |
|---|---|
| SHA inicial | `16f5ee7` (`main`, com a PR #357 integrada) |
| SHA final | O do merge, se o Founder integrar |
| Mercado | YouTube horizontal, Brasil |
| Idioma | Português do Brasil |
| Público | Evangélicos adultos |
| Coleta | 25/12/2026, 12:21 UTC, [execução 51784255587](https://github.com/Mayerikson/Biblr/actions/runs/51784255587) |
| Gasto | R$ 0 |
| Independência | `independent: false`: o Claude escreveu a lista de temas, o código e este relatório |

O perfil chegou com os campos no formato "ex.:". O Founder confirmou os três valores acima em 25/12/2026.

> **Complemento de 25/12/2026:** o Founder autorizou depois a API do YouTube. Ver [SESSION-02-YOUTUBE](SESSION-02-YOUTUBE.md). O texto abaixo é o da coleta original.

## 1. Conclusão

1. **A base está pronta para a sessão 03, mas é fraca.** Ela mostra leitura de artigos da Wikipédia em português. Não mostra procura por vídeos.
2. **Nenhum dos 30 temas apareceu entre os artigos mais vistos no Brasil** nos 28 dias coletados. Isso quer dizer "abaixo do corte da lista", não "zero interesse".
3. **O Natal distorce a janela.** Nascimento de Jesus e Reis Magos sobem em dezembro; vários outros temas caem.
4. **Nenhuma das 10 buscas em alta do momento era bíblica**, mesmo no dia de Natal.
5. **Não há prova de demanda.** Nada aqui diz qual tema produzir.

## 2. Cobertura

| Fonte | O que mede | O que não mede | Respostas | Confiança |
|---|---|---|---:|---|
| Wikipédia em português, por artigo | Visualizações diárias por pessoas, 26/09 a 24/12 | País, religião, idade, busca, vídeo | 30 de 30 | Média para leitura; baixa para vídeo |
| Mais vistos no Brasil (Wikimedia) | Artigos mais vistos por quem acessa do Brasil, 26/11 a 23/12 | O que ficou fora da lista; religião; vídeo | 28 de 28 | Média para o topo; nula para os 30 temas |
| Buscas em alta (Google Trends) | Termos em alta no Brasil no momento da coleta | Volume exato, buscas estáveis, buscas no YouTube | 1 de 1 | Baixa: uma foto de um feriado |
| Notícias (GDELT) | Notícias de veículos brasileiros sobre o tema | Interesse do leitor | **0 de 11** | Nenhuma |
| YouTube | — | — | não pedido | Nenhuma |

- **GDELT:** o primeiro pedido voltou com HTTP 429, limite de uso. A fonte parou ali, sem insistir. Os outros dez não foram feitos.
- **YouTube:** a API exige chave. O Founder decidiu seguir sem ela nesta sessão.
- **Público:** nenhuma fonte separa religião ou idade. "Evangélicos adultos" orientou a lista de temas e só isso.
- **Lista do país:** traz só artigos com mais de 1.000 visualizações no dia; vieram de 85 a 234 por dia, de todos os idiomas.

## 3. Sinais observados

### Leitura por artigo na Wikipédia

Mediana de visualizações por dia. **Ordem da lista de coleta, não é ranking.** Inclui leitores de Portugal e de outros países.

| Tema | Artigo | Out. | Nov. | Dez. (até 24) | Pico |
|---|---|---:|---:|---:|---|
| Abraão | Abraão | 131 | 140 | 130,5 | 321 em 08/11 |
| Livro do Apocalipse | Apocalipse | 30 | 34,5 | 24,5 | 59 em 09/11 |
| Arca da Aliança | Arca da Aliança | 78 | 61 | 57 | 182 em 28/09 |
| Arca de Noé | Arca de Noé | 97 | 59 | 39,5 | 1863 em 29/09 |
| Crucificação de Jesus | Crucificação de Jesus | 71 | 82 | 101,5 | 165 em 06/12 |
| Daniel | Daniel | 71 | 58,5 | 50 | 140 em 17/12 |
| Rei Davi | David | 154 | 170 | 152,5 | 231 em 30/11 |
| Dez Mandamentos | Dez Mandamentos | 127 | 98 | 61 | 166 em 06/10 |
| Dez pragas do Egito | Dez pragas do Egito | 23 | 22 | 18,5 | 48 em 28/10 |
| Profeta Elias | Elias | 54 | 54,5 | 52 | 84 em 02/10 |
| Ester | Livro de Ester | 23 | 19 | 15 | 69 em 12/10 |
| Êxodo do Egito | Êxodo | 14 | 14 | 13,5 | 25 em 27/10 |
| Davi e Golias | Golias | 50 | 45 | 23,5 | 67 em 30/09 |
| Jericó | Jericó | 85 | 73,5 | 61,5 | 170 em 21/10 |
| Jó | Livro de Jó | 37 | 34 | 28,5 | 75 em 01/10 |
| Jonas | Jonas | 40 | 31 | 24 | 70 em 11/10 |
| José do Egito | José (filho de Jacob) | 70 | 59,5 | 64 | 128 em 27/09 |
| Travessia do Mar Vermelho | Travessia do Mar Vermelho | 21 | 17 | 15,5 | 46 em 08/10 |
| Moisés | Moisés | 138 | 134,5 | 124 | 187 em 08/11 |
| Nascimento de Jesus | Nascimento de Jesus | 36 | 63 | 148 | 1193 em 24/12 |
| Paulo de Tarso | Paulo de Tarso | 299 | 296,5 | 255 | 431 em 08/11 |
| Reis Magos | Três Reis Magos | 64 | 134,5 | 320,5 | 819 em 24/12 |
| Ressurreição de Jesus | Ressurreição de Jesus | 25 | 27 | 29 | 42 em 27/09 |
| Rute | Livro de Rute | 24 | 20 | 18,5 | 43 em 22/10 |
| Rei Salomão | Salomão | 223 | 228 | 188,5 | 302 em 11/10 |
| Sansão | Sansão | 62 | 67,5 | 62 | 135 em 27/09 |
| Sodoma e Gomorra | Sodoma e Gomorra | 139 | 108,5 | 80 | 377 em 26/10 |
| Templo de Salomão | Templo de Salomão | 60 | 56 | 47,5 | 86 em 27/09 |
| Torre de Babel | Torre de Babel | 107 | 104,5 | 78,5 | 185 em 17/10 |
| Última Ceia | Última Ceia | 43 | 41,5 | 36 | 85 em 08/11 |

### Buscas em alta no Brasil

Fonte: Google Trends (https://trends.google.com), 25/12/2026, 12:21 UTC.

| Termo | Faixa informada |
|---|---|
| cybercab | 200+ |
| uol carros | 100+ |
| joão fonseca | 100+ |
| beto carrero | 100+ |
| o que abre dia 25 de dezembro | 200+ |
| situação de inundação próxima ao rio quaraí | 100+ |
| frente fria | 1000+ |
| bom dia 25 de dezembro | 100+ |
| gabriely miranda | 500+ |
| afogamento | 500+ |

### Mais vistos no Brasil

São 744 páginas diferentes em português em 28 dias, quase todas de futebol, TV, política e celebridades. As de tema religioso que encontrei na leitura da lista são ligadas a datas católicas: Imaculada Conceição (3 dias) e, com 1 ou 2 dias, Bárbara de Nicomédia, Luzia de Siracusa, Nossa Senhora das Graças e Nossa Senhora de Guadalupe. "Natal" apareceu em 1 dia.

## 4. Interpretação, separada dos fatos

- Os temas perenes têm leitura pequena e estável, de dezenas a poucas centenas por dia.
- A alta de dezembro em Nascimento de Jesus e Reis Magos é provavelmente sazonal. Sem o ano anterior, não dá para confirmar.
- Dois picos isolados não têm causa conhecida: Arca de Noé em 29/09 e Sodoma e Gomorra em 26/10.
- Leitura na Wikipédia pode vir de estudo escolar ou curiosidade. Não equivale a vontade de ver um vídeo.

**Contraevidência:** a ausência na lista do país e nas buscas em alta enfraquece a ideia de demanda grande e atual. Ela não a descarta, porque nenhuma das duas mede busca estável nem YouTube.

## 5. Limitações dos temas

- A lista de 30 temas foi escrita pelo Claude. Um tema bom que ficou fora não aparece aqui.
- **Apocalipse:** a coleta usou o artigo do conceito geral, não o do livro bíblico. O perfil foi corrigido para a próxima coleta; o número acima não serve para o livro.
- Nomes parecidos enganam: a busca por palavras na lista do país trouxe "Gabriel Jesus" e "Cristiano Ronaldo". A sessão 03 não deve usar `descobertos_na_lista_do_pais` sem leitura.

## 6. Reuso e o que é novo

| Reaproveitado | Uso |
|---|---|
| `vbp/source_ingestion.py` | Coleta e gravação no SQLite de Wikipédia, GDELT e Trends |
| `vbp/wikimedia_country_discovery.py` | Leitura dos mais vistos por país |
| `vbp/trend_intelligence.py`, `SafeWebFetcher`, `State` | RSS, acesso seguro e banco |

| Novo | Lacuna comprovada |
|---|---|
| `config/mercados/*.toml` | Não havia perfil por mercado; país, idioma e temas iam na linha de comando |
| `scripts/market_signals.py` | A coleta não esperava entre pedidos, não guardava as respostas e não buscava a lista do país |
| `data/mercados/` | O SQLite não é versionado; sem isto a sessão 03 teria de coletar de novo |

**Defeito encontrado com dados reais.** O leitor da lista do país recusava 27 dos 28 dias: a fonte dá a mesma posição a páginas empatadas e usa nomes curtos para três projetos. Foi corrigido sem novo pedido, a partir das respostas guardadas.

**Outro mercado:** basta outro arquivo em `config/mercados/`. Um teste simula o México sem mudar código. Só valem os 11 países que a coleta já conhece.

## 7. Como a sessão 03 usa estes dados

```
python scripts/market_signals.py resumir --mercado br-youtube-horizontal --data 2026-12-25 --banco workspace/s03.sqlite3
```

Refaz o SQLite e o resumo sem rede. Arquivos em `data/mercados/br-youtube-horizontal/2026-12-25/`:

- `sinais.json`: fatos por tema e cobertura.
- `respostas.jsonl.gz`: respostas das fontes, com SHA-256.
- `pedidos.json`: endereço, horário e resultado de cada pedido.
- `perfil.toml`: perfil exato usado na coleta.

Do Google Trends ficaram só termo, faixa e hora. Manchetes, links e fotos são de terceiros e não foram guardados.

## 8. Termos e autorizações

- **Wikimedia:** dados em CC0; pede identificação do cliente e pedidos em sequência. Cumprido.
- **Google Trends:** permite reuso com citação da fonte, sob os termos do Google. Citado acima.
- **GitHub Actions:** o repositório proíbe coleta real por ali. O Founder autorizou **uma** exceção em 25/12/2026, já usada. A regra continua valendo.

Isto é leitura técnica, não parecer jurídico.

## 9. Verificação

- Suíte completa, Linux, Python 3.13: PASS, 2.123 testes e 183 subtestes.
- Resumo refeito sem rede a partir das respostas guardadas: igual ao arquivo versionado.
- Artigos de Jonas, Elias, Daniel e Êxodo conferidos: tratam do assunto bíblico. A cópia lida era de abril de 2025.
- CI: ver os checks da PR.

NOT_RUN: GDELT, YouTube, comparação com o ano anterior, conferência manual dos demais artigos, Windows.

## 10. Custo e esforço

R$ 0. Foram 61 pedidos enviados, 60 com resposta, em cerca de um minuto. O Founder respondeu a duas rodadas de perguntas; o tempo dele não foi medido.

## 11. Riscos

| Risco | Tratamento |
|---|---|
| Escolher tema de Natal por causa da janela | Na sessão 03, olhar outubro e novembro à parte |
| Tratar leitura como demanda | Manter a confiança baixa em qualquer decisão |
| Sem sinal do YouTube, a plataforma aprovada fica às cegas | Decidir sobre a chave gratuita antes ou durante a sessão 03 |
| Nova coleta depende de rede liberada | Pedir autorização de novo, ou rodar no computador do Founder |
| `biblr-biblical.json` descreve um público mais amplo | Conciliar com "evangélicos adultos" na sessão 04 |

## 12. Aprovação

**PENDENTE.** A sessão 03 não foi iniciada. A branch `lab/mvp3-s02-market` não deve ser integrada. Rollback: reverter a PR.

**Próxima ação única:** o Founder revisa esta PR e decide se aceita o PARTIAL.
