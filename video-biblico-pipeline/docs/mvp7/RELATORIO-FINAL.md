# MVP7: relatório final

> **CONGELADO pelo Founder em 01/01/2027.** O Sandeco é o principal. O motor é o plano B: fica guardado, funciona e não recebe mais trabalho sem decisão nova.

## O que saiu

A prova pedia dois de três vídeos com nota 4. **Nenhum chegou a 4.**

| Vídeo | Nota do Founder | Quem fez o roteiro e as cenas |
| --- | --- | --- |
| Gato e polvo | 3,5 cada | O motor sozinho |
| Céu vermelho | Sem vídeo: barrado por imagem parada | O motor sozinho |
| **Coruja** ([ficha](fichas/coruja-53076882886.json), execução 53076882886) | **3,9** | O Claude escreveu e escolheu; o motor montou |

**Defeitos da coruja, ditos pelo Founder:** a voz não combina, parece colagem e o roteiro não prende.

## Último teste: o modelo grátis escreve o roteiro?

**Não, neste teste.** O Gemma recebeu as 28 filmagens descritas, três fatos conferidos e o molde da história. Uma rodada, três versões, nenhuma fala corrigida: **três recusadas**. Todas misturaram espécies demais (7, 6 e 5, contra o limite de 3). Duas também trazem frase sem fato por trás, que o código não pegou. [As três, como vieram](provas/coruja-roteiros-do-gemma.md).

## Usar sem o Claude

Tudo no site do GitHub, sem instalar nada. R$ 0.

1. Abra [Motor MVP 7](https://github.com/Mayerikson/Biblr/actions/workflows/motor-mvp7.yml) e clique em **Run workflow**. Deixe a branch em `main`.
2. Em *etapa*, escolha `previa`. Em *tema*, escreva a pergunta do vídeo. Clique no botão verde **Run workflow**.
3. Espere a marca verde (de 20 a 30 min) e abra a execução. A prévia aparece na página. O número da execução é o final do endereço, depois de `/runs/`.
4. Gostou? **Run workflow** de novo: *etapa* `storyboard`, *origem* com o número da prévia. Leva de 1 a 2 horas e entrega a folha das cenas.
5. Leia o alto da folha:
   - **PODE IR PARA O VÍDEO:** siga para o passo 6.
   - **AINDA NÃO PODE:** rode `trocar`, com *origem* da folha e, em *cenas*, os números ruins, como `3, 7`. Use sempre o número da folha mais nova. Duas trocas sem melhorar: troque de tema.
6. Rode `video`, com *origem* da folha aprovada. Leva cerca de 20 minutos.
7. Abra [Releases](https://github.com/Mayerikson/Biblr/releases), entre no rascunho **motor-** com o número da execução e baixe em **Assets**: `video.mp4`, `legendas.srt`, `creditos.txt` e `ficha.json`.

Deu erro em vermelho: o vídeo não saiu e nada foi publicado. Não precisa consertar; comece outro tema.

**Com filmagens escolhidas à mão** (foi assim a coruja): a etapa `lista` substitui os passos 2 a 5, mas alguém precisa escrever o arquivo com falas, filmagens e fatos, como o [da coruja](provas/coruja.json). Sem isso, não use.

## Qualidade esperada

- **Sozinho: até 3,5,** só em tema de animal com muita filmagem livre. Em outro tema, o vídeo pode nem sair.
- **Com roteiro e cenas feitos pelo Claude:** 3,9 na única vez com esta voz e estas filmagens.
- **Serve para:** rascunho, teste de tema e emergência sem token. **Não serve para:** vídeo principal do canal, história emotiva ou mais de 1 minuto.
- Conferir fatos e créditos antes de publicar. A pesquisa usa só a Wikipédia.
- O repositório é público: quem tem conta no GitHub pode baixar a cópia de trabalho do vídeo por 30 dias.

## O que aprendemos

1. **Escrever a fala a partir da filmagem** zerou a imagem parada (era 98% na coruja). Mesmo assim não bastou: várias corujas diferentes parecem colagem.
2. **Filmagem certa não faz roteiro bom.** O que faltou foi história e voz.
3. **O código recusa bem o que conta** (espécie, repetição, número, licença) e não percebe frase vazia nem falta de emoção.

**Reaproveitar:** conferência de licença e créditos, pausas da voz, medidor de imagem parada, folha de aprovação e ficha. **Não repetir:** modelo grátis como autor ou juiz, e muitos bichos diferentes na mesma história.

## Para descongelar

Só com decisão nova do Founder e uma novidade concreta em **voz** ou em **roteiro**. Mais filmagem não resolve os defeitos que ele apontou.

**Não medido:** tokens do Claude. **Medido:** 6.217 tokens do modelo local e 13 minutos no teste de roteiro. **Falta:** a comparação completa com o Sandeco, que é da conversa central.
