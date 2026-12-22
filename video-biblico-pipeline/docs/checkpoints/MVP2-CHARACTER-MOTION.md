# MVP2 - Character Motion

## 2026-12-22

- Baseline: main 9ca6bb0, PR #219 merged.
- Branch: feat/m2-character-motion.
- Contrato de keyframes e interpolacao smoothstep.
- Transformacoes independentes: posicao, escala e rotacao.
- Composicao RGBA com Pillow e codificacao FFmpeg.
- 106 testes locais PASS em 7.20 segundos.
- Piloto sintetico: dois personagens, Full HD, 25 FPS, 100 frames, 4 segundos.
- Render: 4.277 segundos, 94440 bytes.
- SHA256: b360d9accbcbd8efd91250deb4c4b0987f942d65aff986742f18b664fecbaa39.
- Custo externo: R$0.
- Integracao operacional e cache: pendentes.
- Articulacao corporal e lip sync: nao implementados.
- Homologacao artistica: NOT_ASSESSED.
- MVP1 preservado, tema comercial indefinido, WIP=1.

## Integracao operacional

- FFmpegRenderer integrado ao movimento independente de personagens.
- Camada RGBA intermediaria FFV1 sem perdas.
- Composicao entre middle e foreground com oclusao.
- Cache combinado: assets, trajetorias, cenario, audio e configuracao.
- 131 testes locais PASS em 57.53 segundos.
- Teste integrado: dois personagens, 320x180, 25 FPS, 50 frames, 2 segundos.
- Streams de video, audio e legendas confirmados.
- Movimento, oclusao, cache e bloqueio de asset ausente: PASS.
- Extracao de frames corrigida com fps_mode passthrough.
- Deslocamento inicial apos mux: 22.969 ms; sincronizacao labial nao avaliada.
- Piloto sintetico, audio silencioso, homologacao artistica NOT_ASSESSED.
- Limites operacionais FFV1 pendentes de qualificacao.
- Custo externo R$0. MVP1 preservado.
- Proxima etapa proposta: articulacao corporal modular.

## Benchmark operacional Full HD

- FFV1 BGRA, 1920x1080, 25 FPS, 250 frames, 10 segundos.
- Dois personagens sinteticos com trajetorias independentes.
- Tempo: 12.327 segundos; throughput: 20.28 FPS.
- Arquivo intermediario: 10785202 bytes.
- SHA256: 250f5a9c6522d9b96171db30e19f8ba59e650701645925e26b08c678482c5287.
- FFprobe confirmou codec, dimensoes, formato, duracao e frames.
- Benchmark tecnico PASS; CI anterior 9/9 PASS; regressao local 131/131 PASS.
- Capacidade maxima, timeout global e homologacao artistica pendentes.
- Execucao local usada apenas para qualificacao; arquitetura portavel.
- R$0, MVP1 preservado, tema comercial indefinido.
