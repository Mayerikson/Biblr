# Sessão 02 — complemento YouTube

Data: 25/12/2026. Entrega ativa: BIBLR-MVP3-ENGINE-001. Classificação: IN-SCOPE. Completa a [Sessão 02](SESSION-02-MARKET.md), integrada na PR #358.

**Status do complemento: PASS proposto, só na parte técnica.** A leitura pública do YouTube funcionou nos 30 temas. **A Sessão 02 continua PARTIAL:** faltam notícias (GDELT) e qualquer medida do público evangélico.

| Item | Valor |
|---|---|
| SHA inicial | `355695a` |
| SHA final | O do merge, se o Founder integrar |
| Autorização | Founder, 25/12/2026: YouTube Data API v3, somente leitura, dados públicos, chave no GitHub Secret |
| Coleta | 25/12/2026, 12:42 UTC, [execução 51786728371](https://github.com/Mayerikson/Biblr/actions/runs/51786728371) |
| Gasto | R$ 0 |
| Independência | `independent: false` |

## 1. Onde estão os dados

No pacote `youtube-sinais`, em *Artifacts* da execução acima. Ele some em **19/01/2027**.

- `youtube.html`: para ler. Vídeos por tema, com link, canal, data, duração, visualizações e inscritos.
- `youtube.json`: os mesmos dados, para a sessão 03.

O repositório é público, então quem tem conta no GitHub pode baixar o pacote enquanto ele existir. São dados que o YouTube já mostra a todos.

**Este relatório não traz números de vídeos de propósito.** O Git guarda tudo para sempre, e a política da API limita a guarda a 30 dias.

## 2. O que foi coletado

Duas buscas por tema, até 15 vídeos cada, com o nome do tema mais a palavra "bíblia":

1. Mais relevantes para o YouTube.
2. Publicados nos últimos 365 dias, na ordem de visualizações do YouTube.

| Uso | Resultado | Teto próprio | Cota diária |
|---|---:|---:|---:|
| Buscas | 60 de 60 | 70 | 100 |
| Outras unidades | 25 | 200 | 10.000 |

Voltaram 794 vídeos e 433 canais diferentes. Nenhuma lista veio vazia e nada foi recusado.

A API não informa quanto resta da cota. O programa conta antes de cada pedido, para no teto próprio e para na primeira recusa. Se a mesma chave for usada em outro lugar, esse uso não aparece aqui.

## 3. O que estes dados medem

| Medem | Não medem |
|---|---|
| Que vídeos o YouTube devolve para o tema, com região Brasil e idioma português | Quantas pessoas buscam o tema |
| Visualizações e inscritos públicos, como o YouTube informa | Origem, religião ou idade de quem viu |
| Data e duração | Retenção, receita ou se o vídeo é horizontal |

- Região e idioma orientam a busca, mas podem passar vídeos de outros países e línguas.
- Visualizações acumulam com o tempo: vídeo antigo leva vantagem.
- São 15 vídeos por lista, não o catálogo inteiro. Shorts podem aparecer.
- A palavra "bíblia" reduz homônimos e também deixa de fora vídeos que não a usam.

**Não verifiquei o conteúdo dos vídeos.** Este ambiente não consegue baixar o pacote. Conferi só a contagem de pedidos e de itens. A pertinência ao tema está NOT_RUN.

## 4. Regras do YouTube que afetam a sessão 03

Leitura técnica das [políticas da API](https://developers.google.com/youtube/terms/developer-policies), não parecer jurídico:

| Regra | Efeito |
|---|---|
| Guardar por no máximo 30 dias | Pacote temporário; nada no Git |
| Não agregar dados de canais de donos diferentes | Sem soma nem média entre canais |
| Não criar métrica derivada | Sem nota calculada com dados do YouTube |
| Não apresentar dados de outras fontes como do YouTube | Wikipédia e Trends ficam em quadro separado |

O [guia da própria política](https://developers.google.com/youtube/terms/developer-policies-guide) parece aceitar contas simples em alguns casos. Os dois textos não são claros juntos, então adotei o mais restrito.

**Consequência:** o YouTube não pode entrar numa nota automática de oportunidade. Na sessão 03 ele serve como evidência lida por uma pessoa, ao lado da nota das outras fontes. O código de oportunidade do Biblr já recusa métricas do YouTube na nota. Isso limita o objetivo de o sistema recomendar temas sozinho.

## 5. Segurança da chave

- Vem só da variável de ambiente do passo de coleta. Nenhum outro passo a recebe.
- Segue no cabeçalho do pedido, nunca no endereço. No log aparece como `***`.
- O programa recusa gravar dentro de uma pasta Git e só aceita busca, vídeos e canais.

Recomendado ao Founder: no Google Cloud, restringir a chave à YouTube Data API v3 e usar um projeto só para o Biblr.

## 6. Mudanças

- `scripts/youtube_signals.py`: leitura isolada das outras fontes. O repositório não tinha leitor da API de dados.
- `config/mercados/br-youtube-horizontal.toml`: seção `[youtube]` com buscas, tetos e prazo.
- `tests/test_youtube_signals.py`: chave fora de log e arquivo, tetos, recusa por cota e dados sem alteração.

Outro mercado usa o mesmo programa, com outro arquivo de perfil.

## 7. Verificação

- Suíte completa, Linux, Python 3.13: PASS, 2.127 testes e 183 subtestes.
- Coleta real: 60 de 60 buscas; 794 de 794 vídeos pedidos.
- CI: ver os checks da PR.

NOT_RUN: leitura dos vídeos, conferência da cota no Google Cloud, Windows, GDELT.

## 8. Riscos

| Risco | Tratamento |
|---|---|
| Pacote vence em 19/01/2027 | Fazer a sessão 03 antes, ou coletar de novo com autorização |
| O Claude não alcança o pacote | O Founder baixa e anexa `youtube.json` na conversa da sessão 03 |
| Muito resultado fora do tema | Ler antes de usar |
| Uso dos dados fora da política | Manter isolado, sem nota e sem Git |

A branch `lab/mvp3-s02-youtube` não deve ser integrada. Rollback: reverter a PR. A sessão 03 não foi iniciada.

**Próxima ação única:** o Founder revisa esta PR.
