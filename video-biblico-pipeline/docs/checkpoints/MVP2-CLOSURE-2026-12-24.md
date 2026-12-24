# Encerramento do MVP 2

Data: 24/12/2026. Decisão do owner, efetiva quando ele integrar a PR que traz este registro.

**O MVP 2 termina sem o resultado que o owner queria.** Ele queria vídeo. O caminho em uso entrega imagens paradas com movimento de câmera, voz e legenda. O owner descreveu isso como apresentação de slides.

Este documento só registra. Nada aqui autoriza desenvolvimento.

## O que funciona

| Parte | Situação |
|---|---|
| Curta horizontal com imagem, voz, som e legenda | Feito na nuvem, sem chaves e a R$ 0 |
| Trava de publicação sem licença ou com relatório reprovado | Integrada (#347) |
| Legenda na imagem e foto inteira no vertical | Integradas (#348) |
| Voz Charon gratuita para um episódio | Integrada, desligada (#349); episódio não gerado |
| Formato vertical e parada para ler o roteiro | Integrados (#350) |
| Corte de narração longa | Testado em código; ainda não acionado em execução real (#351) |

Avaliação humana: Kokoro nota 3; Charon nota 4. Nenhum vídeo recebeu nota artística do owner.

## Por que virou slide

1. O motor anima a câmera sobre a imagem. Quem está na imagem não se mexe.
2. O computador do owner tem vídeo integrado (Vega 11), sem GPU para gerar vídeo por IA em tempo útil.
3. O GitHub Actions gratuito usado pelo Estúdio não tem GPU.
4. O trabalho recente melhorou direitos, legenda, voz e roteiro. Nenhuma dessas partes cria movimento.

## O que já foi provado em vídeo de verdade

Em 23/12 o projeto gerou um clipe de 5 segundos, 768 × 448, com LTX 2B numa GPU T4 do Colab: 21 s de geração e 353 s no total, com pico de 8,5 GiB. Detalhes em [MVP2-COLAB-AUDIOVISUAL-EXECUTION-2026-12-23](MVP2-COLAB-AUDIOVISUAL-EXECUTION-2026-12-23.md).

O clipe passou na parte técnica. A parte artística ficou `NOT_ASSESSED`. Transformar uma imagem em vídeo está escrito na PR #338, mas nunca rodou em GPU.

## Defeito aberto: o roteiro não respeita a história aprovada

Três roteiros da mesma história foram gerados em 24/12:

| Execução | Resultado |
|---|---|
| 51512673016 | Aceito pelo motor; contava o segredo no meio |
| 51514836495 | Recusado: 164 palavras para um limite de 134 |
| 51517242756 | Aceito pelo motor; omitiu a pergunta do bilhete e a devolução da garrafa, e inventou tempestade e falta de combustível |

**Causa provável:** `prompts/ficcao_ideia.md` sempre pede três obstáculos, um sacrifício e um final próprio, mesmo quando a história já vem pronta. Nenhuma validação confere os fatos do tema.

**O que deveria ser feito, se o trabalho voltar:**

1. Extrair do tema os fatos obrigatórios, na ordem.
2. Escrever a partir deles e só completar o que faltar.
3. Recusar o roteiro que omitir um fato ou acrescentar um acontecimento.
4. Testar com a história da garrafa.

O owner decidiu não fazer essa correção agora.

## Se houver uma próxima fase

O critério de entrada deveria ser um só: **o owner assistir a um clipe com movimento real e dar nota 4 ou mais.** Sem isso, não vale mexer em roteiro, voz ou legenda.

Teste mínimo sugerido, a R$ 0 e sem código novo de produto:

1. Assistir ao clipe de 23/12 e dar nota.
2. Se for promissor, animar uma imagem já gerada, 5 segundos, na GPU gratuita do Colab.
3. Comparar LTX e Wan 2.2 5B com a mesma imagem.
4. Nota 4 ou mais: planejar a fase. Abaixo disso nos dois: parar, ou decidir sobre gasto com GPU ou serviço pago.

Pendente antes de uso comercial: aceite da licença do LTX pelo owner, licença exata dos pesos do Wan 2.2, regras e cota do Colab gratuito.

## O que fica guardado

- PR #338 (imagem para vídeo): manter aberta como referência, sem integrar.
- PRs e issues antigas: não foram fechadas. A limpeza depende do owner.
- Nenhum código, branch ou histórico foi apagado.

## Estado

`independent: false`. Avaliação artística: NOT_RUN. Validação comercial: NOT_RUN. Gasto: R$ 0. Publicação: nenhuma.
