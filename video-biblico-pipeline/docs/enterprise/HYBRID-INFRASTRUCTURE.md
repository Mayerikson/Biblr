# Infraestrutura Híbrida

Status: arquitetura-alvo; serviços cloud ainda dependem de decisão e implementação.

## Local
Desenvolvimento, CLI, pipeline Python, FFmpeg, renderização, SQLite local, testes, homologação, sandbox e cache.

## Cloud (quando implementada)
Dashboard/API, autenticação remota, orquestração de tarefas remotas, notificações, monitoramento central, backups externos e workers opcionais.

## Persistência
SQLite permanece enquanto atender ao uso local. Não sincronizar o mesmo arquivo SQLite para escrita concorrente em várias máquinas. PostgreSQL só deve ser avaliado quando concorrência, multiusuário ou execução distribuída justificarem.

Migração exige inventário, plano de dados, schemas versionados, testes de integridade, backup, ensaio de restauração e rollback.

## Comunicação
HTTPS/TLS, WebSocket quando necessário, filas para tarefas assíncronas, IDs de correlação, idempotência, timeout, retry com backoff e dead-letter queue.

## Offline
O pipeline local continua tarefas independentes de serviços externos. Integrações indisponíveis falham explicitamente e deixam tarefa pendente ou usam fallback previamente aprovado. Nunca simular sucesso.

## Evolução
Começar com aplicação modular e processos isolados. Adicionar broker, workers distribuídos, containers ou orquestração avançada somente após medir gargalos, concorrência, custo e requisitos de disponibilidade.
