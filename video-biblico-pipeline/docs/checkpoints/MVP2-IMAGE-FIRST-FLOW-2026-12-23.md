# MVP2 — Fluxo image-first de ponta a ponta

Data: 2026-12-23
Base: 5ee7914 (branch da PR #338, já com a PR #339 integrada)
Classificação: IN-SCOPE por pedido direto do owner em 23/12/2026
Estado: IMPLEMENTADO E TESTADO LOCALMENTE; execução em GPU NOT_RUN

## O que foi conectado

1. `plan_scene_execution` liga `recommend_directed_scene`, o roteador existente,
   `preview_with_evidence` e `stage_image_first`. A referência é validada no
   registro de ativos; não basta declará-la.
2. `accept_image_first_return` recebe o ZIP do Colab, reconstrói o vínculo com
   a cena e o registro atuais, valida o MP4 e o registra com procedência.
3. `scripts/image_first.py` expõe os dois passos (`plan` e `accept`).
4. O clipe registrado segue para `route_binding` e para o renderizador, sem
   mudança nesses módulos.

Sem novo roteador, banco, registro, renderizador ou dependência.

## Quando a rota local é usada no lugar do I2V

- GPU não confirmada.
- Modelo recomendado sem executor operacional (caso atual do Wan).
- Cena mais longa que o clipe do contrato (121 quadros a 24 fps, 5,04 s).

Sem rota elegível, o resultado é `BLOCKED` com o motivo de cada candidato.

## Limites conhecidos

- O catálogo de exemplo não declara o LTX. Sem termos comerciais verificados, o
  roteador bloqueia a rota I2V. Isso é intencional.
- `accept` exige licença do modelo e evidência; sem elas, não grava nada.
- `text_to_video` não é preparado por este fluxo: o vínculo exige referência.
- A evidência é consultiva. Os casos K01–K04 da PR #316 não estão no catálogo;
  o estado continua `INSUFFICIENT_DATA`.
- O renderizador ainda não exige o digest aprovado durante o render (09.05).

## Piloto de 60–120 s

`data/pilots/cinematic-pilot-001.json`: ficção original, rascunho para revisão
humana, sem definir nicho. 22 cenas dirigidas. No motor, a 140 palavras por
minuto e com áudio silencioso, dura 81,48 s. A duração final depende da voz.
O animatic valida tempo e montagem; não é entrega cinematográfica.

Pendentes: narração Charon, ficha do mensageiro, camadas da cena 19, geração
das cenas em GPU, revisão artística e direitos comerciais do modelo.

## Evidência

- Linux, Python 3.13, FFmpeg: 2012 passed, 1 warning, 183 subtests passed in 84.74s (0:01:24).
- Windows: NOT_RUN nesta alteração. GPU: NOT_RUN.
- Revisão independente: `independent: false`.
- Custo incremental: R$ 0.

## Divergência a reconciliar

`portfolio/active-delivery.yml` (AVP) marca BIBLR-MVP2-MOTION-001 como
PAUSED_BY_OWNER desde 22/12 e ICS-AFFILIATE-001 como entrega ativa. O quadro
não foi alterado aqui; cabe ao owner reconciliar.

## Próxima ação única

Owner: verificar a licença do LTX 2B 0.9.8 distilled e registrar o resultado no
catálogo local, para liberar ou descartar a rota I2V antes de usar a GPU.

## Rollback

Reverter o commit. Nenhum dado ou contrato existente foi migrado.
