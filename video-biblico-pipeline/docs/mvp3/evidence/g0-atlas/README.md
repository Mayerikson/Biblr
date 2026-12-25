# G0 — protótipo do estilo Atlas

Evidência do teste avaliado pelo Founder em 25/12/2026. **Não é código do motor:** as cenas foram dirigidas à mão e
nada daqui é importado por `vbp/`. Serve para não perder o trabalho e para orientar a sessão de movimento.

## Arquivos

| Arquivo | Função |
|---|---|
| `base.py` | Desenha o mapa antigo a partir de litoral real |
| `atlas.py` | Câmera, rotas, vento, abertura do mar e figuras de papel |
| `pint.py`, `p.c` | Figuras usadas pelo atlas e o estilo pintura (nota 3) |
| `som.py` | Trilha e efeitos sintetizados; tempos da legenda |
| `voz2.py` | Vozes locais testadas, recusadas pelo Founder |
| `filme.py` | Legenda, título e renderização com FFmpeg |

## Para repetir

Python 3 com `numpy`, `opencv-python`, `cairocffi`, `soundfile`; `gcc` e `ffmpeg`. Baixar para `geo/` os arquivos
`ne_10m_land`, `ne_10m_lakes` e `ne_10m_rivers_lake_centerlines` (Natural Earth, domínio público), salvando cada um
como `.json`. Baixar para `f/` as fontes IM Fell English SC (`fellsc.ttf`), IM Fell English Italic (`fellit.ttf`) e
Alegreya Sans ExtraBold (`ale.ttf`), do Google Fonts, licença OFL. Colocar a narração, em WAV mono de 48 kHz, em
`out/voz_m.wav`. Os tempos de `som.py` valem só para a narração do teste.

```
gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC p.c -o p.so -lm
python base.py && python som.py && python filme.py atlas
```

Vídeo avaliado: 1920x1080, 30 quadros/s, 16 s, SHA-256
`d4a90c25b4a6a7bea3745c307be5eef1854d323ae969217ea14184eba252a523`. O MP4 não está versionado. Depois da nota, só a
posição do nome "Mar Vermelho" mudou, porque saía cortado; o hash é da versão avaliada, anterior a esse ajuste.
