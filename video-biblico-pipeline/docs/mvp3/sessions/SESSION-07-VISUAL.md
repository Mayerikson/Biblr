# Sessão 07 — VISUAL

Data: 25/12/2026. Entrega ativa: BIBLR-MVP3-ENGINE-001, ACTIVE no AVP (`e781eba`). Classificação: IN-SCOPE.

**Status: PASS proposto, só para a cena 1.** O Founder deu **nota 4** à revisão 2 em 25/12/2026. Vale quando ele integrar a PR. Altar, carvalho, contornos e mapas de perto continuam sem desenho e sem nota.

| Item | Valor |
|---|---|
| SHA inicial | `ef38a97` (`main`, com a PR #364 integrada); revisão 2: `3a7bdcd`, com a PR #365 |
| SHA final | O do merge, se o Founder integrar |
| Clipe | `cena-1.mp4`: 10,4 s, 1920x1080, 30 quadros por segundo, sem áudio, 14,8 MB. Revisão 2 |
| SHA-256 do clipe | `61d810d24e0290646c2b7db3b3df3d6fabac04bd923653878b657f972df1b422` |
| Onde baixar | Anexo da conversa da sessão 07. O repositório não versiona MP4; o código o refaz |
| Gasto | R$ 0 |
| Independência | `independent: false`: o Claude escreveu o código, conferiu e fez este relatório |

![Seis momentos do clipe](../evidence/s07-visual/folha.jpg)

## Revisão 2: resposta do Founder

O Founder integrou a PR #365 e respondeu em 25/12/2026. Registro só o que veio preenchido:

| Campo | Resposta |
|---|---|
| Nota | Não veio nessa resposta. Depois de receber a revisão 2, às 12:32: **4** |
| Pontos fortes | Imagens e animação |
| Pontos fracos | Não tem áudio |
| Etiquetas | Opção não marcada, com o pedido de tamanho maior para o celular |
| Formato | Opção não marcada. Segue 16:9, já registrado |

**O que mudou:** a letra das etiquetas passou de 46 para 66 px. No celular em pé, vai de 9 para 13 px, igual aos avisos. Um fio na cor do manto liga cada etiqueta à sua figura. A de Terá fica escondida de 6,4 a 9,5 s, um pouco mais que antes. Mapa, rota, câmera, figuras e avisos não mudaram.

**Áudio:** não entrou. O teste foi pedido sem voz, e som e voz são da sessão 09 no guia. O som previsto no manifesto para esta cena é um vento baixo.

## 1. Guia e formato

**Divergência com o guia.** O guia chama a sessão 07 de VISUAL e pede "Approved visual assets". O pedido é um clipe de uma cena, e clipes com movimento são da sessão 08. Segui o guia no nome e no objetivo: o clipe serve para aprovar o mapa e as figuras, como a sessão 06 previu. Altar, carvalho, contornos e os dois mapas de perto continuam sem desenho.

**Formato: horizontal, 16:9.** A especificação do produto não fixa formato; diz que o Founder o define. O registro está em três lugares: decisão do G0, perfil de mercado (sessão 02) e decisão FD-016 do AVP.

## 2. O que o clipe mostra

| Tempo | Na tela |
|---|---|
| 0 s | Mapa largo, com Ur, Rio Eufrates e Canaã. Aviso de Ur já visível. Terá começa a andar |
| 1 a 4 s | Abrão, Sarai e Ló saem de Ur, um de cada vez |
| 4,8 s | A legenda chega a "com Abrão, Sarai e Ló" e o aviso do nome entra junto |
| 5,3 a 7 s | As etiquetas de Abrão, Sarai e Ló aparecem quando cada um é citado |
| 7,4 s | Fim da cena do manifesto. Começam os 3 s extras do teste |
| 9,1 a 9,8 s | A faixa de aviso se recolhe |
| 9,4 a 10,4 s | Harã aparece e a linha chega lá. As figuras seguem atrás |

A chegada das figuras a Harã é da cena 2, por isso elas não chegam aqui.

## 3. Resposta a cada ponto da revisão

| Ponto | O que mudou |
|---|---|
| Figuras que deslizam | Agora dão passos. O pé apoiado fica preso ao mesmo ponto do mapa até o corpo passar. Há também balanço do corpo, dos braços, do manto e do cajado |
| Aviso do nome atrasado | Entra aos 4,76 s, no mesmo instante em que "Abrão" surge na legenda |
| Aviso de Ur | Vai de 0 a 4,76 s. Dá 13,3 caracteres por segundo, acima da regra de 12 da sessão 06. É o preço de não atrasar o outro |
| "Ur" cortado | O nome foi para a esquerda do ponto e a câmera ficou mais aberta. O código confere todos os quadros |
| Figuras parecidas | Cor, véu, barba, cajado e bolsa próprios, mais espaço entre elas e uma etiqueta com o nome |
| Cenas paradas e altar | Propostas na seção 9. Nada foi feito |

## 4. Decisões para o Founder

O roteiro e o manifesto não mudaram. Os ajustes estão em [`cena-1.json`](../evidence/s07-visual/cena-1.json) e valem só para este teste. Se a nota for 4 ou mais, estes pontos precisam entrar no manifesto, com a sua aprovação:

| Ajuste | Manifesto | Teste |
|---|---|---|
| **Etiqueta com o nome da pessoa** | Proíbe texto que não seja lugar, legenda ou aviso | Quatro etiquetas. Um valor nos dados as desliga |
| Aviso do nome | 5,7 a 10,2 s | 4,76 a 9,06 s |
| Aviso de Ur | 0,2 a 5,7 s | 0 a 4,76 s |
| Altura da faixa | 184 px | 184 px com duas linhas; 112 px com uma. Letra igual, 64 px |
| Câmera | Largura de 12,6 a 11,0 graus | De 12,8 a 13,9 graus: mais aberta, para caber tudo |
| Distância entre figuras | 0,05 da rota | Cerca de 0,084 |
| Área do mapa largo | 32,3 a 49,5 L; 27,4 a 38,7 N | 31,2 a 50,4 L; 27,4 a 40,0 N |

A etiqueta surge quando o nome é dito, e não quando a figura aparece. Se surgisse antes, "Abrão" estaria na tela sem o aviso. A de Terá some entre 6,4 e 9,5 s, porque encostaria na faixa.

A legenda usa a letra aprovada no G0. A do motor é outra e depende das fontes da máquina; isso precisa ser igualado até a sessão 10.

**Depois da nota 4:** estes ajustes foram propostos no manifesto, em PR separada. Integrar aquela PR aprova a tabela, com as etiquetas. O clipe refeito com o manifesto novo saiu idêntico ao avaliado. O roteiro não mudou. O trecho extra de 3 s, com Harã, continua só no teste.

O aviso de Ur agora cede lugar quando "Abrão" chega na legenda, com limite de 15 caracteres por segundo. Se a voz for rápida, o aviso do nome pode atrasar até 0,2 s para manter esse limite.

## 5. Formato de dados

O manifesto continua sendo a fonte. O arquivo do teste aponta para ele, com o hash, e só traz o que muda:

```json
{"manifesto": {"arquivo": ".../manifesto.json", "sha256": "..."}, "cena": 1,
 "ajustes": {"camera": {"quadros": [{"t": 0, "lon": 41.3, "lat": 32.1, "largura": 12.8}]},
             "rota": {"id": "ur_hara", "linha": [[0, 0.03], [1, 0.66], [1.4054, 1.0]]},
             "figuras": {"atraso": {"tera": 0.015, "abrao": 0.098}, "altura_graus": 1.32}},
 "desenho": {"tera": {"veu": [0.80, 0.72, 0.55], "barba_tamanho": 0.20}},
 "paisagem": {"zonas": [{"tipo": "monte", "nome": "Zagros", "n": 170}]}}
```

- **Lugar, rota, câmera, figuras, avisos, legenda e paisagem vêm dos dados.** O código não tem coordenada desta história, mas ainda cita o Eufrates pelo nome, para engrossar o traço e mover o brilho da água, e Abrão, para conferir o aviso.
- **Manifesto alterado é recusado.** Ação ou objeto sem desenho também: a cena 9 para com "ainda sem desenho para altar".
- **Limite:** só a cena 1 foi desenhada. A única ação pronta é "andar". Isto não é o motor completo.

## 6. Reuso e lacunas

| Reaproveitado | Uso |
|---|---|
| `mvp3_storyboard.py` | Tempos, conta da câmera, área visível e tamanho do mapa |
| `vbp/captions.py` | Divisão, tempo e zona da legenda |
| `base.py` do G0, sem alteração | Textura de papel, letras, camadas e leitura do mapa |
| `atlas.py` e `base.py` do G0, portados | Montes, dunas, palmeiras, litoral, rios, ondas, recorte de papel e curva da rota |

| Lacuna comprovada | Por que não bastava reusar |
|---|---|
| Desenho do mapa | `base.build()` tem Egito, rios e nomes fixos e descarta tudo a leste do Sinai |
| Cena por dados | `atlas.py` carrega os mapas do Egito ao abrir e tem seis cenas fixas |
| Figura que anda | `person` é vista de frente e não tem pernas |

Arquivo novo: `scripts/mvp3_atlas.py`. Nada em `vbp/` mudou.

## 7. Medições

| Medida | Resultado |
|---|---|
| Render do clipe | 54 s, em duas execuções; 0,17 s por quadro. Na revisão 1, de 39 a 41 s |
| Memória no render | 230 MB no Python e 287 MB no FFmpeg, picos separados |
| Desenho do mapa | 4 s, pico de 1,28 GB |
| Tamanho do arquivo | 14,8 MB |
| Repetição | Os 312 quadros saíram idênticos nas duas execuções |

**A estimativa de memória.** O número de 1,6 GB era do mapa de perto de Siquém, que não foi desenhado e segue sem confirmação. Para o mapa largo, desta cena, a sessão 06 estimou 1,5 GB:

- com o código do G0, na área do manifesto, medi **1,72 GB**: a estimativa era baixa;
- com o código novo, numa área maior, medi **1,28 GB**.

Pela mesma proporção, Siquém ficaria perto de 1,2 GB. É estimativa.

**Ressalva.** O código pede compressão "medium, crf 18", mas este ambiente trocou por "veryfast, crf 15". Em outra máquina, o tempo e o tamanho mudam.

O render foi local. Nenhum GitHub Actions foi usado para isso e a branch `lab/mvp3-s07-cena1` não foi criada.

## 8. Fidelidade e direitos

| Material | Fonte e licença |
|---|---|
| Litoral, rios e lagos | Natural Earth 1:10m, v5.1.2, domínio público |
| Ur e Harã | Pleiades 912985 e 658427, CC BY 3.0, com crédito |
| Letras | IM Fell English, IM Fell English SC e Alegreya Sans, OFL |
| Figuras, montes, dunas e palmeiras | Desenho próprio, por código |

- As sete represas e lagos listados na sessão 06 ficaram fora. Não há fronteira, bandeira nem nome atual.
- **Montes, dunas e palmeiras são ilustração.** Escolhi as zonas à mão; não são dado geográfico.
- Rios e litoral são os de hoje. O aviso diz que local e caminho são aproximados.
- O crédito à Pleiades não está no clipe. Precisa ir na descrição do vídeo, se ele for publicado.

## 9. Propostas para as próximas cenas

Nada disto foi feito.

| Cena | O que pode mover |
|---|---|
| 4 | Abrão se vira em três poses. Vento no manto e nos véus. Poeira baixa no terreno aberto. Sarai e Ló mudam o peso do corpo |
| 8 | As folhas e o manto respondem ao vento, que cresce junto com a claridade. Sombra de folhas no chão. Abrão ergue um pouco a cabeça |
| 9 | Abrão busca, carrega e assenta cada pedra, com um pouco de pó. As folhas se movem até o último quadro |

**Altar maior na cena 9.** No esquema, o altar tem 60 px de altura, menos da metade de Abrão. Proponho cerca de 60% da altura dele, com 9 a 12 pedras brutas, e a câmera mais próxima no começo (1,0 grau de largura em vez de 1,3). A câmera ainda se afasta no fim. Muda o manifesto, então depende de aprovação.

## 10. Verificação

- `python scripts/mvp3_atlas.py conferir`: PASS nos 312 quadros. Nomes, figuras, etiquetas, avisos, legenda e área do mapa.
- Seis cenas estragadas de propósito: todas recusadas.
- Suíte completa: PASS, 2.193 testes e 183 subtestes, Linux, Python 3.13.
- Vi amostras de todo o clipe, tiradas do MP4 final, também com 390 px de largura.
- CI: ver os checks da PR.

**NOT_RUN:** nota artística, celular real, Windows, voz, som, as outras oito cenas, os mapas de perto, revisão teológica independente. O CI não desenha a cena: confere só os dados.

**Contraevidências**

- **Celular em pé:** os avisos ficam com cerca de 13 px e a legenda com 15 px. As etiquetas agora têm 13 px. "Rio Eufrates" fica com 10 px, difícil de ler.
- As figuras têm de 166 a 202 px de altura. No celular em pé, ficam com cerca de 35 px, e os passos quase não se notam.
- "Canaã" passa por cima do Jordão, porque a região é estreita nesta escala.
- Harã fica na tela por só 1 s.
- Quando a faixa se recolhe, o mapa sobe 56 px em 0,7 s. É o momento de maior movimento do clipe.
- O passo foi visto num trecho com terreno inclinado. Não foi testado em outras direções.

## 11. Se a nota for 3 ou menos

| O que falhou | Menor ajuste |
|---|---|
| Mapa | Menos montes e dunas, ou cores do G0 sem o verde dos rios |
| Figuras | Aumentar a altura, com a câmera mais próxima e sem Canaã no quadro |
| Movimento | Mudar o tamanho do passo ou o balanço, só nos números |
| Avisos | Voltar à faixa de altura fixa ou dar mais tempo ao de Ur |

Pela regra do AVP, há uma correção e nova nota. Se ficar abaixo de 4 de novo, parar.

## 12. Mudanças

- `scripts/mvp3_atlas.py` e `tests/test_mvp3_atlas.py`, com 11 testes.
- `docs/mvp3/evidence/s07-visual/`: dados da cena, medições e folha de imagens.
- Quadro, `HANDOFF.md`, `CURRENT.md`, `CHANGELOG.md` e `BIBLR_AI_HANDOFF.md`.

Rollback: reverter a PR.

**Para refazer:** preparar `geo/` e `f/` como no [README do G0](../evidence/g0-atlas/README.md) e rodar `python scripts/mvp3_atlas.py clipe PASTA`.

## 13. Custos, esforço e riscos

R$ 0. Nenhum serviço ativado; só baixei os mapas e as fontes abertas. O tempo do Founder não foi medido.

| Risco | Tratamento |
|---|---|
| A nota desta cena não vale para altar, árvore, luz e contornos | Cada um precisa de teste próprio |
| Com a voz real, os tempos mudam | Avisos e etiquetas seguem a legenda; conferir de novo na sessão 09 |
| Etiquetas lidas como texto fora da regra | Decisão do Founder, seção 4 |

Nenhum bloqueio.

## 14. Aprovação

**Nota 4 do Founder para a cena 1, em 25/12/2026.** O merge da PR #366 é dele. A sessão 08 não foi iniciada.

**Próxima ação única:** o Founder integra a PR #366 e decide, em PR separada, se os ajustes da seção 4 entram no manifesto.
