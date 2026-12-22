# MVP2 - Layered motion

Data: 2026-12-22
Baseline: 4a0b0f5

- Compositor multicamadas com smoothstep.
- Correcao de escaping do filtro FFmpeg.
- 71 testes PASS antes da validacao adicional de assets.
- Render Full HD: 200 frames, 25 FPS, 8 segundos.
- Tempo: 3.46 segundos; tamanho: 160056 bytes.
- SHA256: d9137fddec5841c83a9cda0ec4415c0c7bef9c57a6e5bda20ee9343d3a305cdc
- Validacao de dimensoes, transparencia e identidade dos assets.
- Integracao operacional e cache ainda pendentes.
- Qualidade artistica NOT_ASSESSED.
- WIP=1, R$0, MVP1 preservado, tema indefinido.

## Integracao operacional

- 104 testes locais PASS em 55.72 segundos.
- FFmpegRenderer integrado ao compositor multicamadas.
- Render real com faixa WAV sintetica silenciosa e legendas.
- Cache interno reutilizado e invalidado corretamente.
- Camada ausente bloqueia a renderizacao.
- Invalidacao no pipeline superior ainda pendente.
- Homologacao artistica NOT_ASSESSED.

## Auditoria de invalidacao superior

- Pipeline._run_episode executa RENDER nas execucoes normais que alcancam essa etapa.
- Cache interno considera identidade das camadas, movimentos e audio.
- Hash de aprovacao editorial preservado.
- Gates de publicacao e idempotencia preservados.
- Auditoria estatica PASS; regressao integrada do renderer PASS.
- Homologacao artistica NOT_ASSESSED.
- Proxima frente: movimento independente de personagens.
