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

## Tema da semana

Uma página só, trocada todo dia às 8h43: **FAZER, TESTAR e RESERVA**. Decisão do Founder, 01/01/2027: **tema quente sempre primeiro; sem quente que sirva ao canal, entram as ideias.**

1. O que está em alta hoje e o modo quente respondeu "faça".
2. As épocas de `config/epocas.toml`, da que vence antes: eclipse, volta às aulas, Páscoa. É o quente que dá para prever; a busca em alta só avisa quando já subiu.
3. As ideias recomendadas do Radar 2. A RESERVA é sempre uma ideia que não envelhece.

- **Prova em vídeo:** para cada tema, vídeos com 100 mil visualizações ou mais em canais de até 100 mil inscritos, em português, inglês e espanhol, pela API oficial. Os dois números vêm puros, lado a lado. **Não mudam a ordem**, porque a política da API proíbe nota própria e mistura com outra fonte. Quem lê e troca é uma pessoa ou o Claude.
- **Onde fica:** rascunho "Tema da semana" em Releases do Biblr, visível só a quem tem acesso. Os números são trocados a cada rodada e nunca passam de 30 dias.
- **Publicou uma época:** escrever `feito = true` nela. Ideia do Radar 2: `feito` no botão dele.
- **Limites:** `preparo_dias` é suposição. A busca lê 50 vídeos por idioma e ainda traz assunto vizinho. Gasta até 40 das 100 buscas diárias.

## Calendário

[O calendário da Turma do Polvo](../produto/CALENDARIO-TURMA-DO-POLVO.md) junta tudo em datas. Ordem: **quente confirmado, época com prazo, pergunta do mês certo, pergunta constante.** Duas constantes ficam na reserva. Quando um quente entra, o tema daquela data vai para a próxima livre.

- **Fila:** `config/calendario.toml`. O tema da semana usa as três primeiras constantes, antes das ideias soltas do Radar 2.
- **Horário:** vem do estudo em `config/horarios.toml`, pela duração do vídeo. Mudou o estudo, muda a página.
- **Tipo de procura:** `medir-procura.yml` lê dez anos de Wikipédia de cada pergunta. A Wikipédia inteira perde visitas, então o que vale é ir melhor ou pior que as outras perguntas.
- **Limite:** planeja, não produz nem publica. Ainda não lê os números dos vídeos sozinho: a ordem muda à mão, pela central de aprendizado do AVP.

## Sugerir canal

Uma vez por mês, no dia 2, `sugerir-canal.yml` procura prova para as ideias de `config/canais_ideias.toml`: vídeo do último ano, muito visto, em canal pequeno, em português, inglês e espanhol. A página fica no rascunho "Sugerir canal", das Releases.

- **Quem sugere:** o Claude lê, escolhe e defende um canal na central de aprendizado do AVP, mesmo fora do gosto do Founder. Ideia do Founder passa pela mesma prova.
- **Comparar países:** o que aparece lá fora e não aparece aqui é hipótese para testar, não certeza. Vale nos dois sentidos.
- **Cruzamento com peso, sem YouTube:** tamanho 35, constância 25, tendência 20, outros idiomas 10, em alta hoje 10. Os quatro primeiros vêm de dez anos de visitas da Wikipédia; o último, do Google Trends do país. Pesos em `config/canais_ideias.toml`; são proposta.
- **Um mercado por vez:** Brasil em português, Estados Unidos em inglês, Espanha e Argentina em espanhol. O Trends e a busca do YouTube são filtrados pelo país; a Wikipédia só separa por idioma.
- **Tipo de procura:** constante, sazonal (com os meses), vive de picos ou mudando. Copa e pandemia aparecem como picos e não puxam o tamanho.
- **YouTube ao lado, fora da conta.** A [regra de métricas](https://developers.google.com/youtube/terms/derived-metrics-policy) só permite nota própria depois de aceitar um termo extra, que não foi aceito. A prova pesa na leitura de quem recomenda, não na soma.
- **Limite:** a conta só compara as ideias da lista entre si, e cada uma é medida por quatro artigos escolhidos à mão. Visita à Wikipédia é interesse no assunto, não em vídeo; idioma não é país; visualização não é lucro.
- **Não abre canal.** Nenhum abre antes dos números dos quatro vídeos.

## Modo quente

Duas funções para qualquer assunto: **sugerir** até cinco temas em alta nos países do canal e **avaliar** um tema digitado. Sem IA, sem chave, e sem custo. **Ligado na Turma do Polvo** pelo Founder em 01/01/2027, dentro do [tema da semana](#tema-da-semana); desligado nos outros. O Radar 2 não muda.

**Como usar, depois do merge:** GitHub → Actions → **Radar, modo quente** → Run workflow. A resposta aparece na página da execução, que é pública, como o repositório.

| Quero | canal | tema | ensaio |
| --- | --- | --- | --- |
| Ver o que está em alta | `turma-do-polvo` | Vazio | Não marcar |
| Avaliar um tema | `turma-do-polvo` | O tema | Não marcar |

**Ligar um canal:** na ficha dele, em `config/quente/`, trocar `quente = false` por `true`. Só com decisão do Founder. **Canal novo:** copiar uma ficha e mudar assuntos, público, idioma, países e modo.

### A nota

Vai de 0 a 100 e é **estimativa**. Os pesos e os cortes, em `config/quente.toml`, são proposta: nenhum vídeo publicado os testou.

| Parte | Peso | De onde vem |
| --- | --- | --- |
| Interesse subindo | 35 | Estar nas buscas em alta do Google vale de 80 a 100. Na Wikipédia, 50 é estável, 75 é o dobro e 25 é a metade: três dias contra os nove anteriores. Vale o maior |
| Combina com o canal | 30 | A área do tema, reconhecida por palavras, e a nota dela na ficha |
| Dá tempo | 15 | Horas que o canal leva contra quanto o tema dura: um dia, uma semana ou qualquer época |
| É seguro | 20 | Nota da área e palavras proibidas ou delicadas no tema, no artigo e nas notícias |

- **Sem dado:** aparece "não sei", a parte sai da conta e a página diz quantas das quatro foram medidas. Sem saber se combina ou se é seguro, a nota inteira é "não sei" e a resposta é "espere".
- **Recusa vale mais que a conta:** impróprio para criança, já feito, fora do canal ou sem tempo é sempre "não faça", com nota de no máximo 30.
- **Faça:** 70 ou mais. **Não faça:** abaixo de 45. No meio, espere. Canal de modo quente espera enquanto o interesse não estiver subindo.
- **Só sugere** o que é "faça" e está subindo. Sem nenhum, diz "hoje não tem". Se uma fonte caiu e nada passou, diz que não sabe.

### O que ele não sabe

- O Google entrega só dez buscas por país, sobretudo futebol, política e famosos. Portugal não tem a lista da Wikipédia.
- A Wikipédia chega com dois dias de atraso. Notícia que só ela viu fica em "espere".
- Reconhece a área por palavras. Assunto fora da lista vira "não sei", e palavra de dois sentidos pode enganar.
- Não conhece datas futuras, como a do próximo eclipse, nem confere fatos ou filmagem.
- Sugere a busca em alta, como "al ahly x petrojet", e não uma pergunta pronta.
- O tempo que cada canal leva é suposição escrita na ficha.

Fontes: Google Trends e Wikimedia, com as regras já lidas na [tabela do Radar 2](#regras-de-cada-fonte-lidas-em-01012027). As manchetes servem só para entender o assunto; a página mostra o link e o nome do veículo. Nada do YouTube entra.

## Canais parecidos

Todo domingo, na véspera do Radar 2, `scripts/comparar_canais.py` lê pela API oficial os 100 vídeos mais recentes de cada canal de `config/canais-parecidos.toml` e mostra os dez mais e os dez menos vistos, com data e duração. Sem IA e a R$ 0. Para rodar na hora: Actions → **Canais parecidos** → Run workflow. A página fica em Releases, no rascunho **Canais parecidos**.

- **Cada canal só se compara com ele mesmo.** A [regra da API](https://developers.google.com/youtube/terms/developer-policies-guide) proíbe ranking entre canais, nota própria, adivinhar a categoria do vídeo e misturar estes números com outras fontes. O programa só ordena e mostra; quem lê o formato é uma pessoa ou o Claude.
- **Horário:** mostra os dias e as horas em que cada canal publica, por duração, e escreve **REVER** quando a hora de `config/horarios.toml` deixa de estar entre as mais usadas. Trocar a tabela é uma alteração revisada, não automática.
- **Validade:** 30 dias no máximo. A página é trocada a cada leitura; se o agendamento parar, apagar na data escrita nela.
- **Não guardar os números aqui.** A documentação fica só com a conclusão.
- **O que não sabe:** a idade de quem viu, se houve anúncio pago e por que um vídeo ganhou. Canal famoso ganha também pela marca.

## Ver vídeo

Botão **Ver vídeo**, em Actions: de 1 a 4 links do YouTube. O Gemini assiste pelo [recurso oficial](https://aistudio.google.com/docs/video-understanding), sem baixar vídeo nem legenda, e descreve gancho, partes, narração, ritmo, som e final. A página fica no rascunho **Modelagem de vídeos**, trocado a cada rodada.

- **Custo:** grátis enquanto o recurso está em prévia, até 8 horas de vídeo por dia no plano grátis. Pode mudar.
- **Provado em 02/01/2027:** um vídeo de 1 min 36 s, com a chave que já existia. Outro parou por servidor cheio; por isso tenta mais duas vezes.
- **Cuidado:** é leitura de IA e pode errar minuto. Copiar formato, nunca frase, personagem, música ou imagem. Só vídeo público; no plano grátis o Google pode usar o pedido.

## Radar 2

Toda segunda, dez perguntas novas para crianças de 6 a 9 anos, com o sinal medido e a fonte de cada uma, e três recomendadas. **Sem veto, a primeira é o próximo tema.** Sem IA, sem chave e sem custo. O radar semanal por países continua igual.

- **Sozinho:** segunda, às 6h23 de Brasília, depois do merge na `main`.
- **Na hora:** GitHub → Actions → **Radar de temas** → Run workflow → em **radar2**, escreva `todos`.
- **Onde ler:** GitHub → Releases → rascunho **Radar 2, temas da semana: curiosidades-6-9**. **Não apague:** a memória do que já foi mostrado fica nele.
- **Vetar:** no mesmo botão, em **radar2_marcar**, escreva `vetar 4`, com o número da tabela. O próximo da fila sobe.
- **Depois de publicar:** no mesmo campo, `feito 4`. O tema não volta mais. De outra semana, escreva a pergunta inteira no lugar do número.
- **Rodar de novo na mesma semana:** devolve a mesma página, sem gastar temas.
- **Passar ao motor:** copie a pergunta para o campo **tema**, como em [Passar um tema ao motor](#passar-um-tema-ao-motor).

### Como escolhe

1. **Duas entradas.** Páginas mais vistas da Wikipédia em português viram pergunta por modelo. Ideias do Stack Exchange já reescritas ficam em `config/radar2/curiosidades-6-9.toml`.
2. **Filtro.** Sai o que é impróprio, crime, morte, já feito ou do calendário. Página muito vista só entra se casar com um modelo infantil; os nomes recusados não são publicados.
3. **Posição em cada fonte.** Wikipédia pelas visitas por dia; Stack Exchange pelas visitas por dia da pergunta. Google Trends só conta quando a busca em alta é o próprio assunto. Uma fonte concorda quando o tema está no terço de cima dela.
4. **Ordem.** Primeiro quantas fontes concordam; depois a posição do meio. Números de fontes diferentes nunca se somam. No máximo três temas por área.
5. **Descanso.** Tema mostrado só volta depois de 90 dias. O assunto e o modelo da pergunta descansam junto, para ele não voltar com outras palavras. Tema feito nunca volta.
6. **Recomendados.** Os três primeiros da fila que foram escritos à mão, de áreas diferentes enquanto der. Pergunta de modelo não é recomendada, porque precisa de leitura.
7. **Confiança.** Alta: três fontes. Média: duas. Baixa: uma, ou alguma fonte principal caída.

**Fonte que cai:** aviso no alto da página, execução vermelha e e-mail do GitHub, se as notificações estiverem ligadas. A página sai mesmo assim. Falha nunca vira zero.

**Memória que some:** a rodada para, em vez de repetir tema.

**Estoque:** com menos de 20 perguntas novas, a página avisa no alto. A lista de até 30 ideias a reescrever, com crédito, fica sempre no fim. Hoje o banco dá umas dez semanas.

**Simular as próximas semanas, sem rede:** `python scripts/radar2.py --assunto curiosidades-6-9 --saida PASTA --simular 4 --base radar2.json`.

### Mudar assunto ou frequência

Só em `config/radar2.toml`. Cada assunto tem `ligado`, `frequencia` (`diaria` ou `semanal`, com `dia`) e a sua lista de fontes. **Esporte está pronto e desligado**; antes de ligar, faltam as perguntas dele.

### Regras de cada fonte, lidas em 01/01/2027

Não pesquisar de novo sem motivo.

| Fonte | O que a regra diz | Decisão |
| --- | --- | --- |
| Visitas da Wikimedia | [Política da API](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html): dados em CC0; exige identificar o programa e esperar cada resposta. [Limite](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits): 200 pedidos por minuto para robô identificado | **Ligada** |
| Textos da Wikipédia | [Regras](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_API_Usage_Guidelines) e [etiqueta](https://www.mediawiki.org/wiki/API:Etiquette): permite programa, em série e identificado. O `robots.txt` fecha `/w/` a rastreadores, mas a API é oferecida para programas | **Ligada**, só nome, descrição e primeira frase |
| Stack Exchange | [Limites da API](https://api.stackexchange.com/docs/throttle): por endereço, sem chave; veio cota de 300 por dia e usamos 21. Cada pergunta traz a licença, CC BY-SA 3.0 ou 4.0, que [exige](https://creativecommons.org/licenses/by-sa/4.0/deed.en) crédito, link da licença e aviso de mudança; texto derivado fica na mesma licença. Os [termos da API](https://stackexchange.com/legal/api-terms-of-use) **não foram lidos**: o site não abre para o Claude | **Ligada** só como ideia, com crédito e texto nosso |
| Google Trends | [Reuso](https://support.google.com/trends/answer/4365538) permitido com citação; [RSS](https://support.google.com/trends/answer/3076011) é exportação oficial; o [robots.txt](https://trends.google.com/robots.txt) só fecha `/explore` | **Ligada**, só o RSS |
| GDELT | Uso comercial livre com citação e link, segundo a busca; a [página oficial](https://www.gdeltproject.org/about.html) não abriu. A API pede um pedido a cada 5 segundos | **Desligada:** recusou 30 de 30 nos dois testes |
| YouTube | [Política](https://developers.google.com/youtube/terms/developer-policies): proíbe criar métrica e manda apagar em 30 dias | **Ao lado**, em arquivo separado, apagado em 25 dias |
| Sugestões do Google | [Aviso oficial](https://developers.google.com/search/blog/2015/07/update-on-autocomplete-api): API não publicada, com acesso não autorizado restringido em 2015 | **Não usar** |
| Sugestões do DuckDuckGo | O [robots.txt](https://duckduckgo.com/robots.txt) fecha `/*?`, onde elas ficam | **Não usar** |
| Sugestões do Brave, Ecosia, Qwant e Bing | [Brave](https://search.brave.com/robots.txt) fecha `/api`. [Ecosia](https://www.ecosia.org/robots.txt) fecha tudo, menos exceções. Qwant respondeu 403. O Bing não respondeu sugestões, e as [regras da API dele](https://learn.microsoft.com/en-us/bing/search-apis/bing-web-search/use-display-requirements) proíbem guardar, segundo a busca | **Não usar** |

### O que ele não sabe

- Visita **não é busca** e mede o assunto, não a pergunta: "Lua" é muito vista, mas isso não prova interesse em "por que a Lua não cai".
- A Wikipédia mede a língua portuguesa, não o Brasil. Só a lista do Brasil e o Google Trends são do país, e raramente trazem tema infantil.
- Com poucas buscas em alta sobre curiosidades, o normal é ter duas fontes concordando, não três.
- Os temas mais fortes saem primeiro. Com descanso de 90 dias, as semanas seguintes têm sinal mais fraco e confiança mais baixa.
- Sem IA, ideia nova do Stack Exchange chega em inglês e espera alguém reescrever. Os fatos não foram conferidos.
