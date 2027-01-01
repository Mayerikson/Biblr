# Radar de temas

Compara países e idiomas toda semana e sugere **três temas seguros e uma aposta**. Não usa IA, não custa nada e não publica. Quem escolhe é o Founder.

## Como usar

- **Sozinho:** toda segunda, às 7h17 de Brasília, depois do merge na `main`.
- **Na hora:** GitHub → Actions → **Radar de temas** → Run workflow.
- **Onde ler:** GitHub → Releases → rascunho **Radar de temas**. A página também aparece na execução.

## Passar um tema ao motor

GitHub → Actions → **Radar de temas** → Run workflow. Preencha de um destes jeitos:

| Quero | numero | execucao | tema |
| --- | --- | --- | --- |
| Uma sugestão do radar | O número dela | O número no fim da página do radar | Vazio |
| Um tema meu | Vazio | Vazio | A frase |
| Rodar o radar de novo | Vazio | Vazio | Vazio |

Em cerca de um minuto sai o rascunho **Tema para o motor**, em Releases, com o `tema.json` e a frase para colar no [Motor MVP 7](../mvp7/MOTOR.md). O número da execução é obrigatório porque a mesma posição muda de tema a cada rodada.

- Sugestão para outro idioma é recusada: o motor só fala português.
- Tema digitado sai com filmagens, procura e risco **não conferidos**.
- Fora da `main` é ensaio, e `escolhido_em` fica vazio.

## Como escolhe

1. Mede a leitura de cada tema na Wikipédia de cada idioma, por milhão de visitas. Assim um idioma grande não ganha só pelo tamanho.
2. Compara a **posição** do tema lá e aqui, entre os que os dois idiomas têm. Forte é o terço de cima; fraco, a metade de baixo. Forte lá e fraco aqui: fazer em português. O contrário: testar uma versão no outro idioma.
3. Só sugere tema com pelo menos 6 filmagens livres no Wikimedia Commons.
4. Mostra se o tema está nas buscas em alta do Google em algum país.

| Grupo | Países |
| --- | --- |
| Seguro | Brasil, Estados Unidos, Reino Unido, Austrália, Índia, México, Espanha, Taiwan |
| Aposta | Japão, Coreia do Sul, Turquia, Indonésia |

Para mudar país, idioma, regra ou tema já feito, editar só `config/radar.toml`. A lista de animais fica em `config/mercados/br-youtube-animais.toml`.

**China:** fora. O YouTube é bloqueado lá, e o Baidu não oferece índice de buscas aberto. O chinês do radar vem da Wikipédia em chinês e das buscas de Taiwan.

## YouTube

Com `YOUTUBE_API_KEY` nos segredos do repositório, a execução guarda uma página separada com os vídeos mais vistos de cada tema por país. Ela **não entra na escolha**: a [política da API](https://developers.google.com/youtube/terms/developer-policies) proíbe criar métricas com esses dados e manda apagar em 30 dias. O arquivo some em 25.

Cada rodada busca só nos países do nosso idioma e do idioma sugerido: até 40 das 100 buscas gratuitas do dia. Em teste, o YouTube recusou antes de completar; nesse caso a página sai com o que chegou.

## O que ele não sabe

- Só compara os 30 animais da nossa lista. Não descobre animal novo: a lista de mais lidos por país foi testada e quase nunca traz animais.
- O acervo às vezes não responde. O tema fica fora naquela semana e a página diz qual.
- Leitura na Wikipédia não é procura por vídeo, e o idioma não é o país: o espanhol soma México, Espanha e outros.
- O nome do artigo varia. Em português, “Coruja” abre uma página com nome científico; em chinês, uma com nome popular. Isso pode distorcer a posição.
- As regras são proposta. Só os resultados dos nossos vídeos dizem se acertam.

## Próximos passos, em ordem

1. Depois de publicar, guardar CTR e retenção de cada tema sugerido e comparar com os escolhidos por gosto.
2. Novas listas de assunto, uma por vez. Música, anime, K-pop e novela atraem público, mas usam obra de terceiros: exigem fatos e desenho próprio, sem trecho, foto ou música original.
3. Buscas de outros países com API oficial: Naver (Coreia) e Yandex Wordstat (Rússia). Falta conferir custo e cadastro.

## Folha de quadros de um tema

Serve para qualquer assunto. Em **Run workflow**, preencha só **buscas**, separadas por ponto e vírgula:

- `pt:arco-íris` avisa que a busca está em português; `rainbow`, sem nada, é inglês.
- `categoria:Videos of rainbows` lê a categoria do Wikimedia Commons, que responde mesmo com a busca ocupada.
- **amostra**: `10` conta tudo e abre só dez vídeos. Vazio, abre todos até o limite de cada fonte.
- `pagina:https://...` reabre uma filmagem escolhida, com até 60 quadros: serve para tirar dúvida e ver se ela ainda existe. Não misturar com busca na mesma rodada.

Sai um rascunho com a folha, os quadros e a tabela por fonte. Uma fonte que cai aparece como **CAIU** e "não sei", nunca como zero. Nenhum vídeo é guardado.

| Fonte | Chave | Regra |
| --- | --- | --- |
| Wikimedia Commons, NASA | Não | Domínio público, CC0 e CC BY |
| Internet Archive | Não | Só o que veio do Flickr, com a licença lida na ficha de cada item |
| Pixabay | `PIXABAY_API_KEY` | [Licença](https://pixabay.com/service/license-summary/) e [termos](https://pixabay.com/service/terms/), lidos em 31/12/2026: uso comercial dentro do nosso vídeo, sem crédito obrigatório; proibido distribuir o clipe solto ou copiar em massa. Quatro buscas por tema, até 40 vídeos abertos, resposta guardada por 24 horas |
| Coverr, opcional | `COVERR_API_KEY` | Exige o crédito "Videos by Coverr". Nunca testado com chave |
