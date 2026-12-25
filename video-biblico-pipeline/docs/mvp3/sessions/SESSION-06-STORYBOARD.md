# Sessão 06 — STORYBOARD

Data: 25/12/2026. Entrega ativa: BIBLR-MVP3-ENGINE-001, ACTIVE no AVP (`e781eba`). Classificação: IN-SCOPE.

**Status: PASS proposto.** O manifesto está completo e os números fecham. Só vale como aprovado quando o Founder integrar a PR. Nenhuma cena, voz ou vídeo foi produzido.

| Item | Valor |
|---|---|
| SHA inicial | `94c6379` (`main`, com a PR #363 integrada) |
| SHA final | O do merge, se o Founder integrar |
| Cenas | 9, com os fatos F1 a F9 em ordem |
| Duração estimada | 55,0 s; 59,5 s se a voz for lenta; 48,0 s se for rápida |
| Narração | 98 palavras, iguais ao roteiro da PR #363. Nenhuma mudança proposta |
| Gasto | R$ 0 |
| Independência | `independent: false`: o Claude escreveu o manifesto, a conferência e este relatório |

## 1. Decisões que o Founder precisa tomar

Integrar a PR sem comentário aprova a coluna "Proposta".

| Decisão | Proposta | Alternativa |
|---|---|---|
| Aviso de Ur | Acrescentar uma linha: "O local de Ur é debatido." O texto aprovado não dizia isso, e o mapa põe Ur no sul | Trocar a redação |
| Cena 5, a promessa | Contornos de famílias, sem cor e iguais, por todo o mapa | Só o mapa e Abrão, sem contornos |
| Cena 8, o Senhor aparece | O quadro inteiro clareia, sem forma nem fonte de luz | Sem mudança de luz |
| Tendas e rebanho | Ficam fora. A tenda só aparece em 12:8 e o rebanho em 12:16, depois do nosso trecho | Incluir como cenário, com risco de sugerir o que o texto não diz |
| Cena de teste | Cena 1, de Ur rumo a Harã, com o Eufrates | Cena 9, a do altar |

## 2. Manifesto de cenas

Arquivo: [`manifesto.json`](../evidence/s06-storyboard/manifesto.json). Vídeo de 1920x1080, 30 quadros por segundo. Os tempos são estimados a 120 palavras por minuto; os reais saem na sessão 09.

| Cena | Fato | Narração | Lugares com nome | Quadros | Duração (fala + pausa) | Câmera | Aviso |
|---|---|---|---|---|---:|---|---|
| 1 | F1 | Terá sai de Ur dos caldeus rumo a Canaã, com Abrão, Sarai e Ló. | Ur, Rio Eufrates, Canaã | 0 a 222 | 7,4 s (7,0 + 0,4) | Mapa largo; sobe de leve e aproxima | Os dois: Ur em 0,2 s; nome em 5,7 s |
| 2 | F2 | Chegam a Harã e moram ali. | Harã | 222 a 327 | 3,5 s (3,0 + 0,5) | Perto de Harã; aproxima | Nome, até 10,2 s |
| 3 | F3 | Terá morre em Harã. | Harã | 327 a 423 | 3,2 s (2,0 + 1,2) | Continua a da cena 2, mais lenta | — |
| 4 | F4 | Deus manda Abrão deixar terra, parentes e a casa do pai. Deve ir à terra que Deus mostrará. | nenhum | 423 a 714 | 9,7 s (9,0 + 0,7) | Perto de Harã; aproxima de Abrão | — |
| 5 | F5 | Deus promete fazer dele uma grande nação e abençoar nele todas as famílias da terra. | nenhum | 714 a 957 | 8,1 s (7,5 + 0,6) | Mapa largo; afasta | — |
| 6 | F6 | Aos setenta e cinco anos, Abrão parte de Harã com Sarai e Ló. | Harã | 957 a 1161 | 6,8 s (6,5 + 0,3) | Mapa largo; segue a linha para o sul | — |
| 7 | F7 | Atravessa Canaã até Siquém, junto ao carvalho de Moré. | Canaã, Siquém | 1161 a 1305 | 4,8 s (4,5 + 0,3) | Perto de Siquém; segue e aproxima | — |
| 8 | F8 | O Senhor aparece a Abrão e promete aquela terra à sua descendência. | nenhum | 1305 a 1503 | 6,6 s (6,0 + 0,6) | Perto de Siquém; quase parada | — |
| 9 | F9 | Abrão constrói ali um altar ao Senhor. | nenhum | 1503 a 1650 | 4,9 s (3,5 + 1,4) | Perto de Siquém; afasta e para | — |

| Cena | Figuras | Elementos do mapa | Som, junto com a voz |
|---|---|---|---|
| 1 | Terá, Abrão, Sarai, Ló | linha de rota; ondas no mar; nome Canaã ao longe, sem linha até lá | Vento de deserto, baixo. Entra em 0 s; a voz entra em 0,2 s, dentro da pausa da cena. |
| 2 | Terá, Abrão, Sarai, Ló | linha de rota que para no ponto; símbolo de cidade, igual aos de mapa antigo | O mesmo vento, contínuo. |
| 3 | Terá, Abrão, Sarai, Ló | símbolo de cidade | O mesmo vento. A pausa de 1,2 s fica sem voz. |
| 4 | Abrão, Sarai, Ló | símbolo de cidade ao fundo, sem nome; vento leve no manto | O mesmo vento, sem efeito quando se fala de Deus. |
| 5 | Abrão | contornos de famílias, só traço, iguais entre si, por todo o quadro e saindo pelas bordas | O mesmo vento. |
| 6 | Abrão, Sarai, Ló | linha de rota que volta a andar | O mesmo vento. |
| 7 | Abrão, Sarai, Ló | carvalho de Moré, uma árvore grande; rio Jordão, sem nome; linha de rota que para em Siquém | O mesmo vento. Folhas são opcionais. |
| 8 | Abrão | carvalho de Moré; luz clara que cresce por todo o quadro, sem fonte visível | O mesmo vento. Sem trovão, coro ou voz. |
| 9 | Abrão | carvalho de Moré; altar de pedras sem corte, montado pedra a pedra | O mesmo vento até o fim, com saída suave. Som de pedra é opcional. |

**Margem.** A sessão 05 calculou 49 s de fala a 120 palavras por minuto e 53 s a 110. Somei 6 s de pausas. No ritmo lento sobra só 0,5 s. Se a Charon passar disso, corto pausas, nunca palavras.

**O que "executável" quer dizer aqui.** O render atual já lê a lista de cenas e só reclama do áudio que ainda não existe. A câmera, a rota e as figuras ainda não têm quem as desenhe: esse código é das sessões 07 e 08.

![Esquema de enquadramento](../evidence/s06-storyboard/esquema.png)

O esquema mostra só linhas, posições e zonas da tela, no início e no fim de cada cena. **Não é o estilo Atlas** e não serve para dar nota. Os contornos da cena 5 e a luz da cena 8 não aparecem nele.

## 3. Contratos de cena

**Em nenhuma cena:** cenário, objeto ou roupa moderna; bandeira, brasão, fronteira ou nome de país atual; mapa político, seta de conquista ou ligação com conflitos de hoje; represa ou lago artificial; rosto, mão ou silhueta de Deus; fala em balão ou texto que não seja nome de lugar, legenda ou aviso aprovado.

**Cena 1. A linha sai de Ur já no primeiro quadro. As quatro figuras andam atrás da ponta, Terá na frente.**

- Mostra: Ur no sul da Mesopotâmia, com ponto e nome; o rio Eufrates; o nome Canaã a oeste, como destino; Terá à frente de Abrão, Sarai e Ló.
- Não mostra: linha completa até Canaã; motivo da saída; perigo, tempestade ou perseguição; tempo de viagem, dias ou distância; cidades do caminho como paradas.
- Continuidade: Abre direto no mapa, sem vinheta. Figuras a meio caminho, na ordem Terá, Abrão, Sarai, Ló.

**Cena 2. A linha chega ao ponto e para. As figuras chegam e ficam juntas. Só o tecido se move.**

- Mostra: Harã com ponto e nome; os quatro parados junto ao ponto.
- Não mostra: motivo da parada; cansaço, doença, dúvida ou briga; sinal de erro, alerta ou caminho errado; tendas ou casas em que moraram; passagem de dias ou estações.
- Continuidade: Mesma ordem da cena 1: Terá, Abrão, Sarai, Ló. Quatro figuras de pé junto a Harã.

**Cena 3. A figura de Terá perde a cor aos poucos e some. O lugar dela fica vazio. Os outros não se mexem.**

- Mostra: Terá sumindo em Harã; Abrão, Sarai e Ló no mesmo lugar.
- Não mostra: corpo, túmulo, enterro ou doença; choro ou gesto de luto; idade de Terá; ligação entre a morte e a ordem de Deus.
- Continuidade: Continua a câmera da cena 2, sem corte de lugar. Três figuras. Terá não volta em nenhuma cena.

**Cena 4. Abrão se vira devagar, do grupo para o terreno aberto. Ainda não anda.**

- Mostra: Abrão em destaque; Sarai, Ló e a cidade atrás dele; terreno aberto à frente, sem nenhuma linha.
- Não mostra: Deus, anjo, raio de luz ou nuvem; nome de Harã na tela, para não dizer onde a ordem foi dada; linha, seta ou nome do destino; Abrão perdido ou com medo; frase que diga que foi a primeira vez.
- Continuidade: Três figuras, com a mesma roupa. Abrão de costas para a cidade, parado.

**Cena 5. A câmera se afasta. Contornos de famílias são desenhados a traço, uns depois dos outros, em todas as direções.**

- Mostra: Abrão pequeno, com cor; contornos sem cor, todos do mesmo tamanho e traço.
- Não mostra: um povo ou lugar destacado; cruz, estrela, coroa, igreja ou templo; estrelas do céu ou areia do mar, que são de outros capítulos; contorno que vire figura colorida, como se a promessa já estivesse cumprida; nomes de povos.
- Continuidade: Corte do mapa de perto para o largo, com Abrão no mesmo lado do quadro. Os contornos se apagam no corte.

**Cena 6. A linha volta a andar a partir de Harã. Abrão vai na frente, com Sarai e Ló.**

- Mostra: Harã com ponto e nome; três figuras em marcha.
- Não mostra: Terá; número 75 escrito na tela; rebanho, carga ou servos, que o roteiro não cita; tempo ou distância da viagem.
- Continuidade: Abrão, Sarai e Ló, sem Terá. Marcha para o sul, na ordem Abrão, Sarai, Ló.

**Cena 7. As três figuras atravessam o quadro de norte a sul e param junto a uma árvore grande.**

- Mostra: os nomes Canaã e Siquém; uma árvore junto ao ponto.
- Não mostra: contorno, cor ou limite para Canaã; terra vazia dita por texto ou nome de povos; templo, ídolo ou altar já pronto.
- Continuidade: Mesma ordem e mesma roupa da cena 6. Abrão junto à árvore. A rota terminou.

**Cena 8. O quadro clareia devagar em volta de Abrão. O manto e as folhas se movem.**

- Mostra: Abrão e a árvore; mudança de luz, igual em todo o quadro.
- Não mostra: Deus com forma, rosto, voz desenhada ou anjo; raio que aponte para um pedaço de terra; terra destacada, pintada ou com limite; multidão de descendentes, criança ou bebê; símbolo de Israel, da igreja ou de outra religião.
- Continuidade: Corte. Abrão no mesmo ponto em que parou, agora sozinho no quadro: o versículo fala só com ele. A luz volta ao normal no fim da pausa.

**Cena 9. Abrão coloca as pedras, uma a uma. O altar fica pronto na última palavra. A câmera se afasta e para.**

- Mostra: o altar sendo construído por Abrão; o altar pronto, ao lado da árvore.
- Não mostra: animal, sacrifício, fogo, fumaça ou sangue; inscrição no altar; templo ou construção posterior; continuação da viagem; convite ou texto final.
- Continuidade: Mesma posição da cena 8. Último quadro parado por 1,4 s, com som ambiente.

**Harã e a capa.** A capa "PAROU EM HARÃ" descreve a linha que para. Nas cenas 2 e 3, a parada não tem cor, som ou gesto de erro.

## 4. Avisos na tela

| | Aviso 1, no quadro 6 | Aviso 2, no quadro 171 |
|---|---|---|
| Texto | "Local de Ur e caminho aproximados." / "O local de Ur é debatido." | "Em Gênesis 11 e 12, Abraão ainda se chama Abrão." |
| Entra | 0,2 s, com Ur e o começo da rota | 5,7 s. "Abrão" é dito perto de 5,0 s |
| Sai | Quadro 171 (5,7 s) | Quadro 306 (10,2 s), já na cena 2 |
| Leitura mínima | 5,0 s | 4,0 s |

| Item | Valor |
|---|---|
| Posição | Faixa no alto, 1920 x 184 px, com texto no centro |
| Letra | Alegreya Sans ExtraBold, 64 px; a legenda usa 59 px |
| Contraste | 12,9 para 1, creme sobre marrom. Não depende do mapa |
| No celular em pé (390 px de largura) | A letra fica com cerca de 13 px |

- **Não cobre a legenda:** a faixa termina em 184 px e a legenda começa em 788 px.
- **Não cobre o mapa:** a faixa é opaca e o mapa desce junto com ela. Nomes, figuras e rota ficam abaixo.
- **Um de cada vez.** Os dois não cabem juntos com boa leitura. Por isso o de Abrão espera 0,7 s.
- **Tempo de leitura:** 12 caracteres por segundo, regra minha, com folga porque há legenda ao mesmo tempo. Se a voz for mais rápida ou lenta, o código recalcula os quadros e mantém o mínimo.
- O segundo trecho, de Harã a Siquém, não repete o aviso. O texto fala do caminho inteiro.

## 5. Referências de personagem

| Figura | Aparência fixa | Cenas |
|---|---|---|
| Terá | O mais velho. Barba longa e clara, manto ocre-escuro, véu creme, cajado reto | 1 a 3 |
| Abrão | Barba média grisalha, manto azul-índigo, véu areia, faixa ocre, sem cajado | 1 a 9 |
| Sarai | Vestido vinho, véu longo rosa-claro, mãos livres | 1 a 4, 6 e 7 |
| Ló | Adulto, barba curta escura, manto verde-oliva até o joelho, bolsa a tiracolo | 1 a 4, 6 e 7 |

- **Roupas, cores e barbas são escolha de desenho.** Gênesis não as descreve.
- Figuras sem traços de rosto, como no Atlas. Ordem de marcha fixa: Terá, Abrão, Sarai, Ló.
- Depois da cena 3, a conferência recusa Terá em qualquer cena.
- Nas cenas 8 e 9, só Abrão aparece, porque o versículo fala dele.

| O Atlas já tem | Uso | O que falta |
|---|---|---|
| Pessoa em pé, com véu, faixa e cajado | Base das quatro figuras | Barbas, bolsa, cor por personagem e passo ao andar |
| Moisés | Só a conta do braço, para Abrão colocar pedras | Abrão tem corpo, cor e cabeça próprios. Moisés não entra no manifesto |
| Carros | Não usados | — |
| Recorte de papel, sombra, linha de rota, ponto e nome | Sem mudança | Altar, carvalho, símbolo de cidade e contornos de família |

**Ponto fraco conhecido:** no Atlas, as pessoas deslizam e balançam, sem dar passos. Numa multidão isso passa. Com quatro figuras em destaque, pode baixar a nota.

## 6. Mapa

| Lugar | Longitude | Latitude | Fonte |
|---|---:|---:|---|
| Ur, no sul | 46,106 | 30,961 | Pleiades 912985 |
| Harã | 39,031 | 36,863 | Pleiades 658427 |
| Siquém | 35,283 | 32,214 | Pleiades 678403 |
| Canaã | só nome | só nome | Gênesis; sem limite desenhado |
| Rio Eufrates | linha | linha | Natural Earth |

Pleiades: Creative Commons Atribuição 3.0, com crédito. O site barra leitura automática, e não insisti: li as coordenadas nos resultados de busca. As de Ur e Harã batem com as da CDLI. Natural Earth: domínio público.

**Decisão: um mapa largo e dois recortes de perto.** Um único mapa de perto teria de cobrir Harã e Siquém e ficaria grande demais.

| Mapa | Graus leste | Graus norte | Pontos por grau | Tamanho | Pico ao desenhar | Na memória depois |
|---|---|---|---:|---|---:|---:|
| Largo, cenas 1, 5 e 6 | 32,3 a 49,5 | 27,4 a 38,7 | 300 | 4278 x 3390 | 1,5 GB | 58 MB |
| Harã, cenas 2 a 4 | 37,1 a 41,7 | 35,3 a 37,9 | 1200 | 4414 x 3120 | 1,4 GB | 55 MB |
| Siquém, cenas 7 a 9 | 33,5 a 38,0 | 31,4 a 34,4 | 1200 | 4554 x 3600 | 1,6 GB | 66 MB |

**Memória, correção à sessão 04.** Os 505 MB eram do vídeo com o mapa já pronto. Desenhar o mapa gasta bem mais. Medi hoje os dois mapas do G0: 1,9 e 2,3 GB, cerca de 100 MB por milhão de pontos. O mapa único de 10.700 por 8.000 pediria perto de 8,6 GB. Os valores da tabela são estimados por essa medida.

**Tempo de render, estimado** com os 0,20 a 0,33 s por quadro da sessão 01, em 2 núcleos:

| Cena | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| Segundos | 44 a 73 | 21 a 35 | 19 a 32 | 58 a 96 | 49 a 80 | 41 a 67 | 29 a 48 | 40 a 65 | 29 a 49 | 5,5 a 9,1 min |

**Lacunas do mapa**

- **Represas modernas.** Os dados trazem lagos artificiais atuais, como Assad, Atatürk e Tharthar. O Atlas desenha todos os lagos do arquivo. O manifesto lista sete para excluir.
- **Eufrates.** O traçado é o atual. O rio e o litoral do Golfo podiam ser diferentes no passado; o aviso de "aproximados" cobre.
- **Proporção.** Cada mapa tem correção própria de leste-oeste. No largo, o erro cai de 8% para cerca de 4%.
- **Rota.** Pontos escolhidos por mim: até 15 km do Eufrates atual, até a subida para Harã. É desenho, não rota comprovada.
- **Montes e desertos** ainda estão escritos à mão para o Egito. Para a cena 1, faltam posições novas.
- **Traço fino.** Na abertura, o mapa largo aparece reduzido quase à metade. Os desenhos pequenos podem sumir. É um dos motivos do teste.

## 7. Rota e câmera como dados

Formato proposto: `biblr.atlas-scenes.v1`. Exemplo encurtado da cena 1:

```json
{"lugares": {"ur": {"nome": "Ur", "tipo": "ponto", "lon": 46.106, "lat": 30.961}},
 "rotas": {"ur_hara": {"aproximada": true, "pontos": [[46.106, 30.961], [45.2, 31.55]]}},
 "cenas": [{"id": 1,
   "camera": {"mapa": "largo", "quadros": [
     {"t": 0, "lon": 40.9, "lat": 31.3, "largura": 12.6, "inclinacao": 0.42, "giro": 0, "alvo_y": 0.5},
     {"t": 1, "lon": 41.0, "lat": 32.5, "largura": 11.0, "inclinacao": 0.44, "giro": 0, "alvo_y": 0.5}]},
   "rota": [{"id": "ur_hara", "de": 0.03, "ate": 0.66}],
   "figuras": [{"id": "tera", "onde": {"rota": "ur_hara", "atraso": 0}, "acao": "andar"}]}]}
```

- **Tempo de 0 a 1 em cada cena.** Quando a voz real chegar, a cena estica ou encolhe sem refazer nada.
- **Largura em graus, não em pontos.** A câmera não muda se o mapa for refeito em outra escala.
- **Serve a outro tema:** escrevi a primeira câmera do Mar Vermelho neste formato. As posições na tela saíram iguais às do código do G0.
- **Limite:** isso prova a câmera. Ações como "colocar pedras" são texto; cada uma ainda precisa de desenho próprio.

## 8. Áudio

- **Charon:** uma gravação por cena, começando com a cena; na cena 1, em 0,2 s. São nove chamadas. Nenhuma foi feita.
- **Som ambiente:** um vento baixo e contínuo, do gerador que já existe. Ele escolhe um som para o episódio inteiro; com este roteiro, cai no som padrão, porque não acha palavra de lugar.
- **Pausas sem voz:** no fim de cada cena, conforme a seção 2. As maiores são depois da morte de Terá (1,2 s) e no fim (1,4 s). O ambiente segue nelas.
- **Sem efeito, música ou coro nas falas sobre Deus.**

Dois pontos para a sessão 09:

1. O motor mede a cena pelo arquivo de voz. A pausa precisa entrar nesse arquivo.
2. A legenda se divide pela duração toda, pausa incluída. A segunda parte pode atrasar até 0,43 s na cena 4. Se incomodar, o motor já aceita uma legenda com tempos exatos.

Conferir também a leitura de "Terá", que pode soar como o verbo "ter".

## 9. Teste de uma cena

**Proposta: cena 1**, de Ur rumo a Harã, com o Eufrates. Ela concentra o que é novo: mapa largo, rio, rota por dados, as quatro figuras, os dois avisos e a legenda.

- **Clipe:** 10,4 s. São os 7,4 s da cena e mais 3 s, só para o segundo aviso terminar.
- **Sem voz.** A Charon não é usada; a legenda segue o tempo estimado.
- **Custo previsto:** R$ 0, até 1,5 GB de memória e de 1 a 2 min de render.

**Critério de aceite**

| Quem confere | Condição |
|---|---|
| Founder | Nota 4 ou mais, em tela cheia no computador, olhando mapa, figuras e movimento |
| Founder | Os dois avisos legíveis no celular em pé |
| Código | Rota em movimento no primeiro quadro e quatro figuras andando |
| Código | Avisos por 5,0 s e 4,0 s, no mínimo, sem tocar legenda, nomes ou figuras |
| Código | Nenhuma represa moderna ou fronteira |
| Código | Mesmos pixels ao repetir e nenhum arquivo sem licença |

Nota abaixo de 4: uma correção e nova nota. Abaixo de 4 de novo: parar, como manda a regra do AVP.

**O que o teste não prova:** o altar, a árvore, a luz e os contornos. A nota da cena 1 não passa para eles.

## 10. Reuso e lacuna

| Reaproveitado | Uso |
|---|---|
| `atlas.py`, `base.py`, `pint.py` | Conta da câmera, rota, figuras e recorte |
| Plano de cenas da sessão 01 | Uma cena por acontecimento e o nome dos elementos |
| `story_facts`, `captions`, `shot_timeline`, `visual_bible` | Conferência do texto, zona da legenda, quadros e fichas |
| Render do motor | Lê a lista de cenas sem mudança |

**Por que um arquivo novo:** o storyboard do motor escolhe plano por palavra e descreve imagem parada. Não tem lugar, rota, câmera em graus nem aviso com tempo de leitura. `scripts/mvp3_storyboard.py` só confere; não desenha cena.

## 11. Mudanças

- `docs/mvp3/evidence/s06-storyboard/`: manifesto, medições e esquema.
- `scripts/mvp3_storyboard.py` e `tests/test_mvp3_storyboard.py`, com 14 testes.
- Quadro, `HANDOFF.md`, `CURRENT.md`, `CHANGELOG.md` e `BIBLR_AI_HANDOFF.md`.

Nada em `vbp/` mudou. O roteiro da sessão 05 não foi alterado. Rollback: reverter a PR.

## 12. Verificação

- `python scripts/mvp3_storyboard.py`: PASS. Texto igual ao roteiro, tempos nos três ritmos, câmera dentro dos mapas, nomes e figuras na área livre.
- Oito manifestos estragados de propósito: todos recusados.
- Suíte completa: PASS, 2.182 testes e 183 subtestes, Linux, Python 3.13.
- CI: ver os checks da PR.

**NOT_RUN:** cena no estilo Atlas, voz, som, vídeo, memória e tempo do mapa novo, celular real, Windows, revisão teológica independente.

**Contraevidências**

- O esquema é de linhas. Ele não mostra se a cena fica bonita.
- A conferência olha a posição dos pés e do nome, não o desenho inteiro da figura.
- A legibilidade no celular foi vista só numa simulação de 390 px, com cores lisas.
- As cenas 3, 4 e 8 têm pouca ação. São as que mais podem parecer paradas.

## 13. Custos e esforço

R$ 0. Nenhum serviço ativado, nenhuma chamada a modelo ou voz. O tempo do Founder não foi medido.

## 14. Riscos e bloqueios

| Risco | Tratamento |
|---|---|
| O mapa novo não alcançar a nota 4 | Teste da cena 1 antes de produzir o resto |
| Figuras que deslizam, sem passos | Fazer o passo já na cena de teste |
| Voz mais lenta que 110 palavras por minuto | Cortar pausas; medir na sessão 09 |
| Preço da voz conferido só até 31/12/2026 | Conferir de novo antes da sessão 09 |
| Direito comercial da Charon | Pendente; bloqueia publicação, não a sessão 07 |
| Contornos e luz lidos como interpretação | Decisão do Founder, na seção 1 |

Nenhum bloqueio para revisar o manifesto.

## 15. Aprovação

**PENDENTE.** A sessão 07 não foi iniciada.

**Próxima ação única:** o Founder revisa esta PR, decide os cinco pontos da seção 1 e, se concordar, integra.
