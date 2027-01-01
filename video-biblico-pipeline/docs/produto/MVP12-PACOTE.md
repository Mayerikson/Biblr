# MVP12: pacote de postagem

**Pergunta que responde:** o vídeo ficou pronto; com que capa, título, texto e horário ele sai?

**Já existe em peças soltas:** o motor antigo mede títulos e monta capas. O motor novo não usa nada disso. O pacote liga as peças à pasta do motor novo.

## O que o Founder espera ver

Uma página com **uma** capa e **um** título, já escolhidos pela [régua](#régua-automática-uma-capa-e-um-título), o texto pronto e o horário. Ele só veta, e aí entra o próximo. No fim, copia e cola ou manda para o MVP13.

## Tarefas

| Nº | Tarefa | Pronto quando |
| --- | --- | --- |
| 1 | **Capas.** Três ideias diferentes, não o mesmo quadro com outra cor. Horizontal 1280 × 720 e capa vertical para Shorts | O Founder daria nota 4 a pelo menos uma |
| 2 | **Título e textos.** Cinco títulos, descrição, palavras-chave, hashtags e créditos tirados do dossiê | Nenhum título promete o que o vídeo não mostra; todos os créditos aparecem |
| 3 | **Horário.** Hipótese inicial da [tabela do escopo](../mvp7/MVP7-PRODUCT-SCOPE.md#melhor-dia-e-horário), convertida para Brasília | Mostra o horário nos dois fusos e diz que é hipótese |
| 4 | **Conferência e escolha.** Direitos, público infantil, uso de IA e campos vazios. O Founder escolhe e sai o `pacote.json` | Falta de licença ou de crédito bloqueia, com o motivo |
| 5 | **Programa no computador do Founder** (decisão dele em 01/01/2027, no lugar do formulário no GitHub). Ele entrega a pasta do vídeo, e a pasta POSTAR sai sozinha. [Como funciona](#tarefa-5-da-pasta-do-vídeo-à-pasta-postar-sem-ia) | Um vídeo passa do começo ao fim sem o Claude |

**Vídeos para testar já, sem esperar o motor:** os rascunhos `motor-52753286676` e `estudio-FAROL002-51475702738`, nos Releases. O primeiro não tem ficha; criar com `scripts/ficha_video.py`. Polvo e ovelhinha estão só no computador do Founder: usar depois, se ele enviar.

## Cuidados

- **A nota da capa não prevê clique.** Serve para barrar letra pequena, promessa falsa e capa igual à outra. A régua escolhe, o Founder veta e aprova o pacote; quem prova é o CTR do MVP13.
- Capa com quadro do vídeo ou imagem livre. Sem logotipo, personagem de terceiro, rosto real gerado ou cópia de concorrente.
- "Minecraft" pode aparecer no título como assunto; não pode parecer produto oficial.
- Vídeo feito para crianças precisa ser marcado assim, e a marcação desliga comentários e anúncio personalizado. O Founder decide; o sistema avisa.
- Texto escrito por modelo gratuito ou local. Se nenhum servir, mostrar o porquê antes de sugerir pago.

## Fora daqui

Mudar o vídeo, enviar para plataforma, ler resultado e fazer outro idioma. O campo `idioma` já existe para o MVP8.

## Procurar antes de criar

- Biblr: `vbp/thumbnail.py`, `vbp/packaging.py`, `prompts/titulos.md`, `vbp/compliance.py`, `build_description` em `vbp/publish.py`, seções "Título, thumbnail e palavras-chave" até "Melhor dia e horário" do escopo do MVP7, regra 3 do [crítico](../mvp7/REGRAS-DO-CRITICO.md).
- AVP: `docs/ideias/PORTFOLIO-STRATEGIC-COMPATIBILITY-VISUAL-THUMBNAIL-2026-12-21.md` e as ideias que citam capa ou thumbnail.
- Internet: regras atuais do YouTube para capa, título, capa de Shorts, aviso de IA e conteúdo infantil; modelo gratuito para português que possa ser usado comercialmente.

**Parar se:** duas rodadas de capas ficarem abaixo de 4.

## Tarefa 1: capas, aceita em 31/12/2026

O Founder escolheu a capa 2 do gato, nota 4. As capas 1 e 3 ficaram sem nota. O gosto pessoal dele por gatos não é regra.

**Como fazer as três capas de uma pasta**, com o recorte instalado (`pip install "rembg[cpu]"`):

```bash
python scripts/pacote.py quadros PASTA
python scripts/pacote.py capas PASTA ideias.json --saida SAIDA
```

O primeiro comando lista os instantes sem legenda gravada. O segundo grava `capa-1` a `capa-3`, deitadas e em pé, `folha-celular.png` e `capas.json`, pontua e recomenda uma. Se o Founder não quiser a recomendada, `python scripts/pacote.py vetar SAIDA 2` passa para a próxima. Exemplo de ideia, usada no gato:

```json
{"julgado_por": "Claude, depois de ver a nota do Founder e os totais da auditoria (não foi às cegas)",
 "capas": [
  {"tipo": "acao", "texto": "Nunca cai de cara?", "prova": "Gatos quase nunca caem de cara no chão", "quadro": 2.867, "trecho": 1, "julgamento": {"composicao": 8, "complementa_titulo": 8, "curiosidade": 6, "diferente": 6, "publico": 7}, "motivo": "Um gato só, bem separado do fundo; a pergunta é meio conhecida."},
  {"tipo": "foco", "texto": "Tem um sensor aqui", "prova": "Eles usam a visão e o ouvido interno para se guiar", "quadro": 7.033, "trecho": 2, "alvo": [0.26, 0.17], "julgamento": {"composicao": 9, "complementa_titulo": 8, "curiosidade": 8, "diferente": 4, "publico": 8}, "motivo": "Rosto e seta no mesmo ponto; \"sensor\" abre uma dúvida. Rosto de perto é comum em vídeo de gato."},
  {"tipo": "explicacao", "texto": "Gira no ar", "prova": "um reflexo instintivo para girar o corpo no ar", "quadro": 2.867, "trecho": 1, "julgamento": {"composicao": 5, "complementa_titulo": 5, "curiosidade": 4, "diferente": 7, "publico": 7}, "motivo": "Três figuras dividem a atenção e a frase já entrega a resposta; o desenho do giro é menos comum."}
]}
```

**Bloqueia:** prova que não está na narração, cena sem licença, quadro com legenda, texto repetido e palavra que não cabe. **Avisa:** contraste baixo, letra pequena no celular, capa parecida e texto sob o selo de duração.

**Pontos: o sistema recomenda, o Founder só veta**

São os sete critérios de [MVP2-THUMBNAIL-FIRST](../checkpoints/MVP2-THUMBNAIL-FIRST-2026-12-22.md). Os pontos não preveem clique: quem prova é o CTR do MVP13.

| Critério | Vale | Medido pelo código | Julgado, nota de 0 a 10 |
| --- | --- | --- | --- |
| Leitura | 20 | 15: altura da letra na capa pequena; 5: até três palavras (quatro valem 3; cinco, nada) | |
| Composição | 20 | 10: quanto da capa o maior assunto ocupa | 10 |
| Complementa o título | 15 | 5: não repete as palavras do título | 10 |
| Curiosidade | 15 | | 15 |
| Diferente | 10 | 5: distância entre as três | 5: em relação ao que é comum |
| Contraste e letra | 10 | 10: contraste | |
| Público | 10 | | 10 |

Sem o julgamento, sai só a parte medida (até 50) e nenhuma capa é recomendada. Concorrentes não foram consultados.

| Capa do gato | Medido | Julgado | Total | Auditoria central |
| --- | --- | --- | --- | --- |
| 1, Nunca cai de cara? | 37,8 | 35,0 | 72,8 | 77 |
| **2, Tem um sensor aqui** | 41,4 | 39,0 | **80,4** | 89 |
| 3, Gira no ar | 36,5 | 26,5 | 63,0 | 69 |

A ordem é a mesma, mas isso não é prova independente: quem julgou já conhecia a nota do Founder e os totais da auditoria. A parte medida, sozinha, também põe a capa 2 na frente.

**Hipótese a testar no MVP13, não regra:** capa com assunto grande, olhando para a câmera, tem CTR maior. Veio de uma capa só.

**Aproveitado dos registros de 21/12**

- [MVP2-VISUAL-THUMBNAIL-KNOWLEDGE](../checkpoints/MVP2-VISUAL-THUMBNAIL-KNOWLEDGE-2026-12-21.md), no Biblr: separar medido, julgado e hipótese, e não ligar desenho a CTR sem experimento.
- `VISUAL-THUMBNAIL-2026-12-21`, no AVP: letra licenciada e com acento (F04), contraste medido (F05), conferência em tamanho pequeno (F11) e licença de cada imagem (F14). Cor como efeito garantido (F06) ficou de fora.

**Limites**

- Na tarefa 1, ideias, frases, quadro e alvo foram escolhidos pelo Claude; a tarefa 2 trata disso. **O MVP12 só fecha quando um modelo gratuito escolher frase e quadro, e julgar os pontos, sem o Claude.**
- A trava confere se a prova existe na narração, não se o texto da capa diz a mesma coisa. Isso é do Founder.
- A ideia 3 só serve quando há movimento para explicar. No farol ela ficou fraca.
- O recorte cabe na máquina gratuita do GitHub, um vídeo por vez. [Medido em 31/12](https://github.com/Mayerikson/Biblr/actions/runs/52894504387): 7,2 GB dos 16 GB, 31 s para as três capas e 2 min 11 s ao todo. Sem o ajuste de memória, o mesmo recorte chegou a 12,5 GB em outra máquina.
- O modelo é o BiRefNet, versão leve (MIT; o autor permite uso comercial dos pesos); o padrão do `rembg` não permite. O menor testado, ISNet, usou 1 GB, mas cortou o rabo do gato e o arquivo do modelo não tem licença comercial clara.
- O vídeo testado é deitado. A capa em pé é teste de formato, porque Shorts pede vídeo em pé ou quadrado.

**Procurado antes de criar (FD-035), por palavra-chave**

| Onde | Achado | Decisão |
| --- | --- | --- |
| MVP2, `docs/checkpoints/MVP2-THUMBNAIL-FIRST-2026-12-22.md` | Prévia pequena e área livre para o selo de duração | Reaproveitado |
| MVP3, `docs/mvp3/sessions/SESSION-04-EDITORIAL.md` | Três ideias diferentes e capa que não repete o título | Regras reaproveitadas; os desenhos são do mapa de Abraão |
| MVP4, `labs/mvp4/kaggle_flux_kernel.py`, só na branch `lab/animar-farol-001` | Cria imagem nova no Kaggle | Não usado: o quadro do vídeo bastou |
| MVP2, `vbp/asset_preparation.py` | Aplica máscara pronta, não recorta | Não usado |
| 48 PRs do Biblr fechadas sem merge | #206 pede registrar a hipótese da capa e o CTR | Fica para o MVP13 |
| 6 PRs do AVP fechadas sem merge | Nada sobre capa | Nada |
| ICS | Só orientação para criativos e definição de CTR | Nada a reaproveitar |
| PIA | Nada sobre capa | Nada |

## Tarefa 2: título e textos sem o Claude

O Gemma 4 12B (`gemma4:12b`, Apache 2.0), grátis e rodando na máquina do GitHub, lê o `dossie.json`, escreve e se confere numa segunda pergunta. O código barra o que consegue provar. O Founder aprova.

```bash
python scripts/pacote.py recortar PASTA --saida SAIDA --sem-cenas 6,8
python scripts/pacote.py textos PASTA --saida SAIDA
python scripts/pacote.py capas PASTA --saida SAIDA
python scripts/pacote.py julgar PASTA --saida SAIDA
python scripts/pacote.py montar PASTA --saida SAIDA
```

Sai `pacote.json`, no contrato `biblr.pacote.v1`, e `pagina.html`, com a imagem original ao lado de cada capa. `--sem-cenas` conta a partir de 1 e proíbe cenas em capa. O recorte e o Gemma não cabem juntos na memória: rode `recortar` com o Ollama desligado.

| Parte | Quem faz | O que barra |
| --- | --- | --- |
| Cinco títulos | Gemma | Prova fora da narração, número ou palavra absoluta que o vídeo não diz, "por que" sem o porquê, títulos parecidos, mais de um "segredo" |
| Descrição | Código, com as primeiras frases da narração | |
| Palavras-chave e hashtags | Gemma | O que não tem relação com a narração |
| Créditos e fontes | Código, do dossiê | Cena sem licença |
| Frase, cena e prova da capa | Gemma, só entre cenas medidas | Assunto pequeno ou cortado, sem cabeça, frase falsa, letra pequena |
| Corpo e pontos da capa | Gemma olha, código decide | Corpo com defeito ou em dúvida. Os pontos só ordenam |

**O que o teste ensinou**

- **A segunda pergunta não basta.** O Gemma aprovou "Vê tudo", "Só rasteja" e "Por que o sangue do polvo é azul?", que o vídeo não sustenta. Agora o código barra esses casos, mas outros podem passar: o Founder precisa ler.
- **Descrição escrita pelo Gemma trocou fatos nos dois vídeos**, e a conferência aprovou. Por isso ela sai da narração.
- Pedir conferência palavra por palavra piorou: recusou "freia" porque a narração diz "frear".
- Seta só quando a frase ou a prova cita a parte do corpo. Na primeira tentativa, ela apontou o olho do polvo com a frase do coração.
- O Gemma não vê todo defeito de corpo: já deu nota 9 a um gato sem cabeça. A nota não serve para isso; a conferência do corpo é outra pergunta, na [régua](#régua-automática-uma-capa-e-um-título).

**Medido no GitHub em 31/12** ([rodada completa](https://github.com/Mayerikson/Biblr/actions/runs/52912209202)): 37 min por vídeo, com pico de 12,7 GB dos 16 GB. O recorte leva de 4 a 5 min, os textos e as ideias de capa 26 min, e o julgamento das capas de 5 a 6 min. Na [última rodada](https://github.com/Mayerikson/Biblr/actions/runs/52917264678), só com os textos refeitos, eles levaram de 4 a 9 min.

**Resultado com gato e polvo:** cinco títulos cada, sem promessa falsa na leitura feita pelo Claude; 12 créditos no polvo e 1 no gato. No ensaio do MVP13, faltam só decisões do Founder; uma cópia com escolhas de exemplo deu PRONTO.

**Capas, na segunda e última tentativa:** duas válidas por vídeo; a terceira foi barrada por frase falsa ("Vê tudo" e "Só rasteja"). A trava dessas palavras veio depois. Falta uma rodada em que o Gemma, já com ela, entregue três capas válidas.

**Notas do Founder para as capas do Gemma:** gato 1, nota 4; gato 3, nota 2; polvo 1, nota 3; polvo 2, nota 4. Os dois vídeos têm uma capa com nota 4. No polvo, a IA sugeriu a 1 (83,3) e o Founder deu nota maior à 2 (82,9): os pontos continuam só como sugestão.

**Lado a lado, sem dizer qual era qual:** o Founder preferiu a capa 2 da tarefa 1 ("Tem um sensor aqui") à sugerida pelo Gemma ("Cai em pé?"). Prova fraca, porque ele já conhecia a primeira.

**Procurado antes de criar (FD-035), por palavra-chave**

| Onde | Achado | Decisão |
| --- | --- | --- |
| `vbp/packaging.py` | Tamanho, isca, acento e apoio no roteiro | Reaproveitado; antes só avisava |
| `prompts/titulos.md` | Regras de título | Regras reaproveitadas no pedido novo |
| `build_description`, em `vbp/publish.py` | Lê a pasta antiga e corta o texto | Não usado; créditos vêm de `direitos` e `montar_descricao`, do MVP13 |
| MVP7, `vbp/motor` | Gemma no GitHub | Reaproveitado |
| MVP3, sessão 4 | Trecho que sustenta cada título | Ideia reaproveitada |
| MVP2, MVP4, PIA, ICS e PRs do Biblr fechadas sem merge | Nada para título e descrição | Nada |
| AVP | Só governança | Nada |

**Pago, só sugestão:** Gemini 3.1 Flash-Lite, US$ 0,25 por milhão de tokens de entrada e US$ 1,50 de saída. Não usado.

## Tarefa 3: dia e horário, sem IA

O comando `montar` já preenche `horario_sugerido`, com fuso, e a página mostra duas opções no fuso do público e no de Brasília. **É hipótese, não medida no canal, e as duas fontes da tabela, Buffer e SocialPilot, discordam entre si.** Quem decide é o Founder.

| Parte | Regra |
| --- | --- |
| Linha da tabela | Em pé ou quadrado, até 3 minutos: Shorts. O resto: vídeo longo |
| Fuso | Pelo idioma da ficha: `pt-BR`, `en-US` (costa leste), `es-MX` (região central), `es-ES` e `zh-TW`. Sem ficha, vale `pt-BR`, como já era |
| Idioma sem país, como `en` | Fica vazio e vira pendência |
| Qual opção vem primeiro | A mais próxima, com pelo menos 24 horas para revisar. Nunca no passado |
| Horário de verão | Convertido pelo Python, sem conta à mão |

**Regra do Founder (01/01/2027): todo vídeo segue o estudo de horário, e se o estudo mudar, o horário muda.** O estudo é a leitura semanal de [canais parecidos](../temas-e-fontes/RADAR.md#canais-parecidos), e a conclusão fica em `config/horarios.toml`, por canal e por duração. Canal sem estudo usa a tabela geral. Turma do Polvo, na hora de Brasília:

| Duração | Opções |
| --- | --- |
| Até 3 min | Terça a quinta às 10h; terça, quinta ou sábado às 11h |
| 3 a 8 min | Terça ou quinta, às 12h ou 13h |
| 8 a 15 min | Quinta às 10h; terça ou quinta às 12h |
| Mais de 15 min | Terça ou quinta às 12h; sexta às 10h |

É o costume de canais infantis grandes, não prova de que o horário dá mais público. De 3 a 8 minutos, a base é um canal só. Tema não foi separado: faltam vídeos. Quando houver números nossos, eles valem mais. Vídeo já agendado não muda sozinho.

**Limites:** não conhece feriado, e por isso a página diz "Confira se é feriado" ao lado de cada data. Se a data passar, monte o pacote de novo; o MVP13 recusa data vencida. Não alterna horários nem aprende com resultado.

**Conferido em 31/12** com os dados reais de gato e polvo: o ensaio do MVP13 aceitou o horário nos dois, sem mudar nada lá. Exemplo simulado para os Estados Unidos: 15h lá, 17h em Brasília.

**Procurado antes de criar (FD-035), por palavra-chave**

| Onde | Achado | Decisão |
| --- | --- | --- |
| Escopo do MVP7 | Tabela "Melhor dia e horário" | Reaproveitada |
| `vbp/resultados.py`, `vbp/ficha.py` e `scripts/publicar.py`, do MVP13 e de uso comum | Regra do que é Short, medida do vídeo e data em português | Reaproveitados, sem alterar |
| Resto do Biblr | Nenhum cálculo de melhor horário | Criado em `vbp/pacote.py` |
| Banco de ideias do AVP | Nada sobre melhor dia ou horário. Busca feita pela conversa central | Nada |

## Tarefa 4: conferência e escolha

A conferência é o ensaio do MVP13, sem mudança. O MVP12 só registra o que o Founder responder. Serve para qualquer pasta que siga o contrato, do motor ou do Sandeco, com vídeo, `dossie.json`, `ficha.json`, `pacote.json` e capas `capa-1` a `capa-3` juntos.

```bash
python scripts/pacote.py escolher PASTA --titulo 1 --capa 1 --infantil sim --aviso-ia sim --horario aceito --capa-conferida
python scripts/pacote.py conferir PASTA
python scripts/pacote.py aprovar PASTA --codigo CODIGO
```

O primeiro grava só o que foi dito. O segundo mostra `conferencia.html`, com o ensaio e um código. O terceiro só roda depois que o Founder digitar **APROVO**, com o código da página que ele viu.

| Regra | Como funciona |
| --- | --- |
| O que já vem escolhido | Título e capa, pela régua. Infantil sai vazio. Horário e aviso de IA vêm sugeridos e ficam pendentes até a resposta |
| Número da capa | É o escrito na página, mesmo quando outra foi barrada |
| O que impede aprovar | Tudo que o ensaio apontar, como licença ou crédito em falta. Canal, nota e gancho são da ficha: impedem só o envio |
| Quando a aprovação cai | Trocar escolha, vetar ou refazer capa, ou mudar vídeo, legenda, dossiê, texto ou imagem da capa |
| Montar de novo | Para e avisa. `--refazer` apaga as escolhas e a aprovação |

O `pacote.json` não ganhou campo. O código do que foi aprovado fica em `aprovacao-pacote.json`, só do MVP12.

**Limites**

- Arquivo trocado à mão depois do APROVO só é percebido ao rodar `conferir`. O ensaio do MVP13, sozinho, não vê. **Rode `conferir` antes de postar.**
- **Voz e música: licença não conferida.** A página avisa, mas não bloqueia.
- O sistema não sabe quem digitou o comando. Quem opera só pode usar `aprovar` depois do APROVO do Founder.
- Nenhuma pasta do Sandeco foi testada: ainda falta o `dossie.json` dele. Sem esse arquivo, o ensaio bloqueia.

**Conferido em 31/12** com o polvo do motor (`motor-52707366129`): capas idênticas às que receberam nota, e cópias sem licença e sem crédito bloqueadas com o motivo.

**Procurado antes de criar (FD-035), por palavra-chave**

| Onde | Achado | Decisão |
| --- | --- | --- |
| `ensaiar` e `direitos`, em `vbp/publish.py`, e a página de `scripts/publicar.py` | Conferência completa das cenas e dos campos | Reaproveitados, sem alterar |
| `aprovar` e `exigir`, em `vbp/motor/previa.py` | Aprovação presa ao conteúdo visto | Ideia reaproveitada; o código é preso ao storyboard |
| `choose`, em `vbp/packaging.py`, e `vbp/approval.py` | Escolha de título e aprovação do motor antigo | Não usados: dependem do banco de dados e da pasta antiga |
| PRs do Biblr fechadas sem merge | Nada nas três buscas feitas | Nada |

## Tarefa 5: da pasta do vídeo à pasta POSTAR, sem IA

Para vídeo feito no Antares. Nenhuma chamada de IA e nenhuma internet: **zero tokens para operar**. O Founder abre o `ABRIR.bat` com dois cliques, no Windows; [o guia de cinco passos](../../postar-windows/textos/LEIA-PRIMEIRO.txt) vai no zip.

```bash
python scripts/postar.py PASTA
python scripts/postar.py PASTA --checar
python scripts/postar.py PASTA --previa LUGAR
python scripts/postar.py --destino LUGAR
```

O primeiro monta tudo, abre uma página com olhos e braços ampliados, faz seis perguntas e, com o APROVO, cria a pasta POSTAR. Precisa de Python, Pillow e FFmpeg.

| Parte | Regra |
| --- | --- |
| Textos, fontes, capas e créditos | Vêm do `video.json`, escrito pela conversa que fez o roteiro: [instrução](PREENCHER-VIDEO.md) e [modelo vazio](modelo-video.json). Campo faltando para tudo e diz qual é |
| Capa | Frase de até três palavras. Ordem pelo que a régua mede sem IA (50 pontos) mais o espaço livre (10); capa com aviso vai para o fim. A preferência de quem fez só desempata. O que pede julgamento aparece como "conferir", e o veto põe a próxima |
| Vídeo repetido | Compara arquivo, número no canal e título com o que já foi aprovado ou postado. Se bater, avisa e só segue com PREPARAR DE NOVO |
| Infantil e aviso de IA | Sempre sim. O aviso aos pais, as fontes e os créditos entram pelo código |
| Perguntas | Nota, capa, olhos, oito braços, fontes e horário. Sem resposta, ou com nota abaixo de 4, `aprovar` recusa, mesmo por `scripts/pacote.py` |
| Pasta POSTAR | Só nasce depois do APROVO, no lugar escolhido uma vez. Pasta que já existe nunca é tocada: a nova sai com `-2` |
| Privacidade | A pasta do vídeo só é lida. Recusa guardar dentro de um repositório |

**Limites**

- O localizador de olhos usa a cor do personagem. Ele amplia, não julga. Foi testado com um personagem só; se não achar, a página diz.
- Se a janela fechar no meio, as respostas se perdem e é preciso rodar de novo.
- Os pontos medidos quase não separam capas boas: nas três da Lua, a diferença foi de 2,6 em 60. Eles não medem curiosidade nem se a frase entrega a resposta. Quem decide isso é o veto.
- O aviso de repetido só conhece o que foi aprovado neste computador, as pastas do lugar escolhido e a lista que veio no zip. Ele não consulta o YouTube.
- Um vídeo novo ainda não passou por aqui.

**O zip do Windows.** `scripts/montar_zip_postar.py` monta; `postar-windows/` guarda o `ABRIR.bat` e os textos. O zip entregue ao Founder é particular, porque leva a lista do que já foi postado, e não entra aqui. O Pillow (MIT-CMU) e o tzdata (Apache 2.0) vão dentro, com as licenças. Python e FFmpeg são instalados por ele, com o passo a passo na tela. `pacote.yml` segue o guia em um Windows de verdade, com desenho inventado e sem anexar nada.

**Procurado antes de criar (FD-035):** `pacote.py`, `publicar.py` e `ficha_video.py`, reaproveitados; os dois programas da sessão da Lua, guardados no AVP, adaptados. Nada pronto para os textos de postar nem para montar a pasta.

## Régua automática: uma capa e um título

Pedido do Founder em 31/12/2026: a escolha não depende do gosto dele. **Ele só veta e, no fim, digita APROVO.**

| Ordem | Regra | Quem faz |
| --- | --- | --- |
| 1. Título | Promessa falsa já caiu na tarefa 2. Ganha o que mais diz o bicho e a curiosidade do vídeo; no empate, o mais curto | Código, sem IA |
| 2. Eliminação da capa | Frase falsa, cena sem licença e corpo com defeito **ou em dúvida** | Código e Gemma |
| 3. Nota | Entre as que sobram, a maior dos 100 pontos | Código e Gemma |
| 4. Veto | `vetar PASTA 2` ou `vetar PASTA titulo` põe o próximo | Founder |
| 5. Nenhuma passou | `julgar` pede mais uma rodada, sem as cenas ruins. Na segunda, para e avisa | Código |

**Corpo.** Reaproveita `vbp/motor/corpo.py`, do MVP7, sem alterar. Lá, dois olhares precisam concordar para reprovar; na capa, um olhar em dúvida sobre a cabeça basta. Também cai a capa em que a IA vê olhos e não reconhece o bicho, e a de polvo ou parecido quase sem braços à vista. A capa que repete o bicho três vezes é conferida na cena original. Só o corpo confirmado dispensa a conferência manual: capa sem bicho reconhecido ou com imagem trocada continua pendente.

### Teste de aceite, com o Gemma no GitHub

| Capa, três rodadas cada | Esperado | [1ª tentativa](https://github.com/Mayerikson/Biblr/actions/runs/53009621514) | [2ª tentativa](https://github.com/Mayerikson/Biblr/actions/runs/53014721371) |
| --- | --- | --- | --- |
| Gato sem cabeça, 2 capas montadas para o teste | Eliminar | 1 de 2 | **2 de 2** |
| Polvo, capa 2 | Eliminar | Passou | **Eliminada** |
| Polvo, capa 3 | Passar | Passou | **Passou** |
| Outras 7 sem defeito | Passar | 2 barradas por engano | **Nenhuma barrada** |
| 10 cenas sem defeito que não entraram na 1ª, uma rodada | Passar | Não testadas | **Nenhuma barrada** |

A resposta não mudou entre as três rodadas da mesma máquina. Entre as duas execuções, mudaram detalhes: na primeira, a IA disse ver orelhas no gato sem cabeça; na segunda, não.

**O que isto não prova**

- A regra foi ajustada olhando as mesmas capas. As cenas novas só medem engano em imagem boa; **nenhum defeito novo foi testado**.
- São dois bichos. Pata torta, pose impossível e braço a mais podem passar, como já avisa o [motor](../mvp7/MOTOR.md#corpo-nos-desenhos).
- A capa 2 do polvo é foto real. Caiu porque a IA não reconheceu o bicho, não porque falte uma parte.
- O título do polvo "O coração do polvo para ao nadar" é impreciso (só o principal para), passou nas travas da tarefa 2 e seria o segundo da fila, se o primeiro fosse vetado.
- "Só rasteja", outro polvo de perto, passou no corpo; quem a barra é a frase.
- No polvo, a régua escolheria a capa 1 (84,9), que teve nota 3 do Founder, e não a 3 (83,4), que ele aprovou. **A nota ainda não acompanha o gosto dele.**

**Hipótese, não prova.** Poucas palavras, cabeça e olhos visíveis e cores alegres vieram de 17 vídeos infantis de 14 canais, contados a olho em 31/12, sem saber se são os mais vistos. Nenhum dado do YouTube entra na nota. Rever quando houver CTR.

**Tempo:** a conferência do corpo leva de 40 s a 2 min 40 s por capa.
