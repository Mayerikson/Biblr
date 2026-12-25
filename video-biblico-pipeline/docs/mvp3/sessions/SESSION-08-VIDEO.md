# Sessão 08 — VIDEO

Data: 25/12/2026. Entrega ativa: BIBLR-MVP3-ENGINE-001, ACTIVE no AVP (`e781eba`). Classificação: IN-SCOPE.

**Status: PASS**, para o vídeo sem som: as nove cenas têm **nota 4** do Founder e somam 55,0 s. A cena 1 foi avaliada na sessão 07. A PASS não cobre celular real, voz, som nem a montagem final.

O lote 1, com a cena 7, foi aprovado com **nota 4** do Founder na revisão 3. O lote 2 também: **nota 4** para a cena 8 e para a revisão 2 da cena 9, que antes tinha 3,8. O lote 3 também: **nota 4** para as cenas 2, 3 e 4, depois de correções nas cenas 2 e 4. No lote 4, a cena 5 recebeu **nota 4** e a cena 6 recebeu 3,8 e depois **4**, na revisão 2.

| Item | Valor |
|---|---|
| SHA inicial | `e5692f7` (`main`, com as PRs #366 e #367) |
| SHA final | O do merge, se o Founder integrar |
| Gasto | R$ 0 |
| Independência | `independent: false`: o Claude escreveu o código, conferiu e fez este relatório |

![Seis momentos da cena 7](../evidence/s08-video/folha-cena-7.jpg)

## Cena 6, revisão 2

**Notas do Founder no lote 4:** cena 5, **4**. Cena 6, revisão 1, **3,8**: "personagens anda de lado". Revisão 2, **4**.

**Causa:** a revisão 1 usou o perfil, com a rota quase deitada. O mesmo comentário já tinha sido feito na cena 7, e este relatório já dizia que a cena 6 devia usar a vista de três quartos. Foi erro de execução.

| O que mudou | Como |
|---|---|
| Vista | Três quartos, de frente para quem assiste, com o rosto aprovado na cena 7 |
| Rota perto de Harã | Desce na diagonal, para sudoeste, em vez de seguir para oeste. Passa a leste do traçado do manifesto e volta a ele em 36,3° L; 33,5° N |
| Passada | A da cena 2, 30% mais curta, para o manto cobrir as pernas. Ritmo de cerca de 0,8 ciclo por segundo |
| Câmera | Mais perto no começo; cidade e nome ficam inteiros até o fim |

| Medida | Revisão 2 |
|---|---:|
| Render, em duas execuções | 36 e 37 s |
| Memória no render, Python e FFmpeg | 225 e 285 MB |
| Arquivo | 4.9 MB |
| Nove cenas, versões atuais, soma do render | cerca de 291 s |

**Contraevidências**

- As figuras continuam pequenas; no celular em pé, os pés quase não se notam.
- Quando o pé direito avança, um pouco da perna ainda aparece sob o manto.
- No fim, Abrão chega perto da legenda, sem tocá-la.
- A rota, que já era aproximada, se afasta do manifesto perto de Harã.

**Total das nove cenas:** 55,0 s aceitos, R$ 0 por segundo aceito e cerca de 5,3 s de render por segundo, nas versões atuais. Versões recusadas, amostras e repetições não entram nessa conta. O tempo do Founder não foi medido.

## Lote 4: cenas 5 e 6, revisão 1

As imagens da cena 5 valem; a folha da cena 6 já mostra a revisão 2. O texto da cena 6 abaixo descreve a revisão 1.

![Seis momentos da cena 5](../evidence/s08-video/folha-cena-5.jpg)

![Seis momentos da cena 6](../evidence/s08-video/folha-cena-6.jpg)

**Cena 5.** Abrão, com cor, está sozinho no mapa. Contornos de famílias são riscados em volta dele e se espalham em todas as direções, até sair pelas bordas. A câmera se afasta. Depois de riscado, cada contorno fica parado.

- **Formas iguais, sem cor e simples:** três mantos com capuz, dois grandes e um pequeno. Mesmo traço e mesmo tamanho para todas.
- **Sem fronteira nem povo:** a malha é torta, cobre terra e mar do mesmo jeito e não usa dado geográfico.
- O estilo foi mantido; não precisei da alternativa, que era só Abrão e o mapa.

**Cena 6.** A linha volta a andar a partir de Harã. Abrão vai na frente, com Sarai e Ló, com a passada aprovada na cena 2. A linha segue adiante deles e vira para o sul.

| Diferença do manifesto | Motivo |
|---|---|
| Mapa com 400 pontos por grau, num recorte menor | A câmera destas cenas chega perto; com 300, o desenho ficaria borrado |
| Câmera da cena 5, de 3,6 a 7,9 graus de largura | Começa mais perto, e o afastamento fica mais claro |
| **O começo da rota da cena 6 segue mais para oeste** | As figuras andam para onde olham. No manifesto, elas desceriam de lado |
| As figuras param antes da curva para o sul | Quem mostra o rumo sul é a linha |
| Símbolo da cidade na cena 6 | Continuidade com as cenas 2 a 4 |

| Medida | Cena 5 | Cena 6 |
|---|---:|---:|
| Duração | 8,1 s | 6,8 s |
| Render, em duas execuções | 36 e 35 s | 32 e 31 s |
| Memória no render, Python e FFmpeg | 218 e 285 MB | 224 e 285 MB |
| Arquivo | 12.7 MB | 5.7 MB |
| Se aprovada, render por segundo aceito, com a repetição | 9 s | 9 s |

**Mapa das cenas 5 e 6:** pico de 1,24 GB. Gasto: R$ 0. Quadros idênticos nas duas execuções.

**As nove cenas em sequência:** 1.650 quadros, 55,0 s, como no manifesto. A soma do render das versões atuais é de cerca de 287 s. A emenda serve só para ver a continuidade; a montagem é da sessão 10.

**Contraevidências do lote 4**

- **Cena 5:** os mantos com capuz podem lembrar presépio ou freiras. São genéricos de propósito, mas a leitura é do Founder.
- **Cena 5:** o quadro final fica cheio. Os contornos passam por trás da legenda e sobre rios e montes.
- **Cena 5:** a primeira legenda termina com um "e" solto, pela regra de divisão do motor.
- **Cena 6:** as figuras são pequenas, e os pés quase não se notam no celular em pé.
- **Cena 6 para a 7:** as figuras saem andando para oeste e reaparecem chegando pelo nordeste. A linha liga os dois trechos.
- No celular em pé, os contornos viram um padrão: lê-se "muita gente", não cada família.

## Lote 3 aprovado

**Nota 4 do Founder para as cenas 2, 3 e 4, em 25/12/2026**, cada uma citada por ele.

## Cena 4, revisão 4: corte no lugar do giro

Em 25/12/2026, o Founder escolheu a **opção 1**. Ninguém gira na tela.

| Plano | Tempo | O que mostra |
|---|---|---|
| 1 | 0 a 5,93 s, primeira frase | Abrão, de perfil, de frente para Sarai e Ló, com a cidade ao lado. Ele abaixa a cabeça e a ergue; os parentes respondem com a cabeça. Câmera aproxima |
| 2 | 5,93 a 9,7 s, segunda frase | Mais perto. Abrão já voltado para o terreno aberto, com Sarai, Ló e a cidade junto dele. Ele olha o chão e ergue o rosto. Vento e poeira crescem |

- O corte entra junto com "Deve ir à terra que Deus mostrará."
- O plano 2 usa o desenho das figuras aprovado nas cenas 7 e 8. O plano 1 usa o perfil das cenas 2 e 3.
- **Muda a ação do manifesto**, que ainda diz "Abrão se vira devagar". A opção foi autorizada; o texto do manifesto muda em PR separada, se a cena for aprovada.
- O código do giro recusado saiu.
- **Defeito achado e corrigido antes da entrega:** o brilho do Eufrates, fora do quadro, voltava como um tracinho claro solto em 83 quadros da cena 4. As outras cenas não tinham o defeito e continuam idênticas.

## Cena 4, revisão 3: resposta do Founder

**Comentário, em 25/12/2026, sem número:** "está parecendo um boneco de Olinda girando" (erros de digitação corrigidos). Não registro nota, porque ele não deu.

**Causa:** o corpo tem volume, mas gira inteiro, como um bloco em volta de um eixo. Cabeça, ombros e quadril viram quase juntos, os braços ficam pendurados e não há troca de peso.

| Opção apresentada em seguida | O que muda | Consequência |
|---|---|---|
| **1. Trocar o giro por um corte (recomendada)** | Primeiro plano: Abrão voltado para os parentes. Corte. Segundo plano, mais perto: ele já voltado para o terreno aberto, com vento, cabeça e olhar | Ninguém gira na tela. Muda a ação do manifesto, que pede "Abrão se vira devagar" |
| 2. Giro em etapas | Olhos e cabeça primeiro, depois ombros, quadril e pés, com peso e braços atrasados | Mantém o manifesto. Três tentativas de giro já falharam; o risco é alto |
| 3. Deixar a cena 4 para depois | Segue para as cenas 5 e 6 | A cena 4 continua sem aprovação |

## Cena 4, revisão 3: correção autorizada

Em 25/12/2026, depois da parada, o Founder escolheu a **opção A**: giro com volume, só na cena 4.

| Parte | Como gira agora |
|---|---|
| Ombros e braços | O braço de lá some atrás do tronco; o de cá passa à frente |
| Manto | 14 dobras em volta do corpo: entram por um lado e saem pelo outro. A barra ondula junto |
| Véu | A aba de trás cresce e a da frente fecha na borda do rosto |
| Rosto e barba | Presos em volta da cabeça; o nariz avança para o lado do giro |
| Luz | Não gira: fica sempre do mesmo lado da tela |
| Pés | Um por vez, sem se cruzar |

- Abrão, Sarai e Ló usam o mesmo desenho novo nesta cena. Cores, véus, barbas, faixas e bolsa são os mesmos.
- **As outras cenas não mudaram:** 1, 2, 3, 7, 8 e 9, refeitas, saíram idênticas.
- A borda creme e a sombra, do estilo Atlas, continuam.
- O corpo gira até cerca de 60 graus para cada lado. Não há desenho de costas.

## Cena 4: segunda nota e parada

| Campo | Registro |
|---|---|
| Nota da revisão 2 | **3,9**, dada pelo Founder em 25/12/2026, sem dizer a cena. Registrei na 4, a única em que alguém se vira |
| Motivo, nas palavras dele | "quando os personagens viram, parecem pedaço de papel recortado" (erros de digitação corrigidos) |
| Cenas 2 e 3 | Sem nota nessa resposta |

**Causa:** o corpo não gira de verdade. Só mudam o rosto, a ponta da faixa e os pés, e a figura estreita até 11%. Ombros, braços, véu e dobras do manto ficam sempre de frente. A borda creme e a sombra, que são do estilo Atlas, reforçam a impressão.

| Opção apresentada | O que muda | Consequência |
|---|---|---|
| **A. Giro com volume (recomendada)** | Ombros, braços, véu, dobras e luz mudam com o ângulo; um braço passa à frente e o outro some atrás | Só a cena 4. É desenho novo e pode exigir ajuste |
| B. Sem giro na tela | Abrão já aparece voltado para o terreno aberto; só cabeça, olhar e tecido se movem | Mais simples, mas a cena fica mais parada, e o manifesto pede que ele se vire |
| C. Tirar a borda de papel das figuras | Menos aparência de recorte em todo o vídeo | Muda o estilo aprovado e obriga a refazer e reavaliar as cenas 1, 7, 8 e 9 |

## Lote 3, revisão 2: resposta do Founder

| Campo | Registro |
|---|---|
| Nota | **3,5**, dada pelo Founder em 25/12/2026, sem dizer a cena. Registrei nas cenas 2 e 4, as únicas do lote em que os pés se movem |
| Motivo, nas palavras dele | "o problema é como movimenta os pés" (erros de digitação corrigidos) |
| Cena 3 | Sem nota nessa resposta |

| Causa | Correção |
|---|---|
| O pé era uma tábua sempre reta | Pousa de calcanhar, assenta, ergue o calcanhar com a ponta no chão e passa baixo. Pé, sandália e tornozelo têm desenho novo |
| Passo de 1,31 a 1,39 ciclo por segundo | De 0,87 a 0,91; a cena 1 tem 0,86 |
| A rota inclinada deixava um pé num "degrau" | A chegada ficou mais deitada na tela |
| A saia abria e fechava como sino | O pano acompanha menos o pé |
| Os pés trocavam sem apoio duplo | Há sempre um instante com os dois no chão, e o pé apoiado não escorrega |
| Na cena 4, o pé que girava mudava de forma e pulava | O pé gira inteiro, mais baixo e mais devagar |

As posições em Harã mudaram um pouco, por causa da rota; por isso refiz também a cena 3. O resto não mudou. É a única correção das cenas 2 e 4 pela regra do AVP.

## Lote 3: cenas 2, 3 e 4

![Seis momentos da cena 2](../evidence/s08-video/folha-cena-2.jpg)

![Seis momentos da cena 3](../evidence/s08-video/folha-cena-3.jpg)

![Seis momentos da cena 4](../evidence/s08-video/folha-cena-4.jpg)

**Cena 2.** A linha chega a Harã. Terá, Abrão, Sarai e Ló andam até a cidade, freiam e param, na ordem da cena 1. O aviso do nome continua da cena 1 sem salto e sai no tempo certo; depois a faixa se recolhe.

**Cena 3.** Terá perde a cor e some do papel. O lugar dela fica vazio. Os outros continuam onde estavam; só o tecido se move. Sem corpo, túmulo ou gesto de luto.

**Cena 4.** Na versão atual, dois planos: Abrão diante dos parentes e, depois do corte, voltado para o terreno aberto. Ele não anda. O vento cresce, e uma poeira baixa corre pelo terreno.

| Diferença do manifesto | Motivo |
|---|---|
| **O fim da rota chega a Harã pelo leste** | No manifesto, o último trecho sobe e muda de lado; as figuras andariam de costas ou de lado. O trajeto já é aproximado. O resto da rota da cena 1 não muda |
| Onde param | À direita da cidade, para não cobri-la |
| Câmera das três cenas | Todos e a cidade cabem no quadro; a cena 4 começa mais perto, para o corte ficar claro |
| **Terá com traços de rosto**, e os quatro também de perfil | Os traços aprovados na cena 7, agora de lado. A cena 1 continua sem traços |
| **Corte no lugar do giro na cena 4** | O manifesto pede que Abrão se vire devagar; o giro não convenceu em três versões |
| Poeira | Proposta na sessão 07 |

| Medida | Cena 2 | Cena 3 | Cena 4 |
|---|---:|---:|---:|
| Duração | 3,5 s | 3,2 s | 9,7 s |
| Render, em duas execuções | 19 e 17 s | 25 e 24 s | 33 e 33 s |
| Memória no render, Python e FFmpeg | 223 e 287 MB | 403 e 284 MB | 223 e 286 MB |
| Arquivo | 4,0 MB | 2,6 MB | 6,3 MB |
| Render por segundo aceito, com repetições e versões anteriores | 21 s | 31 s | 65 s |

**Mapa de Harã:** pico medido de **1,07 GB**, contra 1,4 GB estimados na sessão 06. Gasto: R$ 0. Quadros idênticos nas duas execuções.

**Contraevidências do lote 3**

- **Cena 4:** são 9,7 s sem ninguém andar. É a que mais pode parecer parada. No primeiro plano, só cabeças, tecido, poeira e câmera se movem.
- **Cena 3:** só Terá muda. Depois que ele some, resta 0,7 s com pouca ação.
- **Cena 2:** a passada é nova e a cena 1 mantém a antiga, com o pé reto. A diferença se vê de perto.
- De perfil na cena 3 e de frente na cena 4: a mudança acontece no corte.
- A cidade é um símbolo genérico, com torres; não representa a Harã histórica.
- No celular em pé, "Harã" e as legendas se leem. O giro, os rostos e a poeira quase somem.

## Cena 9, revisão 2: resposta do Founder

| Campo | Registro |
|---|---|
| Nota | **3,8**, dada pelo Founder em 25/12/2026. Ele não disse a cena; registrei na 9, porque só nela há pedra |
| Motivo, nas palavras dele | "o problema é a transição quando pega e coloca a pedra, fica estranho" (erros de digitação corrigidos) |
| Cena 8 | Sem nota nessa resposta |
| **Nota seguinte** | **4**, em 25/12/2026. Perguntei as notas da cena 8 e da revisão 2 da cena 9, e ele respondeu "nota 4". Registrei 4 para as duas |

| Causa, medida quadro a quadro | Correção |
|---|---|
| A pedra ia do peito ao altar em 4 quadros. A mão andava até 0,23 da altura do corpo por quadro | No máximo 0,06 por quadro. Agora ele pega, segura, ergue junto ao peito, vira e baixa |
| Três pedras em 3,35 s | Duas pedras. A cena abre com 9 assentadas, e não 8 |
| Os cotovelos invertiam de uma vez | Pendem sempre para baixo |
| O corpo inclinava inteiro, como uma tábua | O tronco se curva a partir do quadril; ao abaixar, quem dobra são as pernas |
| A borda e a sombra da pedra mudavam num só quadro | Passam aos poucos, em 0,2 s, com a pedra parada |

Mapa, árvore, altar, câmera, luz e legenda não mudaram. Foi a única correção da cena 9.

## Lote 2: cenas 8 e 9

![Seis momentos da cena 8](../evidence/s08-video/folha-cena-8.jpg)

![Seis momentos da cena 9](../evidence/s08-video/folha-cena-9.jpg)

**Cena 8.** Abrão está no ponto onde parou na cena 7, agora sozinho. O quadro inteiro clareia e volta ao normal na pausa. O vento cresce junto: véu, faixa, manto e copa respondem, e folhas se soltam. Ele ergue um pouco o rosto. A câmera se aproxima devagar.

- **Sem forma nem fonte de luz:** a claridade é um número só por quadro. Todo ponto da imagem passa pela mesma conta, e a sombra das bordas some junto.
- Sem raio, terra destacada, multidão ou símbolo.

**Cena 9.** Abrão assenta uma pedra que já tem nas mãos, abaixa-se, pega outra, carrega e assenta. A última fica no lugar aos 3,35 s; a fala estimada acaba aos 3,5 s. A câmera para, e o vento continua até o último quadro.

- **Altar:** 11 pedras brutas, com 60% da altura de Abrão, como propôs a sessão 07. Tem 251 px de altura no fim, ou 51 px no celular em pé.
- Sem animal, fogo, sangue ou inscrição.

| Diferença do manifesto | Motivo |
|---|---|
| **A cena 9 abre com 9 pedras assentadas**; Abrão coloca 2 | Em 3,5 s não cabem 11 pedras num ritmo crível |
| **Pedras soltas ao lado dele** | Não estão no manifesto; são de onde ele tira as pedras |
| **Altar a leste do ponto** | A árvore ficou a oeste, na cena 7 |
| Câmera da cena 9 | De 1,34 a 1,48 grau, e não de 1,3 a 1,7, para o altar continuar grande |
| Câmera da cena 8 | Um pouco mais aberta, para a copa caber inteira |
| Folhas que se soltam | Acrescentadas, para dar movimento à cena quase parada |

O aviso, as etiquetas e os nomes de lugar não aparecem nas cenas 8 e 9, como no manifesto. O ponto de Siquém fica, sem nome.

| Medida | Cena 8 | Cena 9 |
|---|---:|---:|
| Duração | 6,6 s | 4,9 s |
| Render, em duas execuções | 43 e 46 s | 37 e 37 s |
| Memória no render | 219 e 293 MB | 235 e 285 MB |
| Arquivo | 6,0 MB | 3,5 MB |
| Render por segundo aceito, com repetições e versões recusadas | 13 s | 45 s |

Gasto: R$ 0. Quadros idênticos nas duas execuções. O mapa é o mesmo da cena 7.

**Contraevidências do lote 2**

- **Abrão não anda na cena 8.** O movimento é vento, folhas, rosto, luz e câmera. É a cena com mais risco de parecer parada.
- Na cena 9, só uma pedra é pega do chão. O altar é visto sendo terminado, não construído desde o início.
- Pegar, carregar e assentar leva 1,55 s: ainda é ágil para uma pedra desse tamanho.
- A legenda da cena 8 se divide em "O Senhor aparece a Abrão e". O "e" sobra no fim da linha. É a regra do motor, que não mudei.
- Do corte da cena 8 para a 9, o altar já surge com duas fiadas e uma pedra da terceira.
- Os braços, ao carregar, parecem tubos lisos, sem dobra de tecido.
- No celular em pé, o altar e o gesto são claros. O rosto e as folhas soltas quase somem.

## Revisão 3: correção autorizada, nota 4

**Nota 4 do Founder, em 25/12/2026.** Vale só para a cena 7.

Em 25/12/2026, depois da parada, o Founder escolheu a **opção A**: traços simples no rosto, com mudança na ficha de Abrão, Sarai e Ló.

| O que mudou | Detalhe |
|---|---|
| Rosto | Olhos, sobrancelhas e nariz; formato com maçãs e queixo |
| Boca | Um traço discreto. **Não estava na opção A**: acrescentei para o rosto não parecer incompleto |
| Barba de Abrão e de Ló | Nasce sob o véu e contorna o rosto, com bigode e fios |
| Véu | Uma peça só, sem emenda, com dobras |

- **Só as cabeças mudaram.** Comparei os 144 quadros com a revisão 2: corpo, passos, mapa, árvore, câmera e nomes são os mesmos.
- **Ficha:** os traços estão em `cena-7.json`. O manifesto ainda diz "sem traços de rosto"; a mudança será proposta em PR separada.
- **Sem rosto, sem cena:** de frente, o código agora recusa figura com o oval liso.
- A cena 1 continua de perfil e sem traços.

## Segunda nota e parada

| Campo | Registro |
|---|---|
| Nota da revisão 2 | **3,8**, dada pelo Founder em 25/12/2026. Não aprovada |
| Motivo, nas palavras dele | "vi que o rosto está estranho" (erros de digitação corrigidos) |

**Causa:** a ficha aprovada na sessão 06 pede figuras "sem traços de rosto". De perfil, isso passa. De frente, o rosto vira um oval liso. Em Abrão e Ló, a barba tem o topo reto e parece uma máscara. O véu tem ainda uma emenda visível no alto da cabeça.

| Opção apresentada | O que muda | Depende de |
|---|---|---|
| **A. Traços simples (recomendada)** | Olhos, sobrancelhas e nariz discretos; barba que sobe até o véu; véu sem emenda | Mudar a ficha dos personagens. A cena 1 continuaria sem traços |
| B. Sem traços | Cabeça um pouco virada, contorno de nariz e sombra do véu; mesmos acertos na barba e no véu | Só a autorização para mais uma correção |
| C. Parar | A cena 7 fica sem aprovação; as cenas 8 e 9 dependem dela | — |

A proibição de mostrar rosto, mão ou silhueta de Deus não muda em nenhuma opção.

## Revisão 2: resposta do Founder

| Campo | Registro |
|---|---|
| Nota da revisão 1 | **3,5**, dada pelo Founder em 25/12/2026. Abaixo de 4: não aprovada |
| Motivo, nas palavras dele | "o problema é que os personagens andam de lado" (erros de digitação corrigidos) |

**Causa:** a rota desce no mapa, mas as figuras estavam de perfil. Elas iam para baixo olhando para a esquerda.

**Correção:** Abrão, Sarai e Ló têm agora um desenho de três quartos, de frente para quem assiste e no rumo da rota. Os pés avançam para baixo, e braços, joelhos e barra do manto acompanham o passo. Cores, véus, barbas, faixas e bolsa são os mesmos. Mapa, rota, câmera, árvore, tempos e pontos de parada não mudaram.

**Limite:** o cajado de Terá não tem esse desenho, e o código recusa a cena se ele for pedido. A cena 6 também desce o mapa e deve usar esta vista. A cena 1 segue de perfil, como foi aprovada.

Pela regra do AVP, esta era a única correção.

## 1. Plano de lotes

| Lote | Cenas | Risco novo | Duração | Render previsto | Gasto | Estado |
|---|---|---|---:|---:|---:|---|
| 1 | 7 | Mapa de Siquém, carvalho, figuras que chegam e param | 4,8 s | 24 a 48 s | R$ 0 | **Aprovado, nota 4 na revisão 3** |
| 2 | 8 e 9 | Luz no quadro inteiro, altar pedra a pedra | 6,6 + 4,9 s | 59 a 114 s | R$ 0 | **Aprovado: 4 na cena 8 e 4 na cena 9, revisão 2** |
| 3 | 2, 3 e 4 | Mapa de Harã, Terá some, Abrão se vira | 3,5 + 3,2 + 9,7 s | 83 a 163 s | R$ 0 | **Aprovado: 4 nas cenas 2, 3 e 4** |
| 4 | 5 e 6 | Formas de família, saída de Harã | 8,1 + 6,8 s | 76 a 147 s | R$ 0 | **Aprovado**, nota 4 nas duas |

O lote 1 vem primeiro porque o mapa e o carvalho servem também às cenas 8 e 9. Cada lote espera a nota do anterior.

O plano foi enviado ao Founder na conversa antes do clipe. Ele tinha indicado a cena 7 como exemplo de primeiro lote.

## 2. Cenas

| Cena | Duração | Nota do Founder | Onde baixar |
|---|---:|---|---|
| 1 | 7,4 s | **4**, dada em 25/12/2026, na sessão 07 | Clipe de 10,4 s, anexo da sessão 07. Não foi alterado |
| 2 | 3,5 s | **3,5** na revisão 1; **4** na revisão 2 | `cena-2.mp4`, anexo da conversa da sessão 08 |
| 3 | 3,2 s | **4** | `cena-3.mp4`, anexo da conversa da sessão 08 |
| 4 | 9,7 s | **3,5** na revisão 1; **3,9** na revisão 2; revisão 3 recusada em comentário; **4** na revisão 4 | `cena-4.mp4`, anexo da conversa da sessão 08 |
| 5 | 8,1 s | **4** | `cena-5.mp4`, anexo da conversa da sessão 08 |
| 6 | 6,8 s | **3,8** na revisão 1 ("personagens anda de lado"); **4** na revisão 2 | `cena-6.mp4`, anexo da conversa da sessão 08 |
| 7 | 4,8 s | **3,5** na revisão 1; **3,8** na revisão 2; **4** na revisão 3 | `cena-7.mp4`, anexo da conversa da sessão 08 |

| 8 | 6,6 s | **4** | `cena-8.mp4`, anexo da conversa da sessão 08 |
| 9 | 4,9 s | **3,8** na revisão 1; **4** na revisão 2 | `cena-9.mp4`, anexo da conversa da sessão 08 |

- SHA-256 de `cena-7.mp4`: `0afb14a3f7bd3d843f0ccf748f7a608cba242697b2b8fbde3b37b33b58a11268`.
- O repositório não versiona MP4. O código refaz o clipe.
- `cena-8.mp4`: `1056efb56a05a606a0ee279daa9a62f151f77b7c8aeced48635e397d46dc99ab`.
- `cena-9.mp4`: `eded5dce68362e20f92df5b0279ffde6a2e489ff5f9281adcafb7aa4d345089d`.
- `cena-2.mp4`: `7a9a241c11dc8e024ec59a829bb91acf637052371a79b6ff96e5cd0416aa887d`.
- `cena-3.mp4`: `7451debec9d73c8888b05ae18e627073bf5c489baf63aaa8613bda4168802032`.
- `cena-4.mp4`: `d1b644519bcda322df9e7156f166d55da02a0c759e63c1f2c276b00ebf88fe3f`.
- `cena-5.mp4`: `da71feec9b6f3645e5d043ca6f4cc0ad17e9482d1f7be52763a85305b3e51e47`.
- `cena-6.mp4`, revisão 2: `d39b8c0b7563f704b613d5dd9bed8fed9b6dd4e4db54c532d75578fb8c17993d`.
- **Soma:** 55,0 s de 55,0 s, todos aprovados. Cada cena tem exatamente os quadros do manifesto.
- A cena 1 ainda precisa ser cortada em 7,4 s na montagem; os 3 s finais eram só do teste.

## 3. O que mudou, ponto por ponto

| Ponto pedido | Na cena 7 |
|---|---|
| Movimento real | As três figuras andam com passos, freiam e param. O pé apoiado não sai do lugar no mapa, conferido em todos os quadros. As folhas, o manto e a água se movem até o fim |
| Continuidade | Abrão, Sarai e Ló usam as cores e a aparência da cena 1, lidas do mesmo arquivo, agora em três quartos. Mesma letra, rota, legenda e ordem de marcha |
| Carvalho junto de Siquém | A 0,12 grau do ponto, com a copa por cima dele. No manifesto, eram 0,15 grau, do outro lado |
| Fora da zona da legenda | A zona começa em 788 px. O ponto fica no máximo em 765 px e o pé da árvore em 746 px |
| Avisos | Nenhum nesta cena: o manifesto põe os dois nas cenas 1 e 2 |
| Etiquetas | Nenhuma: os nomes foram citados primeiro na cena 1 |

As cenas 2, 3, 4, 8 e 9 têm seções próprias. As cenas 5 e 6 também.

## 4. Diferenças em relação ao manifesto

O manifesto e o roteiro não mudaram. Os ajustes estão em [`cena-7.json`](../evidence/s08-video/cena-7.json). Com a nota 4, serão propostos no manifesto em uma PR só, junto com os das cenas 8 e 9, que usam a mesma árvore e o mesmo lugar.

| Ajuste | Manifesto | Clipe | Motivo |
|---|---|---|---|
| **Lado do carvalho** | Leste do ponto | Oeste | As figuras chegam pelo nordeste e passariam atrás da árvore |
| Câmera, no início | 33,0 N, 2,9 graus de largura | 32,6 N, 3,0 graus | O ponto começava sob a legenda |
| Câmera, no fim | 32,36 N, 1,9 grau | 32,49 N, 2,1 graus | Caber o nome Canaã acima da árvore |
| **Começo da rota** | 0,80 | 0,897 | Em 4,8 s, as figuras teriam de correr |
| Onde param | Em fila, na linha | Lado a lado; Abrão junto à árvore | Em fila, uma cobriria a outra |
| Nome Siquém | À esquerda do ponto | À direita, um pouco abaixo | A árvore ficou à esquerda |
| Nome Canaã | 32,62 N | 33,02 N | Ficava no caminho das figuras |

**Efeito nas cenas 8 e 9:** a árvore e Abrão devem começar nestes novos lugares. O altar, previsto a oeste, teria de ir para outro lado, porque ali está a árvore.

## 5. Medições

| Medida | Cena 7 | Cena 1 (sessão 07) |
|---|---:|---:|
| Render | 24 e 25 s, em duas execuções | 54 s |
| Por quadro | 0,17 s | 0,17 s |
| Memória no render | 218 MB no Python e 284 MB no FFmpeg, picos separados | 230 e 287 MB |
| Arquivo | 6,4 MB | 14,8 MB |
| Repetição | Quadros idênticos nas duas execuções | Idênticos |

**Memória do mapa de Siquém: a estimativa de 1,6 GB estava alta.** Medi **1,24 GB** em três execuções, com 4554 x 3600 pontos e cerca de 4 s cada. É o código da sessão 07, na área do manifesto.

**Custo por segundo aceito:** 4,8 s a R$ 0, com 5,2 s de render por segundo aceito. Contando as versões não aceitas e as repetições, foram 195 s de render, ou 41 s por segundo aceito. A conta não inclui amostras, desenvolvimento nem o tempo do Founder, que não foi medido.

**Ressalva:** o código pede compressão "medium, crf 18", mas este ambiente trocou por "veryfast, crf 15". Em outra máquina, tempo e tamanho mudam.

## 6. Versão de celular

Fiz `cena-7-celular-390.mp4`, com 390 px de largura, que simula o celular em pé. **Não foi testada em aparelho real.**

| Elemento | Tamanho a 390 px | Leitura na simulação |
|---|---:|---|
| Legenda | 15 px | Lê bem |
| Siquém | 14 px | Lê; o fim da palavra passa sobre o Jordão |
| Canaã | 13 px | Lê, no limite |
| Figuras | 36 a 60 px | A cor distingue cada uma. Barba, faixa e bolsa quase somem |
| Passos | — | Mal se notam no começo; melhoram quando a câmera se aproxima |
| Folhas do carvalho | — | A árvore é clara; o balanço quase não aparece |
| Montes, dunas e ondas | — | Viram textura |

## 7. Contraevidências

- Na revisão 2, o rosto liso ficou estranho, e eu não apontei isso na entrega.
- Os traços são pequenos: lê-se o rosto em tela cheia, mas no celular em pé eles quase somem.
- Os olhos não piscam e a expressão não muda.
- A cena 1 não tem traços de rosto e esta tem.
- **O passo é mais rápido que na cena 1.** Abrão faz 1,0 ciclo por segundo, Sarai 1,2 e Ló 1,3, contra 0,86.
- A travessia ficou mais curta que a do manifesto. A cena já abre ao lado do mar da Galileia.
- O nome Siquém cruza o traço do Jordão.
- A direita do quadro fica quase vazia, só com dunas.
- Depois que Ló para, sobra 0,5 s com pouca ação: vento, folhas e água.
- De frente, as figuras ficam mais largas e se encostam: Abrão cobre parte de Sarai, e Sarai cobre parte de Ló.
- As figuras mudam de perfil, na cena 1, para três quartos aqui.
- A copa cobre um trecho do litoral, e Abrão, ao parar, cobre parte do tronco.
- Descartei uma primeira versão, já enviada na conversa: nela o carvalho estava a 0,16 grau do ponto, mais longe que no manifesto.
- A nota desta cena não valerá para o altar, a luz da cena 8 nem as formas da cena 5.

## 8. Reuso e lacunas

Reaproveitei o leitor de dados e o desenho de `scripts/mvp3_atlas.py`, as contas de `mvp3_storyboard.py`, o gerador de legendas do motor e as letras e texturas do G0.

| Lacuna comprovada | O que entrou |
|---|---|
| O código só sabia "andar" | Chegar, frear e parar com os dois pés no chão |
| Só havia figura de perfil | A mesma pessoa em três quartos, com os mesmos dados de cor e roupa |
| Nenhum objeto tinha desenho | O carvalho, com copa em tufos que balançam |
| O mapa era sempre o largo | Mapa escolhido pela cena, com um arquivo de paisagem para as cenas 7, 8 e 9 |
| Não havia luz, vento variável nem altar | Claridade igual no quadro, força do vento por tempo, e pedras com as mãos de quem as leva |
| Não havia cidade, corte dentro da cena nem figura que some | Símbolo de cidade, corte entre planos na mesma cena e perda de cor até sumir |
| Não havia contorno de família nem caminhada contínua com a passada nova | Contornos riscados a traço e marcha por uma trilha junto da rota |
| Num mapa sem mar, a busca de lugar para ondas não terminava | Busca com limite; os mapas com mar não mudam |
| O mapa salvo não percebia mudança nos dados | O nome do arquivo agora depende dos dados |

Nenhum programa novo. Nada em `vbp/` mudou.

## 9. Direitos

| Material | Fonte e licença |
|---|---|
| Litoral, rios e lagos | Natural Earth 1:10m, v5.1.2, domínio público |
| Siquém e Harã | Pleiades 678403 e 658427, CC BY 3.0, com crédito |
| Letras | IM Fell English, IM Fell English SC e Alegreya Sans, OFL |
| Carvalho, figuras, montes, dunas e palmeiras | Desenho próprio, por código |

O SHA-256 de cada mapa e fonte é o mesmo da sessão 07. O crédito à Pleiades precisa ir na descrição do vídeo, se ele for publicado. Montes, dunas, palmeiras e a posição da árvore são ilustração, não dado geográfico.

## 10. Verificação

- `conferir` nas nove cenas: PASS em todos os quadros. Confere câmera, nomes, figuras, árvore, ponto e zona da legenda.
- Doze versões estragadas de propósito: todas recusadas.
- **Cenas 1 a 5 e 7 a 9 preservadas:** refeitas com o código da revisão 2 da cena 6, saíram idênticas às que receberam nota 4.
- **Cena 1 preservada:** refiz o clipe com o código novo e saiu idêntico ao que recebeu a nota, inclusive o MP4.
- Suíte completa: PASS, 2.224 testes e 183 subtestes, Linux, Python 3.13.
- Vi amostras de todo o clipe, tiradas do MP4 final, também a 390 px.
- CI até `9ac7be0`, com o código da revisão 3: PASS nos quatro checks.

**NOT_RUN:** celular real, Windows, voz, som, revisão independente. O CI não desenha a cena; confere só os dados.

## 11. Mudanças

- `scripts/mvp3_atlas.py` e `tests/test_mvp3_atlas.py`, com 30 testes novos.
- `docs/mvp3/evidence/s08-video/`: dados da cena, do mapa, medições e folha de imagens.
- Quadro, `HANDOFF.md`, `CURRENT.md`, `CHANGELOG.md` e `BIBLR_AI_HANDOFF.md`.

Rollback: reverter a PR.

**Para refazer:** preparar `geo/` e `f/` como no [README do G0](../evidence/g0-atlas/README.md) e rodar `python scripts/mvp3_atlas.py clipe PASTA --cena docs/mvp3/evidence/s08-video/cena-7.json`.

## 12. Riscos e bloqueios

| Risco | Tratamento |
|---|---|
| **O manifesto aprovado ainda descreve as cenas 2 a 9 como antes dos ajustes** | Propor as diferenças em PR separada, para o Founder aprovar |
| Com a voz real, o tempo da cena muda | A chegada está em segundos; reajustar e conferir na sessão 09 |
| Aviso do nome atravessa o corte da cena 1 para a 2 | Conferido por teste; conferir de novo com a voz real |

Nenhum bloqueio técnico. A sessão 09 não foi iniciada.

**Próxima ação única:** o Founder integra as PRs dos lotes 3 e 4, nessa ordem.
