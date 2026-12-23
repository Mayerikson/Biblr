# Vídeo por IA no piloto automático

    imagem da cena -> pacote -> Colab (GPU grátis) -> retorno conferido -> SEU OK -> montagem

Desligado por padrão. O roteiro e o storyboard aprovados nunca são alterados: o
clipe autorizado entra só na montagem e é conferido por SHA-256 a cada render.

## Ligar

1. Confira os termos do modelo de vídeo e do gerador de imagens.
2. No `config/pipeline.toml`, em `[gpu_video]`, use `enabled = true` e preencha as
   quatro linhas de licença e evidência.
3. Em `[multimodal.providers.ltx]`, use `enabled = true` e `commercial_use = true` e
   acrescente `commercial_terms_source`, `commercial_terms_verified_at`,
   `commercial_terms_valid_until` e a tabela `[multimodal.providers.ltx.price]`
   com `estimated_cost = "0"`, `currency = "BRL"`, `unit`, `source`,
   `verified_at` e `valid_until`. Datas em ISO 8601 com fuso.
4. Com o Google Drive para computador, aponte `pasta_saida` para
   `Biblr-MVP2/fila` e `pasta_retorno` para `Biblr-MVP2/returns`. Sem ele, copie os
   ZIPs à mão entre as pastas.

Também são necessários `direcao_cinematografica = true`,
`continuous_shot_clock = true` e narração WAV, como na configuração do piloto.

## Usar

Quando o motor avisar "aguardando GPU", abra `notebooks/biblr_gpu.ipynb` no Colab,
escolha GPU T4 e execute tudo. Sem GPU, o notebook para antes de marcar qualquer
tentativa. Depois do retorno, veja os clipes e responda:

```powershell
python scripts\vbp.py gpu status EP001
python scripts\vbp.py gpu approve EP001 --por "Seu nome"     # ou /clipes EP001 no Telegram
python scripts\vbp.py gpu reject EP001 --cenas 2              # a cena volta a usar a imagem
```

| Situação | O que o motor faz |
|---|---|
| Sem retorno no prazo | Segue com as imagens |
| Retorno inválido | Recusa, mostra o motivo e aceita um arquivo novo |
| Cena acima de 5,04 s, sem procedência ou sem direção | Usa a imagem |
| Modelo sem termos conferidos | Nada sai da máquina |
| Clipe alterado depois do OK | Bloqueia a montagem |

## Wan 2.2 (preparado, desligado)

O contrato e o executor repetem as configurações dos casos K04 da PR #316. Falta,
antes de ligar: conferir a licença de cada arquivo de peso, instalar ComfyUI e
ComfyUI-GGUF em `/content/ComfyUI`, guardar os três pesos em `models/wan/` e criar
`checkpoints/wan-cache-manifest.json` com repositório, revisão de 40 caracteres,
tamanho e SHA-256. Sem o manifesto fixado, o executor recusa. O K04-B falhou na
persistência do objeto; ligar o Wan não o homologa.

## Estado

Implementado e testado com vídeo sintético. Execução em GPU: NOT_RUN, para LTX e Wan.
