# Reliability Engineering — SRE

Status: plano-alvo. Metas só serão consideradas atingidas após medição e teste.

## Sinais
Disponibilidade, latência, taxa de erros, filas, idade de tarefas, throughput, falhas de render, CPU/RAM/disco, erros de APIs, integridade de banco, custo/latência de modelos, retries e bloqueios de política.

## Instrumentação
Reutilizar `vbp/obs.py` e `vbp/budget.py`. Avaliar OpenTelemetry. Prometheus/Grafana/Loki/Sentry são candidatos, não dependências obrigatórias. Escolher após avaliar custo e complexidade.

## Resiliência
Timeout explícito, retry limitado com backoff/jitter, circuit breaker, idempotência, checkpoints, escrita atômica, isolamento de renderização, limites de recursos, cancelamento e dead-letter queue.

## Backup e recuperação
Definir RPO/RTO por dado e serviço. Backups consistentes, cópia externa independente, hashes, verificação, restauração em ambiente isolado e registro dos exercícios. Metas candidatas: RPO até 15 minutos e RTO até 2 horas para serviços críticos, sujeitas a custo e viabilidade; não declarar cumpridas sem teste.

## Incidentes
Registrar severidade, início, impacto, sistemas, mitigação, causa raiz, recuperação, perda de dados, ações preventivas e responsável.

## Aceite
Simular interrupção de processo, provedor indisponível e falha de render; restaurar backup; validar alertas e logs sem segredos; documentar limitações.
