# Qualidade, relatório e títulos por episódio

## Relatório automático

Todo render grava `relatorio.json` e `relatorio.md` na pasta do episódio:

- **Qualidade:** decodificação integral, sincronização, duração, volume, trechos
  pretos, congelados ou silenciosos, legendas iguais ao roteiro, acentuação,
  variedade visual, legibilidade da thumbnail e triagem do storyboard.
- **Custos:** estimativas locais. O valor confirmado fica vazio de propósito.
- **Procedência:** origem, modelo, licença e SHA-256 de cada mídia usada.
- **Desempenho:** tempo por etapa, falhas, bloqueios e intervenções humanas.

Uma falha crítica reprova o episódio; não há média que a compense. Imagem
provisória e narração silenciosa são falhas críticas. Avaliação artística e
direitos comerciais ficam `NOT_ASSESSED` até uma pessoa conferir. Problema no
relatório não descarta o vídeo: fica registrado como `episode_report_failed`.

O envio `--live` é recusado quando:

- falta o relatório, ele é de outro vídeo ou tem falha crítica;
- alguma imagem ou áudio gerado não tem a licença do modelo registrada para aquele arquivo, ou a licença proíbe uso comercial.

A licença vem do registro gravado pelo motor, de `vbp assets add` ou de uma linha com o nome exato em
`licencas.csv`. Imagens do Cloudflare saem sem licença de propósito, enquanto a issue #160 estiver aberta.
O DRY_RUN continua disponível e lista as pendências em `publish_plan.json`. Isso confere registros; não é
parecer jurídico nem aprovação artística.

```powershell
python scripts\vbp.py episode-report EP001   # refaz o relatório
python scripts\vbp.py episode-report         # repetibilidade; mínimo de 3 episódios distintos
```

## Legenda visível e enquadramento

Desligados por padrão. Em `config/pipeline.toml`:

```toml
[video]
largura = 1080
altura = 1920
legenda_gravada = true      # texto na própria imagem
enquadramento = "inteira"   # mostra a imagem toda; "cortar" preenche a tela
cor_fundo = "#101010"
```

- A legenda gravada usa o mesmo SRT, em blocos curtos de até duas linhas. No vertical, ficam livres os 20% de
  baixo e os 10% de cima da tela. O MP4 sai sem a faixa separada, para o texto não aparecer duas vezes, e o
  `legendas.srt` continua na pasta.
- `inteira` nunca corta a borda: a câmera só se aproxima devagar. Vale para cenas de imagem única; clipes e cenas
  em camadas mantêm o próprio enquadramento.
- Para gerar imagens já no vertical, ajuste também a largura e a altura do provedor em `[imagens]`.
- A thumbnail continua horizontal, 1280x720.

## Thumbnail

O texto usa a maior fonte que cabe na área segura, com quebra de linha, e deixa
livre o canto da duração. O motor compara as imagens do episódio, guarda até 3
candidatas distintas em `thumbnails/` e registra as medidas. Isso mede leitura,
não CTR.

## Títulos

Com `roteiro.titulos_alternativos = true`, a revisão traz até 3 opções, com
avaliação editorial. Escolha antes de aprovar: `/titulo EP001 2` no Telegram ou
`python scripts\vbp.py title EP001 --opcao 2`.

## Acentuação

As legendas são gravadas em UTF-8 e o acento se mantém no MP4. Um roteiro com 3 ou
mais palavras certamente sem acento volta para o LLM corrigir.
