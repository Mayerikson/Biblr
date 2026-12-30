# PR #79 — Integridade da contagem de quadros WAV

Base `c2e2bc1a819b4cb889fade1b8c5c1486d5b4c8d4`. Branch `codex/pr79-high-fixes`.

O validador aceitava um chunk PCM `fact` sem interpretar sua contagem. Um stream sem `Content-Length` podia declarar 48.000 quadros no `fact` e entregar apenas 24.000 no `data`, com comprimentos RIFF coerentes, e ainda gerar um master.

O parser verifica primeiro se os chunks cabem nos bytes recebidos. A quantidade de quadros é o tamanho do payload completo de `data`, excluído o preenchimento RIFF, dividido pelo `block_align` já verificado. Se presente, o `fact` deve ter pelo menos quatro bytes, ser único e declarar a mesma quantidade. A ordem relativa de `fact` e `data` é livre. WAV PCM sem `fact` continua aceito. O limite de 30.000.000 bytes permanece no recebimento e no parser.

O fluxo existente valida a origem antes da normalização e o master temporário antes de publicar. A regressão ponta a ponta usa o gateway simulado e envia o WAV sem comprimento HTTP. Em ambas as divergências, o estágio retorna falha e o diretório contém apenas `textos.json`, sem áudio, sidecar, manifesto ou temporário.

| Verificação | Antes | Depois |
| --- | --- | --- |
| `fact` correto antes de `data` | PASS | PASS |
| `fact` correto depois de `data` | PASS | PASS |
| `fact` incompleto | FAIL | PASS |
| `fact` duplicado | FAIL | PASS |
| `fact` de 48.000 para 24.000 quadros, sem Content-Length | FAIL | PASS |
| `fact` de 12.000 para 24.000 quadros, sem Content-Length | FAIL | PASS |
| PCM sem `fact`, sem Content-Length, com master válido | NOT_RUN nesta rodada antes da mudança | PASS |
| WAV truncado e dados incompatíveis com `block_align` | NOT_RUN nesta rodada antes da mudança | PASS |
| WAV válido com 30.000.000 bytes, sem Content-Length | NOT_RUN nesta rodada antes da mudança | PASS |

Para reproduzir, rode `python -m pytest -vv tests/test_pr79_ninth_round.py` e `python -m pytest -vv` a partir de `video-biblico-pipeline`, sob o bloqueio de rede do kernel. A execução usou ambiente sem credenciais e seccomp para negar `socket` e `connect` inclusive em subprocessos.

Resultado medido: 19 testes focados aprovados e 586 na suíte completa em 18,53 s. Comparação dos JUnit por classe e nome confirmou os 580 anteriores aprovados, 6 novos e zero removidos. `git diff --check` passou.

Checkout local. Charon e DSS001 fora do diff. CI, backend real, provedores reais e nova auditoria independente ficam **NOT_RUN**. O PR permanece bloqueado. `independent: false`.
