# Estúdio na nuvem

O fluxo `Estúdio` do GitHub Actions roda o motor deste repositório de ponta a ponta. Sem chaves, sem custo
(repositório público) e sem assistente: ele escreve, dirige, desenha, narra, monta e avalia.

| Trabalho | Motor | Licença |
|---|---|---|
| História, tom e quadros | Ollama com Gemma 4 12B | Apache-2.0 |
| Imagens, uma máquina por cena | stable-diffusion.cpp com FLUX.2 klein 4B | MIT; pesos Apache-2.0 |
| Inspeção dos quadros | Gemma 4 12B, com visão | Apache-2.0 |
| Voz | Kokoro-82M | Apache-2.0 |
| Som ambiente e montagem | FFmpeg | LGPL/GPL |

## Usar

No GitHub: **Actions → Estúdio → Run workflow**. Preencha ID, título e a história em uma ou duas frases.
**Formato:** `vertical` gera 1080x1920, com legenda na imagem e narração de até 60 s.

**Etapa:** `roteiro` para antes das imagens. Leia o texto no passo *Texto e quadros*. Se aprovar, rode de novo com o
mesmo ID e formato, etapa `completo` e o número daquela execução em *origem*. Assim as imagens usam o texto que você leu.

O resultado fica em *Artifacts* por 30 dias, no pacote `episodio`: vídeo, thumbnail, legendas, roteiro e relatório.

Tudo ali é público, como o repositório. Não use temas confidenciais.

## Como ele cuida da qualidade

Resolve a história antes de escrever, corta frases inteiras quando o texto passa do tempo, revisa, troca palavras que o dicionário não conhece e recusa
ferimento, sangue e nudez. Depois de desenhar, um modelo com visão conta as pessoas e procura corpo deformado,
imagem dividida e texto. Se falhar, redesenha uma vez. Se falhar de novo, o relatório reprova o episódio.

O inspetor não julga beleza nem continuidade. Isso continua sendo seu.

## O que ele não faz

Não publica, não aprova por você e não chama serviço pago. A política usada é
[`config/autonomia.example.toml`](../config/autonomia.example.toml); quando ela vencer, o fluxo para.

## No seu PC

O mesmo `config/pipeline.studio.example.toml` funciona no Windows com Ollama e o `sd-server` do
[stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp/releases). A versão Vulkan usa placa AMD
e deve ser bem mais rápida que a CPU. **NOT_RUN no seu PC.** Os arquivos e hashes estão em `scripts/studio-setup.sh`.
