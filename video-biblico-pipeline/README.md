# Video Bíblico Pipeline

**Versão declarada do pacote:** `0.3.0` (sem release nova nesta atualização)

**Da pauta ao vídeo educativo pronto, com IA fazendo o trabalho pesado e uma pessoa revisando o que importa.**

Pipeline local-first que transforma título + tema + referências bíblicas em vídeo longo de narrativa (imagem + narração):
roteiro validado → storyboard com enquadramentos cinematográficos → **aprovação humana** → imagens → narração →
render com movimento de câmera, legendas e thumbnail → publicação privada/agendada no YouTube.

> **Estado do produto (18/12/2026):** MVP 1 congelado como prova de conceito ilustrada. O [encerramento e plano do MVP 2](docs/planos-antigos/MVP1-CLOSURE-MVP2-PLAN.md) registra evidências, motores editoriais já integrados e a prioridade de produção cinematográfica. A direção aceita é um estúdio audiovisual de uso multi-editorial (bíblico como linha inicial), com escolha de tema baseada em demanda, calendário, revisão externa e aprendizado com métricas; futura integração ICS. A demonstração abaixo é do pipeline existente, não um sistema de animação ou inteligência de audiência já homologado. Não reexecutar DSS001 nem ativar provedores externos para esta entrega.

> Novo por aqui (pessoa ou IA)? Comece por **[HANDOFF.md](HANDOFF.md)**.

## Por que existe
Canais "dark" 100% automáticos rendem centavos por mil views e estão na mira da política de conteúdo inautêntico do
YouTube. Este projeto aposta no oposto: conteúdo educativo, fiel ao texto, com direção visual e revisão humana —
e usa o canal como topo de funil para produtos de maior valor (ver [docs/arquitetura/STRATEGY.md](docs/arquitetura/STRATEGY.md)).

## Princípios
- **Determinístico primeiro:** validação, regras de enquadramento, legendas e estado em Python; LLM só redige.
- **Gate humano obrigatório**, selado por hash do conteúdo aprovado.
- **DRY_RUN por padrão**; publicação real só com `--live` e sempre privada/agendada.
- **Model-portable:** Ollama, LM Studio, Groq, OpenRouter, Gemini — troca no TOML.
- **Bounded efficiency:** orçamento por execução, cache, idempotência, no máximo 2 tentativas.
- **Explicável e observável:** run_id, eventos JSONL, `run_summary.json`, `*.explain.json`.

## Requisitos
Python ≥ 3.11 e ffmpeg no PATH. Opcionais: `pip install -r requirements-optional.txt` (Pillow e YouTube API).

## Começo rápido
```bash
python scripts/vbp.py doctor
python scripts/vbp.py demo                       # ponta a ponta sem internet; vídeo em workspace-demo/
python scripts/vbp.py init                       # cria config/pipeline.toml e .env
python scripts/vbp.py import-pauta data/pauta.example.csv
python scripts/vbp.py run -e EP001               # para no gate humano
python scripts/vbp.py approve EP001 --por "Seu Nome"
python scripts/vbp.py run -e EP001               # mídia + render + publish_plan (DRY_RUN)
python scripts/vbp.py explain EP001 --timeline
python scripts/vbp.py report
```

## Testes
```bash
pip install -r requirements-dev.txt
python -m pytest -q        # execute a suíte atual; registre a contagem obtida no ambiente
```

## Documentação
| Arquivo | Conteúdo |
|---|---|
| [docs/historico/PILOTO-RENDER-RUTE.md](docs/historico/PILOTO-RENDER-RUTE.md) | piloto comparativo de renderização com Rute 1 (ainda não executado) |
| [docs/planos-antigos/MVP1-CLOSURE-MVP2-PLAN.md](docs/planos-antigos/MVP1-CLOSURE-MVP2-PLAN.md) | plano canônico do MVP 2, etapas, gates e estimativas |
| [docs/visual/BIBLR-MOTION-PRODUCTION-CATALOG.md](docs/visual/BIBLR-MOTION-PRODUCTION-CATALOG.md) | catálogo de templates, workflows, engines e capacidades audiovisuais recuperadas |
| [HANDOFF.md](HANDOFF.md) | contexto da conversa, estado real, próximos passos, prompt de continuidade |
| [AGENTS.md](AGENTS.md) | regras para qualquer IA que trabalhar no repositório |
| [docs/DECISIONS.md](docs/DECISIONS.md) | ADRs: decisões, alternativas, justificativas, riscos |
| [docs/ROADMAP.md](docs/ROADMAP.md) | backlog geral priorizado de engenharia |
| [docs/arquitetura/VERSIONING.md](docs/arquitetura/VERSIONING.md) | política SemVer e critérios de release |
| [docs/arquitetura/REPOSITORY-GOVERNANCE.md](docs/arquitetura/REPOSITORY-GOVERNANCE.md) | fluxo de PR e proteção da main |
| [docs/historico/BRANCH-AUDIT.md](docs/historico/BRANCH-AUDIT.md) | auditoria das branches em 07/12/2026 |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | componentes, fluxo, extensões |
| [docs/arquitetura/ARCHITECTURE-EXTENSION-0.4.0.md](docs/arquitetura/ARCHITECTURE-EXTENSION-0.4.0.md) | extensão 0.4.0: RAG rastreável, observabilidade, qualidade editorial, ética e sandbox |
| [docs/arquitetura/OBSERVABILITY.md](docs/arquitetura/OBSERVABILITY.md) | logs, métricas, explicações, health check |
| [docs/historico/BASELINE-TECHNICO.md](docs/historico/BASELINE-TECHNICO.md) | auditoria do estado real do código e limites de validação |
| [docs/arquitetura/EFFICIENCY.md](docs/arquitetura/EFFICIENCY.md) | orçamento, medido × estimado |
| [docs/editorial/RESEARCH.md](docs/editorial/RESEARCH.md) | política do YouTube, mercado, fontes |
| [docs/arquitetura/STRATEGY.md](docs/arquitetura/STRATEGY.md) | modelo de negócio e validação |
| [docs/arquitetura/REUSE.md](docs/arquitetura/REUSE.md) | o que veio do Fitness-Manager, jobs-engine e Spec |
| [docs/planos-antigos/MVP-IMPLEMENTATION-PLAN.md](docs/planos-antigos/MVP-IMPLEMENTATION-PLAN.md) | próximos ciclos de implementação do MVP |
| [docs/RUNBOOK.md](docs/RUNBOOK.md) | rotina semanal e solução de problemas |
| [tasks/prd-pipeline-video-v1/](tasks/prd-pipeline-video-v1/) | PRD, TechSpec e tarefas (SDD) |

## Licença
Ainda não definida pelo owner.


## Novos recursos de governança

- `docs/arquitetura/DATA-CONTRACTS.md`: contrato versionado para eventos de execução.
- `docs/editorial/PUBLICATION-COMPLIANCE.md`: checklist humano, vinculado ao hash dos artefatos, obrigatório em publicação LIVE.
- `docs/vozes/VOICE-LAB.md`: biblioteca PT-BR e adaptadores TTS com orçamento; DRY_RUN por padrão.
- `python scripts/vbp.py voice init`: cria dez perfis de voz no workspace.
- `python scripts/vbp.py compliance init EP001`: inicia revisão pré-publicação.

- `docs/visual/VISUAL-DESIGN-SYSTEM.md`: tokens e critérios de consistência visual sem repetição mecânica.
- `prompts/platform-policy-review.md`: pesquisa atual de políticas oficiais antes da publicação.

- `python scripts/vbp.py assets init/add/check`: procedência, licença e hash dos ativos.


## Engines de renderização

O renderer padrão continua sendo FFmpeg. A partir da API 1, engines externos podem ser instalados como plugins Python com entry point no grupo `vbp.renderers`; consulte `plugins/renderers/README.md`. Por segurança, o ID do plugin também precisa estar explicitamente listado em `render.allowed_plugins` no TOML local. Plugins Python executam código no mesmo processo do pipeline: instale somente código revisado e confiável. Three.js, HyperFrames e Blender são alvos de integração documentados, não engines incluídas ou instaladas nesta versão.


## Diretriz empresarial — Perennial Adaptive Enterprise

O Biblr adota a diretriz **Perennial Adaptive Enterprise** como princípio obrigatório: tecnologia substituível, conhecimento institucional acumulativo e capacidade permanente de adaptação.

- [Constituição Biblr — Perennial Adaptive Enterprise](docs/arquitetura/BIBLR-PERENNIAL-ADAPTIVE-ENTERPRISE.md): princípios, arquitetura-alvo, níveis de autonomia, critérios de mudança e roadmap PEA.
- [ADR-018 — Perennial Adaptive Enterprise](docs/DECISIONS.md#adr-018--biblr-perennial-adaptive-enterprise): decisão formal e limites aprovados.

A diretriz orienta evolução incremental. Não declara implementadas capacidades ainda planejadas nem autoriza migrações, custos, pivôs ou operações externas sem aprovação.
