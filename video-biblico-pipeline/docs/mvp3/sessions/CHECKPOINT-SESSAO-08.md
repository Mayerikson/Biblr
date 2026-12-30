# Checkpoint — fim da sessão 08 do MVP3

> **MVP 3 encerrado em 30/12/2026.** Não use o prompt de retomada abaixo. Veja o [encerramento](../MVP3-CLOSURE-2026-12-30.md).

Conferido em 25/12/2026, por volta de 16h50 (Brasília), por consulta ao GitHub e aos arquivos. Nada foi renderizado. `independent: false`. Gasto: R$ 0. A sessão 09 **não foi iniciada**.

## Prompt de retomada (colar numa conversa nova)

```
Biblr MVP3, repositório Mayerikson/Biblr, pasta video-biblico-pipeline/. Responda em português do Brasil.

1. Leia, nesta ordem, em docs/mvp3/: MVP3-MASTER-PROMPT.md, MVP3-EXECUTION-GUIDE.md, MVP3-EXECUTION-BOARD.md e sessions/CHECKPOINT-SESSAO-08.md. Confirme no AVP que BIBLR-MVP3-ENGINE-001 é a entrega ativa.
2. SHA de base: ae67599f970d018868ec6272669fa281c892c50f. A main deve ter, além dele, só a PR deste checkpoint. Registre o SHA atual. Se houver outra mudança, pare e me avise.
3. Tarefa desta conversa: atualizar o manifesto (docs/mvp3/evidence/s06-storyboard/manifesto.json) com os ajustes já aprovados por nota nas cenas 2 a 9, numa PR separada. Antes de escrever, mostre a lista das diferenças por cena e espere o meu OK. O texto do roteiro não muda. Prove, sem renderizar os clipes, que os dados das cenas continuam equivalentes.
4. Pare para a minha revisão. A sessão 09 (AUDIO) só começa depois que eu integrar essa PR, em outra conversa, com o texto da sessão 09 no guia e este checkpoint como entrada.

Regras: uma sessão por conversa; parar para a minha revisão; custo R$ 0; sem publicar, gastar, ativar serviço ou fazer merge. Não afirme o que não conferiu; marque NOT_RUN. Termine com uma única próxima ação.
```

## 1. GitHub

`main`: `ae67599f970d018868ec6272669fa281c892c50f`. Os quatro checks do CI passaram nesse commit. O conteúdo é idêntico ao da branch do lote 4 que foi testada (`c5ff2c1`).

**As PRs #370 e #371 já estão integradas**, nessa ordem, em 25/12/2026, às 16h38 e 16h41.

| PR | Estado | Merge | Conteúdo |
|---|---|---|---|
| #365 | Integrada | `3a7bdcd` | Sessão 07: cena 1, primeira versão |
| #366 | Integrada | `8163474` | Sessão 07: revisão 2, etiquetas maiores |
| #367 | Integrada | `e5692f7` | Ajustes da cena 1 no manifesto |
| #368 | Integrada | `c3a6b9a` | Sessão 08, lote 1: cena 7 |
| #369 | Integrada | `3512ad7` | Lote 2: cenas 8 e 9 |
| #370 | Integrada | `4e6afdc` | Lote 3: cenas 2, 3 e 4 |
| #371 | Integrada | `ae67599` | Lote 4: cenas 5 e 6 |

**Outras PRs abertas: 21, todas antigas e fora da sessão 08.** O quadro manda preservá-las. Conteúdo pelo título; não revisei o código delas.

| PR | Conteúdo |
|---|---|
| #338 | Imagem para vídeo com LTX (MVP2) |
| #226, #206 | Documentos do MVP2: reuso editorial; oportunidade e atenção |
| #202 | Coletor RSS na execução privada |
| #164 | Decisões assinadas do revisor, offline |
| #157, #82 | DSS001: fontes públicas; fechamento das 27 cenas |
| #156, #149 | Propostas pós-MVP: proteção de conteúdo; benchmark de mercado |
| #154, #153, #152, #151, #148 | Voz local Piper |
| #147, #146 | Imagens pela Cloudflare; inventário do Windows |
| #87, #86, #84, #83 | Fila, checkpoint, handoff e fechamento semanal antigos |
| #56 | Trend Intelligence V1 |

Rascunhos: #56, #82, #83, #84, #86, #87, #147, #148, #149, #151, #152, #153, #164, #202 e #226.

## 2. Sessões e notas

| Sessão | Status no quadro | PR |
|---|---|---|
| 00 Base | PASS | #355 |
| G0 Movimento real | PASS: Atlas nota 4, pintura nota 3 | #356 |
| 01 Motor híbrido | PASS | #357 |
| 02 Mercado | PARTIAL, aceita pelo Founder | #358 |
| 02 Complemento YouTube | PASS, só técnico | #359 |
| 03 Oportunidades | PARTIAL | #360 |
| 04 Editorial | PASS | #361 |
| 05 Roteiro | PASS, com a regra da garrafa pendente | #362, #363 |
| 06 Storyboard | PASS | #364 |
| 07 Visual | PASS, só cena 1 | #365 a #367 |
| 08 Vídeo | PASS, só clipes sem som | #368 a #371 |
| 09 a 14 | NOT_STARTED | — |

**Notas do Founder**

| Cena | Histórico | Final |
|---|---|---:|
| 1 | Sessão 07, revisão 2 | **4** |
| 2 | 3,5; 4 | **4** |
| 3 | 4 | **4** |
| 4 | 3,5; 3,9; revisão 3 recusada sem número; 4 | **4** |
| 5 | 4 | **4** |
| 6 | 3,8; 4 | **4** |
| 7 | 3,5; 3,8; 4 | **4** |
| 8 | 4 | **4** |
| 9 | 3,8; 4 | **4** |

## 3. Clipes

> **Os vídeos NÃO estão no GitHub.** O Founder precisa baixá-los da conversa da sessão 08 e guardá-los no Drive dele. O espaço de trabalho do Claude é temporário e não serve de cópia.

Pasta no Drive: `01-BIBLR / Biblr - Abraao - 9 cenas sem som`. O Claude enviou sete clipes em 25/12/2026, às 16h43. A conexão recusou três, por passarem de cerca de 7 MB. **Falta o Founder subir esses três.**

| Arquivo | Duração | Bytes | Drive | SHA-256 |
|---|---:|---:|---|---|
| `cena-1.mp4`, cortada | 7,4 s | 9.961.955 | **FALTA** | `5b77f45a73ec4a54f2ba8d41341bd2f510034d02a5599e60a075f0c2cae96c92` |
| `cena-1.mp4`, inteira, de teste | 10,4 s | 14.788.989 | Não enviada | `61d810d24e0290646c2b7db3b3df3d6fabac04bd923653878b657f972df1b422` |
| `cena-2.mp4` | 3,5 s | 4.037.844 | Sim | `7a9a241c11dc8e024ec59a829bb91acf637052371a79b6ff96e5cd0416aa887d` |
| `cena-3.mp4` | 3,2 s | 2.626.425 | Sim | `7451debec9d73c8888b05ae18e627073bf5c489baf63aaa8613bda4168802032` |
| `cena-4.mp4` | 9,7 s | 6.256.907 | Sim | `d1b644519bcda322df9e7156f166d55da02a0c759e63c1f2c276b00ebf88fe3f` |
| `cena-5.mp4` | 8,1 s | 12.698.127 | **FALTA** | `da71feec9b6f3645e5d043ca6f4cc0ad17e9482d1f7be52763a85305b3e51e47` |
| `cena-6.mp4`, revisão 2 | 6,8 s | 4.922.745 | Sim | `d39b8c0b7563f704b613d5dd9bed8fed9b6dd4e4db54c532d75578fb8c17993d` |
| `cena-7.mp4` | 4,8 s | 6.443.405 | Sim | `0afb14a3f7bd3d843f0ccf748f7a608cba242697b2b8fbde3b37b33b58a11268` |
| `cena-8.mp4` | 6,6 s | 6.023.582 | Sim | `1056efb56a05a606a0ee279daa9a62f151f77b7c8aeced48635e397d46dc99ab` |
| `cena-9.mp4` | 4,9 s | 3.519.111 | Sim | `eded5dce68362e20f92df5b0279ffde6a2e489ff5f9281adcafb7aa4d345089d` |
| `abraao-9-cenas-sem-som.mp4` | 55,0 s | 56.483.535 | **FALTA** | `6b83314cfdab99cd4cc6a45a6224b71452a7fb8541a23322d1f663ec04bfaecc` |

**Para gerar de novo, a R$ 0:** commit `ae67599`, cerca de 5 min de render no ambiente da sessão. Preparar `PASTA/geo` (Natural Earth 1:10m) e `PASTA/f` (três fontes) como no [README do G0](../evidence/g0-atlas/README.md). Ambiente usado: Python 3.13, FFmpeg 6.1.1, `cairocffi` 1.7.1, `numpy` 2.5.3, OpenCV 5.0.0.

```
cd video-biblico-pipeline
python scripts/mvp3_atlas.py clipe PASTA                      # cena 1 inteira, 10,4 s
cp PASTA/out/cena-1.mp4 PASTA/out/cena-1-inteira.mp4
ffmpeg -y -i PASTA/out/cena-1-inteira.mp4 -frames:v 222 -c copy -movflags +faststart PASTA/out/cena-1.mp4
for n in 2 3 4 5 6 7 8 9; do python scripts/mvp3_atlas.py clipe PASTA --cena docs/mvp3/evidence/s08-video/cena-$n.json; done
cd PASTA/out
for n in 1 2 3 4 5 6 7 8 9; do echo "file cena-$n.mp4"; done > lista.txt
ffmpeg -y -f concat -i lista.txt -c copy -movflags +faststart abraao-9-cenas-sem-som.mp4
```

O corte da cena 1 foi repetido agora, sem nova compressão, e deu o mesmo SHA-256. Em outra máquina, o SHA do MP4 pode mudar: o ambiente da sessão trocou a compressão "medium, crf 18" por "veryfast, crf 15".

## 4. Duração

**Os 55,0 s valem com a cena 1 cortada em 7,4 s.** Os 3 s a mais da versão inteira são cauda de teste, fora do roteiro e do manifesto.

| | Cena 1 em 7,4 s | Cena 1 em 10,4 s |
|---|---:|---:|
| Total | **55,0 s** | **58,0 s** |
| Pausas do manifesto | 6,0 s | 6,0 s, mais 3,0 s de cauda |
| Folga até o limite de 60 s, a 120 palavras por minuto | 5,0 s | 2,0 s |
| Total a 110 palavras por minuto | 59,5 s; folga de 0,5 s | 62,5 s; **passa 2,5 s** |

O roteiro tem 98 palavras: 49,0 s de fala a 120 por minuto, ou 53,5 s a 110. O ritmo real da Charon é **NOT_RUN**. Os clipes prontos têm só os 6,0 s de pausa como margem; se a fala passar disso, será preciso refazer cenas mais longas ou ajustar a montagem. Regra da sessão 06: cortar pausas, nunca palavras.

## 5. Pendências

| Pendência | Dono | Quando |
|---|---|---|
| Subir ao Drive a cena 1 cortada, a cena 5 e o vídeo de 55 s | Founder | Agora |
| **Manifesto desatualizado nas cenas 2 a 9:** rotas, câmera, traços no rosto, corte da cena 4. PR não aberta | Claude propõe; Founder aprova | Próxima conversa |
| Cortar a cena 1 em 7,4 s na montagem | Claude | Sessão 10 |
| Celular real, voz, som e montagem: NOT_RUN | Claude mede; Founder testa no aparelho | Sessões 09 a 11 |
| **Autorização da Charon para este episódio.** A voz já tem nota 4. A autorização de 24/12 foi para um único episódio **vertical** de até 60 s, presa aos textos exatos; este é horizontal | Founder | Antes da primeira chamada na sessão 09 |
| Licença de uso comercial da Charon: sem confirmação; bloqueia publicar, não testar | Founder decide; Claude pesquisa | Antes da sessão 12 |
| Pronúncia de "Terá" (com acento), Abrão, Sarai, Ló, Ur, Harã, Siquém, Moré e Canaã | Claude testa; Founder ouve | Sessão 09 |
| Regra da garrafa: lista de verbos neutros | Founder, que decidiu adiar | Sem data |
| Aviso do nome atravessa o corte da cena 1 para a 2; conferir com a voz real | Claude | Sessões 09 e 10 |
| Primeira legenda da cena 5 termina num "e" solto | Founder decide se muda | Sessão 10 |
| Crédito à Pleiades (CC BY 3.0) na descrição | Claude | Sessão 12 |
| GDELT sem dados, público evangélico e demanda por vídeo sem medida | Founder decide se retoma | Sem data |
| Revisão teológica independente e teste no Windows: NOT_RUN | Founder | Antes de publicar |
| Branches `lab/mvp3-*`: não integrar | Founder | — |

## 6. Próximas ações, em ordem

1. #370 e #371: **já integradas**. Falta o Founder integrar a PR deste checkpoint e subir os três vídeos.
2. Conversa nova: atualizar o manifesto, numa PR separada.
3. Só depois do merge, em outra conversa: sessão 09 (AUDIO), com o texto do guia e este checkpoint.

**NOT_RUN neste checkpoint:** renderização, suíte de testes local, leitura do código das PRs antigas e nova conferência do AVP.
