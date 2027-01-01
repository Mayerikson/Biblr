# MVP 7: ordem de execução

> **CONGELADO pelo Founder em 01/01/2027. O Sandeco é o principal e este motor é o plano B.** Como usar, qualidade esperada e o que falta: [relatório final](RELATORIO-FINAL.md).

> **MOTOR PARADO pelo Founder em 31/12/2026.** Não rodar nem continuar tarefa daqui sem decisão nova. [Relatório da parada](RELATORIO-PARADA.md).

> **Autorização do Founder em 01/01/2027: religar o motor para um único vídeo de teste, o da coruja.** Motivo: o MVP11 achou 28 filmagens boas, 24 com giro de cabeça ([lista](../produto/filmagens/coruja.json)). Primeira parte: lista, roteiro e folha, sem voz nem vídeo. A segunda parte, um vídeo só, espera ele digitar **PODE SEGUIR**. Com nota menor que 4, não rodar outro: levar a causa e as opções. R$ 0, sem merge e sem publicar. Nada além disso foi liberado; os outros temas da prova continuam parados.

**Leia antes de qualquer tarefa do MVP 7.** O [escopo](MVP7-PRODUCT-SCOPE.md) diz o que o produto será. Esta página diz o que fazer agora, em que ordem e quando parar. Auditoria feita em 30/12/2026 sobre a `main` em `72eeaa4c`; não refaça, só atualize o que mudou.

> **Desde a FD-042 do AVP, o MVP7 é só o motor.** Radar, pacote, publicação e resultados viraram os MVPs 11, 12 e 13, em [O produto em quatro partes](../produto/README.md). Aqui ficam as tarefas 3 e 4 e, depois da prova, a 7. O MVP7 fecha na tarefa 4.

**Resultado final do produto:** o Founder digita tema e duração, aprova uma prévia e recebe um vídeo pronto para publicar, sem o Claude e a R$ 0.

## Onde o motor está

| Parte | Situação verificada no código |
| --- | --- |
| Tema até o vídeo sem assistente | Funciona. Das 15 execuções de 30/12, 5 terminaram |
| Tempo | Vídeo do gato, 48 s: roteiro 27 min, busca 40, escolha e desenho 46, montagem 3 |
| Duração | Roteiro preso entre 62 e 125 palavras e 10 a 17 trechos (`vbp/motor/texto.py`). Não faz vídeo longo |
| Prévia e storyboard | Existem e param para o Founder ([como usar](MOTOR.md)). Prova de 30/12 com o céu vermelho: prévia em 21 e 30 min, contra a meta de 10; folha completa em 78 min, com 12 de 13 cenas filmadas |
| Reaproveitamento | A etapa seguinte continua da aprovada, pelo campo `origem`. A etapa `trocar` muda só as cenas pedidas, em cerca de 10 min, com prova de que as outras ficaram iguais. O Founder pode escrever o que quer ver. Prova de 30/12: as 5 cenas pedidas foram trocadas, em quatro rodadas de cerca de 9 min; folha final na execução 52874496009 |
| Revisor | Animal errado, imagem parada e tremida |
| Crítico | Etapa `criticar`, para folha e vídeo. No primeiro teste acertou o gato e dois salmos e errou o polvo (3,5, e passou). Em tema sem animal só avisa, depois de três alarmes falsos. É ajudante: quem decide a prova é o Founder |
| Fontes | Só Wikipédia em português e inglês. Não serve para jogo recente ou notícia |
| Estilo | Documentário com fatos. Não faz humor, diálogo nem personagem fixo |
| Capa, título alternativo e descrição | O motor novo não gera. As peças existem no motor antigo |
| Publicação | `vbp/publish.py` espera a pasta do motor antigo. Não aceita a saída do novo, e o envio real nunca foi testado |
| Idioma | Voz em português |

## As tarefas, uma por vez

| Nº | Tarefa | Aproveitar antes de criar | Pronto quando |
| --- | --- | --- | --- |
| 1 | **Prévia e storyboard. Aprovada pelo Founder em 30/12 (PR #432), com a IA atual.** Explicar o tema, o público, o ângulo e o gancho, com três imagens. Depois, uma folha com miniatura, fala, duração e avisos de cada cena. Parar e esperar a aprovação | `candidatas.json` e miniaturas de `vbp/motor/cenas.py`; parada em `roteiro` do `studio.yml`; `vbp/approval.py` | O Founder aprova ou recusa sem esperar o vídeo. Meta da prévia: 15 min, decidida pelo Founder em 30/12 |
| 2 | **Refazer só o que falhou. Concluída e integrada em 30/12 (PR #434). Folha 52874496009: 3, 7, 8, 12 e 13 trocadas; a 3 agora é filmagem de céu azul.** Trocar uma cena e manter roteiro, voz e cenas aprovadas | Campo `origem` do `motor-mvp7.yml`; conferência por SHA-256 já usada na montagem | Uma cena trocada sem refazer as outras |
| 3 | **Crítico para qualquer tema. Concluída em 31/12 sem atingir o critério de pronto; o crítico entra como ajudante e o Founder decide a prova:** [resultado do teste](REGRAS-DO-CRITICO.md#primeiro-teste-em-30-e-31122026). Começar pelas [sete regras já levantadas](REGRAS-DO-CRITICO.md). Roda no storyboard e no vídeo final: assunto errado, repetição, começo lento, silêncio longo, tela parada e final brusco | `vbp/motor/revisor.py`, `vbp/art_review.py`, `vbp/frame_inspector.py`, `vbp/retention.py`, `vbp/audio_pauses.py` | Reprova os vídeos que o Founder deu 3 ou menos e aprova os de 4 |
| 4 | **Prova.** Três vídeos de cerca de 1 minuto, temas diferentes, só pelo motor | Tarefas 1 a 3 | Dois com nota 4 ou mais. **Se não der, parar e decidir** |
| 5 | **Foi para o [MVP12](../produto/MVP12-PACOTE.md).** Pacote de postagem: três capas, cinco títulos, descrição, palavras-chave, hashtags, créditos e sugestão de dia e horário no fuso do público | `vbp/thumbnail.py`, `vbp/packaging.py`, `vbp/compliance.py`; tabela de horários do escopo | O vídeo sai com tudo pronto para postar |
| 6 | **Foi para o [MVP13](../produto/MVP13-PUBLICACAO.md).** Publicar e medir: primeiro o Founder posta à mão. Depois, ligar as APIs do YouTube: envio e agendamento, e leitura de views, retenção e CTR para a [ficha](../FICHA-DO-VIDEO.md). O horário passa a ser testado com esses números | `vbp/publish.py`, `ficha.json` | 12 vídeos na mesma linha editorial, com leitura em 24 h, 7 e 28 dias |
| 7 | **Duração por capítulos. Versão 2 do motor, só depois da prova e com nova autorização.** O Founder escolhe de 1 a 90 minutos. Cada opção só aparece no botão depois de provada | `JEITOS` de `texto.py`; divisão de cenas em máquinas paralelas | Um vídeo com nota 4 em cada degrau da tabela abaixo |
| 8 | **Foi para o [MVP11](../produto/MVP11-RADAR.md).** Tema automático: ligar as APIs de tendência, medir a procura dos temas que o Founder já listou e sugerir três, com motivo e risco. **Adiantado a pedido dele em 30/12:** o [radar](../temas-e-fontes/RADAR.md) já compara 12 países, sem mexer no motor. Falta aprender com os resultados | `scripts/market_signals.py`, `scripts/youtube_signals.py`; issue #201 | As sugestões superam a escolha manual |
| 9 | **Fica para o MVP8, ainda não aberto.** Idiomas: inglês e depois espanhol, um canal por idioma. Roteiro, voz, legenda, capa e hashtags refeitos no idioma, não só traduzidos | `vbp/localization.py`; seção de idiomas do escopo | Três vídeos em inglês aprovados também por alguém fluente; só então espanhol |
| 10 | **Só depois do ensaio que junta as quatro partes.** Piloto automático com veto: escolhe, produz e agenda; o Founder pode cancelar antes | `vbp/autopilot.py`, `vbp/autonomy.py` | As condições do escopo cumpridas, incluindo 12 vídeos publicados sem problema grave |

O formulário do GitHub Actions serve de botão até a tarefa 4. A tela da etapa 3 do escopo vem depois do ensaio que junta as quatro partes.

**Temas da prova, aprovados pelo Founder em 30/12:** céu vermelho, que aproveita a folha 52874496009; coruja; e obsidiana do Minecraft na vida real, com filmagem de lava e rocha. O terceiro só começa depois de contar as filmagens livres. Público: adolescentes e adultos.

**Placar da prova, decisão do Founder em 31/12/2026:**

| Vídeo | Situação |
| --- | --- |
| 1. Céu vermelho | **Encerrado: tentativa sem nota 4.** Nenhum vídeo saiu. O revisor barrou duas montagens (52959571761 e 53000383254) por excesso de imagem parada, e uma parou na voz (52998952967). Cerca de 7 h de máquina, R$ 0; tokens não medidos |
| 2. Coruja | **Religada pelo Founder em 01/01/2027, para um vídeo só; PODE SEGUIR recebido para esta folha, com pausas de 0,5 s, 0,8 s na cena 8 e 1,5 s na cena 10.** Folha 53072082372: 15 filmagens sem repetir, 0% de imagem parada, 51 s estimados. **Vídeo único feito na execução 53076882886: 51,2 s, 0% de imagem parada com a voz real. Nota 3,9 do Founder: a voz não combina, parece colagem e o roteiro não prende.** O teste de roteiro com o Gemma (53080395448) teve as três versões recusadas. Pontos fracos já vistos: na cena 3 a nuca aparece quase, não por inteiro; na cena 15 a coruja quase não vira. Não rodar outro sem decisão do Founder. Antes: A folha 53021102928 deu 98% de imagem parada; a contagem de filmagens não terminou |
| 3. Tema a escolher | Não será feito: motor congelado |

## Peças prontas do MVP 4

O [relatório final](../mvp4/MVP4-RELATORIO-FINAL.md) lista o que já foi construído. O código está na branch `lab/animar-farol-001`, em `video-biblico-pipeline/labs/mvp4/`, e entra só por PR separada.

| Tarefa | Peça | Cuidado |
| --- | --- | --- |
| 1 | Uma etapa, um rascunho e parar: `renderizador.yml` | O pedido ainda é um arquivo |
| 2 | Trocar só uma foto, voz ou cena: `renderer.py` | O formato das cenas é o do Estúdio |
| 3 | Barrar clipe fosco, parado ou incompleto: `inspect` de `renderer.py` | Não percebe olho, mão ou rosto errado; os limites vieram de poucos clipes |
| 5 | Corrigir foto sem mudar a pessoa: `kaggle_flux_kernel.py` | Usa GPU do Kaggle e depende da fila |

Pessoa em movimento custa cerca de 1 hora de GPU para cada 5 segundos. Usar em uma ou duas cenas por vídeo, nunca no vídeo todo. **Conferir a imagem parada antes de animar.** A voz grátis do ElevenLabs não permite uso comercial. A voz Thiago serve para curiosidades, mas o Founder não gostou dela em história emotiva.

## Duração: até 1h30, por degraus

**O destino é de 1 a 90 minutos.** O pedido é do Founder, de 30/12. Um minuto é a prova, não o limite.

| Degrau | Libera | O que precisa provar |
| --- | --- | --- |
| 1 | 1 minuto | O motor acerta sozinho (tarefa 4) |
| 2 | 3 e 5 minutos | Vários capítulos sem repetir fato, cena ou frase |
| 3 | 10 e 15 minutos | A história se sustenta e uma falha não obriga a refazer tudo |
| 4 | 20 e 30 minutos | Pesquisa em mais fontes, música variada e tempo de produção aceitável |
| 5 | 60 e 90 minutos | Estrutura em atos ou série de histórias, com tempo e espaço medidos antes |

Hoje cada cena dura em média 3 a 4 segundos. Nesse ritmo, 10 minutos pedem perto de 160 cenas e 90 minutos, perto de 1.500. O vídeo longo precisa de cenas mais demoradas, reaproveitamento planejado e capítulos independentes. Aumentar o número no roteiro não basta. Não esticar: se o tema não render a duração escolhida, a prévia avisa e sugere outra.

## Como diminuir o tempo sem perder qualidade

Medir uma mudança por vez, no mesmo tema. Nenhuma foi testada ainda.

1. Reprovar cedo: prévia e crítico antes da parte pesada. É o maior ganho esperado.
2. Não refazer o que foi aprovado.
3. Guardar buscas e miniaturas por assunto. A busca variou de 2 a 40 minutos, e o acervo limita pedidos em excesso.
4. Guardar o modelo já baixado entre execuções, como já se faz com a voz.
5. Olhar primeiro as três melhores candidatas de cada cena e abrir as outras só se todas reprovarem.

## Sandeco e Antares

> Decisão de 01/01/2027: o Sandeco passa a produzir, e este motor fica de reserva. O texto abaixo é anterior.

**O Antares não resolve tudo sozinho.** Ele precisa de um agente de IA para rodar, e o estilo padrão usa vídeo de banco e cartelas. Dele vem o método: pesquisa de demanda, estilo medido em números, som, fila e análise do canal. A execução fica no motor do Biblr. O código dele não entra neste repositório.

## Regras de cada janela

1. **Uma tarefa por vez**, pelo número. Só um agente altera o código do motor; outro pode criticar sem alterar. Os MVPs 11, 12 e 13 andam ao mesmo tempo, cada um [nos próprios arquivos](../produto/README.md#quem-mexe-em-quê).
2. Começar dizendo o número, o que será reaproveitado e como o Founder vai conferir.
3. Terminar com algo que ele assista, use ou meça. Teste verde não é prova de vídeo bom.
4. **Duas tentativas sem melhora: parar**, mostrar a causa provável e duas opções. Não tentar a terceira sem resposta.
5. Ideia nova vai para o banco de ideias do AVP. Não abre tarefa, ramo nem canal.
6. Não pedir ao Founder para refazer auditoria nem para escolher técnica. Recomendar uma e justificar em uma frase.
7. No fim, atualizar a tabela "Onde o motor está" e a linha da tarefa. Entregar também o fechamento da tarefa, com aprendizado e uso de IA, como manda o `AGENTS.md`.

## Ideias que esperam o motor

Os temas já estão guardados, mas a ordem entre eles ainda é palpite. Na tarefa 8, os dados de procura definem qual vem primeiro; gosto pessoal só desempata.

| Ideia | O que falta |
| --- | --- |
| Animais e curiosidades | Nada novo. É a linha de prova |
| Flamengo e NFL com fatos históricos | Imagens livres suficientes e revisão de marca e imagem de jogador |
| Pós-jogo | Fonte de notícia além da Wikipédia |
| Dois torcedores, regra maluca e humor | Modo de história inventada, personagens fixos e boca acompanhando a fala |
| Outros idiomas | Tarefa 9 |
| Pessoas em movimento (MVP 4) e salmos (MVP 3) | Congelados; voltam como estilo visual |
