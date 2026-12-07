# Auditoria de branches — 2026-12-07

Repositório: Mayerikson/Biblr
Base auditada: main em 9f197fb68e465f03921babe4f504c370ea7d0a74.
Método: comparação de cada branch com a SHA da main. ahead_by=0 indica ausência de commits exclusivos na branch comparada. Branch divergente exige inspeção do conteúdo exclusivo.

## Branch divergente com conteúdo exclusivo

| Branch | Ahead | Behind | Conteúdo exclusivo | Decisão |
|---|---:|---:|---|---|
| feat/biblr-openrouter-routing | 1 | 19 | ROADMAP-BEI-EXECUTIVE-ADVISOR.md e ROADMAP-OPENROUTER.md (somente documentação) | Não fazer merge automático. Revisar e preservar conteúdo útil antes de arquivar/excluir. |

## Branches sem commits exclusivos em relação à main

As 25 branches abaixo retornaram ahead_by=0:
- cleanup-biblr-0.3.0
- docs/biblr-agentic-architecture
- docs/biblr-audio-post-production
- docs/biblr-baseline-audit
- docs/biblr-cognitive-framework
- docs/biblr-enterprise-architecture
- docs/biblr-enterprise-governance
- docs/biblr-perennial-adaptive-enterprise
- docs/biblr-strategic-evolution
- docs/roadmap-intelligence-evolution
- feat/biblr-e1-reliability-foundation
- feat/biblr-pea03-adaptive-intelligence
- feat/biblr-v015-coverage-gate
- feat/biblr-v0151-unified-llm-runtime
- feat/biblr-v0152-json-recovery
- feat/biblr-v0153-openrouter
- feat/elevenlabs-voice-pipeline
- feature/biblr-0.4.0-a-contracts
- feature/biblr-0.4.0-architecture
- feature/biblr-0.4.0-b-ingestion
- feature/biblr-0.4.0-b-research-engine
- feature/biblr-0.4.0-b-research-store
- feature/biblr-0.4.0-c-claim-citations
- fix/biblr-0.4.0-c-research-store-tests
- fix/biblr-baseline-config

Essas branches estão atrás da main e não apresentam commits exclusivos na comparação. São candidatas à limpeza, mas a exclusão não foi executada nesta fase.

## Limites e cautelas

- ahead_by=0 comprova ausência de commits exclusivos, mas não substitui a verificação de PRs abertos, automações, referências externas ou necessidade de retenção operacional.
- feat/biblr-openrouter-routing não deve ser mesclada como implementação OpenRouter: o commit exclusivo identificado adiciona apenas dois documentos de roadmap.
- Nenhuma branch foi excluída ou sobrescrita nesta auditoria.
- A main permanece sem proteção na consulta realizada.

## Próxima ação

Confirmar ausência de PR aberto, automação ou uso externo dependente e então excluir as branches candidatas em lote controlado. Para a branch divergente, revisar e decidir explicitamente o destino dos dois documentos exclusivos.
