# Técnicas, modelos e reutilização

## Técnicas cinematográficas

| Técnica | Classe | Estado | Motivo |
|---|---|---|---|
| Quadro por cena com plano, luz e ação | Necessária | Ligada | Base de todo curta sem GPU |
| Ficha visual repetida (personagem, objeto, lugar) | Necessária | Ligada | Continuidade mínima sem treino |
| Câmera suave sobre imagem | Necessária | Ligada | Custo quase zero |
| Relógio único de áudio e cortes | Necessária | Ligada | Evita deriva; medido em 0,005 s |
| Ambiente gerado e rebaixado sob a voz | Complementar | Ligada, opcional | Sem direitos de terceiros |
| Edição com imagem de referência (FLUX.2) | Complementar | Futura | Melhor caminho para identidade; custo de tempo na CPU |
| Imagem para vídeo, LTX 2B e Wan 2.2 5B | Complementar | #338, sem execução em GPU | Traz atuação e movimento reais |
| Camadas com paralaxe | Complementar | Manual | Precisa separar fundo e figura |
| Personagem 2D articulado | Experimental | Manual | Serve a desenho, não a realismo |
| Blender e HyperFrames | Experimental | Só sondagem | Ganho não demonstrado para curta narrado |
| Sincronismo labial | Futura | — | Não há diálogo visível nos pilotos |
| Texto para vídeo direto | Descartada agora | — | Menos controle que imagem para vídeo |
| Imagens de banco ou desenhadas por assistente | Descartada | — | O motor precisa produzir a própria mídia |

## Modelos

| Uso | Modelo | Licença | Decisão |
|---|---|---|---|
| Texto, no Estúdio | Gemma 4 12B, via Ollama | Apache-2.0 | Escolhido por comparação; ver evidências |
| Texto, no PC | Gemini com cota grátis; Ollama | termos do Google; Apache-2.0 | Mantidos |
| Imagem, no Estúdio | FLUX.2 klein 4B Q4 | Apache-2.0 | Escolhido: 4 passos, roda em CPU |
| Imagem, no PC | Cloudflare FLUX.2 klein | #160 em aberto | Mantido, com teto diário |
| Voz | Kokoro-82M | Apache-2.0 | Escolhido: 96 a 98% de palavras reconhecidas por ASR |
| Voz | Charon (Gemini), Azure | termos do provedor | Prontos, atrás do bloqueio de TTS remoto |
| Vídeo | LTX 2B 0.9.8 | licença própria, com aceite | Bloqueado pelo aceite |
| Vídeo | Wan 2.2 TI2V 5B | Apache-2.0 | Primeira opção para o teste em GPU: dispensa aceite |

## Reutilização

| Necessidade desta etapa | O que já existia | Decisão |
|---|---|---|
| Rodar sozinho | `autopilot`, `Pipeline`, `Budget`, `Observer` | Estendidos; nenhum segundo autopilot |
| Registrar decisões | tabela `kv` e `events.jsonl` | Reusados; esquema do banco intacto |
| Critérios técnicos | `validate_script`, `art_review`, `ptbr` | Reusados |
| Imagem gratuita | provedor `a1111` | Reusado: o servidor aberto fala o mesmo protocolo |
| Voz e mixagem | `local_tts`, `media.build_video`, `shot_timeline` | Estendidos |
| Relatório e thumbnail | `episode_report`, `thumbnail`, `packaging` | Reusados sem mudança |
| Geração dividida entre máquinas | `--image-scenes`, `Manifest` | Reusados; só a reunião é nova |
| Laboratório de áudio AP-01 a AP-10 | módulos `audio_*` | Seguem manuais. A cadeia do render já nivela; ligar AP exige escuta comparada |
