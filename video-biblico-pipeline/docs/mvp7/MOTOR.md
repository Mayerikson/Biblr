# Motor do MVP 7

> **CONGELADO pelo Founder em 01/01/2027. O Sandeco é o principal e este motor é o plano B.** Como usar, qualidade esperada e o que falta: [relatório final](RELATORIO-FINAL.md).

> O que fazer agora e quando parar: [ordem de execução](ORDEM-DE-EXECUCAO.md).

Um tema entra, um vídeo sai. Sem chave, sem custo e sem assistente. Fluxo: `.github/workflows/motor-mvp7.yml`.

**Usar:** GitHub → Actions → **Motor MVP 7** → Run workflow. São três etapas e uma correção opcional, e cada uma termina e espera:

| Etapa do formulário | O que você informa | O que recebe |
| --- | --- | --- |
| `previa` | O tema e, se quiser, o ângulo | O que é, para quem, ângulo, gancho e três imagens |
| `storyboard` | Em *origem*, o número da prévia que você aprovou | Uma folha com miniatura, fala, duração estimada e avisos de cada cena |
| `trocar` (opcional) | Em *origem*, o número da folha; em *cenas*, os números das cenas ruins, como `3, 7` | A folha nova inteira e o antes e depois. Só as cenas pedidas podem mudar |
| `lista` (no lugar de `previa` e `storyboard`) | Em *plano*, o nome do arquivo em `docs/mvp7/provas/` | A folha com filmagens escolhidas a olho. Sem busca e sem IA |
| `roteiros` (teste) | Em *plano*, o nome do arquivo que termina em `-para-o-gemma.json` | Três roteiros do modelo grátis, aceitos ou recusados pelo código. Sem vídeo |
| `video` | Em *origem*, o número da última folha que você aprovou | O vídeo, em rascunho |
| `criticar` (opcional) | Em *origem*, o número de uma folha ou de um vídeo | PASSOU, NÃO PASSOU ou NÃO CONSEGUI CONFERIR, com a cena, o motivo e o que fazer |

Rodar a etapa seguinte é a sua aprovação. Para recusar, basta não continuar. A folha aparece na página da execução e em Releases, como rascunho visível só para quem tem acesso. Nada é publicado. Se roteiro ou cenas mudarem depois da aprovação, voz, cenas e montagem não rodam (`vbp/motor/previa.py`). Cena aprovada não é trocada nem desenhada depois do seu sim.

**A folha confere os arquivos de verdade** (`vbp/motor/provas.py`): baixa cada filmagem, com folga para a voz, e passa pelas conferências da produção: corte, tamanho, tremido, movimento, texto, pessoa e assunto. No alto aparece PODE IR PARA O VÍDEO ou AINDA NÃO PODE, com a imagem parada medida. Cena recusada fica marcada e precisa da etapa `trocar`; para a IA desenhar, escreva no pedido `13: desenhar`. A etapa `video` usa exatamente os arquivos guardados na folha, conferidos por SHA-256, e para antes da voz se um faltar, mudar ou estourar um limite. Folha feita antes desta mudança é recusada: rode `trocar` para gerar outra.

O movimento é medido, mas o tempo de cada cena ainda é estimado até a voz existir. Por isso a folha avisa quando está perto do limite, e o revisor confere de novo antes da montagem.

**Lista pronta** (`vbp/motor/lista.py`): o plano traz fala, filmagem e segundo de início. O programa reabre cada página, para se a licença mudou, baixa o trecho e mede. Aceita domínio público, CC0, CC BY e a [licença do Pixabay](https://pixabay.com/service/license-summary/), lida em 01/01/2027: permite uso comercial numa obra nova, não exige crédito e **proíbe distribuir o clipe solto**. Por isso as filmagens ficam só no rascunho, nunca no anexo público. Autor e link vão para os créditos mesmo assim.

**Pausas da voz:** o plano pode pedir `pausa_entre_frases` e, por trecho, `pausa` (segundos). O programa põe ou tira só silêncio, sem esticar a fala, e a filmagem da cena cobre a pausa. Se a filmagem acabar antes, o vídeo é barrado. `sem_barra` num trecho tira o aviso de barra preta só naquela cena.

**Trocar cenas** (`vbp/motor/troca.py`): olha primeiro o que já foi baixado, em todos os quadros guardados, e recusa imagem escura, barra preta, outro astro e lugar repetido. Se nada servir, faz uma busca curta só para aquela cena. Sem opção boa, a cena antiga fica e a folha avisa. O código compara cada cena antes e depois por SHA-256 e para se outra tiver mudado. A folha antiga deixa de valer: `video` com o número dela é recusado e informa qual vale.

**Dizer o que quer ver** (campo *pedido*, opcional): número da cena, dois pontos e o que buscar; ponto e vírgula entre cenas. Exemplo: `7: sunset over sea, senão desenhar; 13: cortar`. `cortar` tira a barra preta e mantém a filmagem. `senão desenhar` deixa a IA desenhar só se a busca falhar; o desenho aparece na folha e é o mesmo que vai para o vídeo. Com pedido, a busca traz filmagem e foto, e a IA julga pelo que foi pedido, não pelo plano do roteiro. Termos de 2 ou 3 palavras trazem mais opções. Português é traduzido.

| Etapa | O que faz | Com o quê |
| --- | --- | --- |
| 1. Pesquisa | Lê a Wikipédia em português e inglês e separa fatos. Fato sem a frase exata da fonte é descartado | Gemma 4 12B e código |
| 2. Roteiro | Segue o [formato de retenção](ROTEIRO-RETENCAO.md): a resposta só aparece depois de 60%. Preenche a história em passos, compara duas versões e conserta o que o checador recusa. Número fora dos fatos é recusado | Gemma 4 12B e código |
| 3. Voz | Quatro tomadas da voz Thiago; fica a mais clara e limpa | ZONOS3-Mini, faster-whisper e Praat |
| 4. Busca | Procura vídeos e fotos; só entram domínio público, CC0 e CC BY | Wikimedia, NASA, iNaturalist, Openverse e SigLIP 2 |
| 5. Escolha, na folha | Uma IA olha as candidatas, recusa texto, rosto, assunto errado e corte no meio, e fica com a mais bonita. Vídeo vem antes de foto e é estabilizado; se continuar tremido, é recusado | Gemma 4 12B, com visão, e FFmpeg |
| 6. Desenho, na troca | Quando o pedido permite, gera a imagem do trecho que ficou sem cena real e confere o corpo do bicho ou da pessoa. Com defeito, refaz até duas vezes; depois procura cena real entre as que sobraram | FLUX.2 klein 4B, Gemma 4 12B e código |
| 7. Revisor | Reprova o vídeo com animal errado, câmera tremida, troca de personagem (no modo de um animal só), mais de 40% de imagem parada ou mais de 6 s seguidos sem filmagem. Não monta o que reprovou | Código e Gemma 4 12B, sem contar à IA qual animal era esperado |
| 8. Montagem | Câmera calma, legenda, trilha e volume. Foto se aproxima até 4% por cena, sempre no mesmo sentido; filmagem não recebe zoom; o corte não dá tranco | Python e FFmpeg |
| 9. Conferência | Direitos, fala entendida no arquivo final e volume. Falha para o vídeo | Código |

**Crítico** (`vbp/motor/critico.py`): não aprova, não troca e não monta nada. A folha leva cerca de 10 minutos; o vídeo, de 15 a 35. A IA descreve cada imagem sem saber o que era esperado, e só depois a descrição é comparada com a fala. Só reprova animal errado e personagem que muda; o resto avisa. É um ajudante: a decisão é do Founder. Marque *lacrar* para dar a nota antes de ver o resultado. As [regras, os limites e o primeiro teste](REGRAS-DO-CRITICO.md) dizem o que ainda não foi provado. O revisor da etapa 7 continua igual e barra a montagem por conta própria.

## Jeito de contar e ângulo

Sem isso, todo vídeo segue os mesmos 13 passos e muda só o tema. O YouTube [não monetiza](https://support.google.com/youtube/answer/1311392?hl=pt-BR) vídeos com pouca variação ou feitos com modelo genérico, e a perda pode atingir o canal inteiro.

| Jeito | Quando usar |
| --- | --- |
| `misterio` (padrão) | Há uma resposta surpreendente |
| `mito` | Muita gente acredita em algo errado, **e a fonte cita esse erro**. Se não citar, o roteiro é recusado |
| `analogia` | O assunto é difícil de imaginar sem comparar com um objeto |

**Ângulo:** uma frase com o olhar do Founder sobre o tema. Entra no fecho como opinião, nunca como fato. É opcional, mas o relatório avisa quando falta.

**Conferir um vídeo que já existe:** `python scripts/mvp7_motor.py revisar PASTA`, com o `dossie.json` dentro. Prova: o vídeo do guepardo de 30/12/2026, em `tests/fixtures/motor-guepardo`, sai reprovado.

**Um animal só:** marque *um_so* ao rodar. O motor procura nas categorias do Wikimedia um autor com muitos vídeos do mesmo bicho, separa os animais dele pela pelagem e usa um só. Se faltar filmagem, para em vez de misturar. Por enquanto, só gato.

**Limite de tremido (3,0):** saiu de dois vídeos avaliados pelo Founder em 30/12/2026. No de nota 3, cinco das nove cenas passam do limite; no de nota 4, nenhuma.

## Corpo nos desenhos

**Corpo no desenho** (`vbp/motor/corpo.py`): a IA descreve as partes sem saber o que se espera, e o código procura cabeça que não aparece, cabeça ou rabo a mais, patas acima do possível e partes grudadas. O defeito só vale quando dois olhares concordam. De costas ou cortado pelo enquadramento não é defeito. Se nada resolver, a troca marca a cena na folha com "DESENHO COM DEFEITO"; no vídeo, a montagem para e diz qual cena trocar. Aprovar a folha marcada libera o desenho.

| Teste de 31/12/2026, uma tentativa | Resultado |
| --- | --- |
| Gato sem cabeça (trecho-05 da execução 52753286676) | Reprovado |
| 10 imagens boas do gato, rotuladas a olho antes do teste | Nenhuma reprovada por engano |
| trecho-09, orelha numa ponta e focinho na outra | **Passou.** Provável defeito que ela não viu |
| 13 desenhos do vídeo do polvo (52683778516) | Nenhum reprovado; um parece ter braços demais e **passou** |

| Redesenho da cena 6, só a imagem | O primeiro saiu igual ao do vídeo e foi reprovado; o segundo tem cabeça e foi aprovado, mas o corpo ficou torcido |

**É um defeito só, de um bicho só:** prova que pega cabeça que falta. Pose impossível, braço de polvo a mais e corpo com duas frentes ainda passam. Cada desenho leva cerca de 23 minutos na máquina gratuita, então uma cena teimosa pode somar mais de uma hora.

## Limites conhecidos

- **Sem pedido, a troca depende do que sobrou da busca.** Prova de 30/12/2026, com o céu vermelho: sem pedido, 2 de 5 cenas trocadas em duas rodadas; com pedido, as 4 restantes em 9,1 min. A cena 3 pediu céu azul e recebeu um pôr do sol nublado: só vieram 3 candidatas para o termo longo, e a IA aceitou uma que não era azul. Com `blue sky, white clouds` vieram 41, e o código passou a medir a cor quando o pedido diz "blue": saiu filmagem de céu azul em 8,9 min. O desenho no lugar da busca só foi provado em teste automático.
- **Um animal só é uma pista forte, não uma prova:** mesmo autor e mesma pelagem. Dois irmãos iguais passariam.
- **A busca acerta a gata, não a ação.** Na prova de 30/12/2026 ([execução](https://github.com/Mayerikson/Biblr/actions/runs/52811673385)) o motor achou sozinho 40 vídeos da mesma gata e as nove cenas passaram no revisor, mas "miando" e "rolando" vieram com ela parada.
- **O roteiro ainda não nasce das cenas.** No vídeo da gata Lumpa (nota 4), as falas foram escritas a partir do que ela fazia na filmagem; o motor ainda escreve antes e procura depois.
- **`mito`, `analogia` e o ângulo ainda não foram testados com o modelo real.** Só os testes automáticos passaram.
- **Gosto não é medido.** O motor sabe recusar defeito, não sabe se o vídeo prende. A nota continua sendo do fundador.
- **Mixkit fica fora da automação:** os termos proíbem baixar por robô em massa. **Pexels** não estava emitindo chave nova em 30/12. O que usar quando uma fonte cai: [fontes de imagem](FONTES-DE-IMAGEM.md).
- **Wikipédia é fonte secundária.** Saúde, dinheiro, política e notícia exigem revisão humana antes de publicar.
- **Imagem gerada** aparece marcada no relatório e no dossiê, para o aviso de conteúdo sintético.
- O tema digitado aparece no registro público do GitHub. Não usar assunto confidencial.

**Salmos desenhados** não são do MVP 7: ficam no MVP 3 e só usam peças deste motor. Ver [SALMOS.md](../mvp3/SALMOS.md).
