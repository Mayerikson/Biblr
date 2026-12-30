# MVP 7, etapas 0 e 1: vídeo Atlas com voz, trilha e legenda

**Situação:** primeira versão com nota **3,2** em 29/12/2026, por causa da voz robotizada. Segunda versão pronta com a voz que recebeu nota 4 no [teste cego](VOZES.md); aguarda nova nota. A etapa 2 só começa com nota 4 ou mais.

## Etapa 0: cenas recuperadas

As 9 cenas foram geradas de novo a partir do repositório. O SHA-256 dos nove arquivos é igual ao registrado no [checkpoint da sessão 08](../../mvp3/sessions/CHECKPOINT-SESSAO-08.md). As cenas 1 e 5, que faltavam no Drive, podem ser refeitas a qualquer momento.

## Etapa 1: o que foi feito

| Parte | Resultado |
| --- | --- |
| Vídeo | 56,4 s, 1920×1080, 30 quadros por segundo |
| Voz | VoxCPM2 (Apache 2.0), criada por descrição e aprovada com nota 4; ninguém foi clonado |
| Trilha | Composta por código em `vbp/score.py`; muda com o clima da cena e abaixa durante a fala |
| Legenda | Entra com a fala medida, não mais por estimativa |
| Volume | -15 LUFS, pico perto de -1,5 dBTP |
| Dossiê | Origem, licenças, data e identificação do arquivo final |
| Custo | R$ 0, sem Claude e sem chave para gerar |

O texto do roteiro e o desenho aprovado não mudaram. Só o tempo da legenda e das etiquetas de nome passou a seguir a voz.

## Para repetir

Preparar `PASTA/geo` e `PASTA/f` como no [README do G0](../../mvp3/evidence/g0-atlas/README.md). Colocar a amostra da voz em `PASTA/voz-narrador.wav`. Precisa de `numpy`, `opencv-python`, `cairocffi`, `soundfile`, `voxcpm` e `ffmpeg`.

```
python scripts/mvp7_final.py tudo PASTA
```

Com as falas prontas, leva cerca de 8 minutos em 2 núcleos, sem placa de vídeo. Gerar as falas levou 20 minutos no GitHub gratuito, com duas tomadas de cada uma. O vídeo fica em `PASTA/out/abraao-final.mp4`.

## Limites

- O reconhecimento automático entendeu todas as frases, com variações na grafia de Harã, Siquém e Moré. A naturalidade depende do ouvido do fundador.
- Teste no celular e no Windows: não feitos.
- Antes de publicar: citar a Pleiades (CC BY 3.0) na descrição e fazer a revisão teológica.
- Nada foi publicado.
