# Biblr 0.3.0

Pipeline local-first para produzir vídeos educativos de narrativas bíblicas com IA, revisão humana, orçamento limitado, observabilidade e renderização extensível.

## Estrutura

- [`video-biblico-pipeline/`](video-biblico-pipeline/): aplicação principal, CLI, pipeline, testes, prompts, documentação e plugins de renderização.
- [`.github/workflows/ci.yml`](.github/workflows/ci.yml): testes automatizados no GitHub Actions.

## Requisitos

- Python 3.11 ou superior.
- FFmpeg e FFprobe disponíveis no `PATH`.
- `uv` recomendado para ambiente isolado; `pip` também é suportado.

## Instalação no Windows CMD

```cmd
cd video-biblico-pipeline
uv venv
uv pip install -e ".[dev]"
python scripts\vbp.py doctor
python scripts\vbp.py renderers
python scripts\vbp.py demo
```

Sem `uv`, use `python -m venv .venv`, ative o ambiente e execute `python -m pip install -e ".[dev]"`.

## Segurança e operação

- O FFmpeg permanece como renderer padrão.
- Plugins externos precisam estar explicitamente permitidos em `render.allowed_plugins`.
- Publicação permanece em `DRY_RUN` por padrão e exige aprovação humana para ações reais.
- Segredos ficam em `.env` ou no ambiente local; nunca devem ser commitados.
- Workspaces, bancos e artefatos gerados devem permanecer fora do Git.

## Documentação principal

- [README do pipeline](video-biblico-pipeline/README.md)
- [HANDOFF](video-biblico-pipeline/HANDOFF.md)
- [Baseline técnico](video-biblico-pipeline/docs/BASELINE-TECHNICO.md)
- [Plano de implementação do MVP](video-biblico-pipeline/docs/MVP-IMPLEMENTATION-PLAN.md)
- [Arquitetura](video-biblico-pipeline/docs/ARCHITECTURE.md)
- [Roadmap de engenharia e backlog](video-biblico-pipeline/docs/ROADMAP.md)
- [Política de versionamento](video-biblico-pipeline/docs/VERSIONING.md)
- [Governança do repositório](video-biblico-pipeline/docs/REPOSITORY-GOVERNANCE.md)
- [Auditoria de branches](video-biblico-pipeline/docs/BRANCH-AUDIT.md)
- [Roadmap de evolução da inteligência](video-biblico-pipeline/docs/ROADMAP-INTELLIGENCE-EVOLUTION.md)
- [ADRs 019–022 — benchmark, inteligência editorial/visual e segurança de agentes](video-biblico-pipeline/docs/DECISIONS.md)
- [Observabilidade](video-biblico-pipeline/docs/OBSERVABILITY.md)
- [Bounded efficiency](video-biblico-pipeline/docs/EFFICIENCY.md)
- [Piloto de render — Rute 1](video-biblico-pipeline/docs/PILOTO-RENDER-RUTE.md)

## Atualizar este repositório

Consulte [MIGRACAO-GITHUB.md](MIGRACAO-GITHUB.md) para aplicar a estrutura 0.3.0 em um clone existente, validar e publicar por Pull Request.

## Estado dos renderers

| Engine | Estado nesta versão |
|---|---|
| FFmpeg | Incluído e padrão |
| Three.js | Adaptador futuro; não incluído |
| HyperFrames | Adaptador futuro; não incluído |
| Blender | Adaptador futuro; não incluído |

Consulte `video-biblico-pipeline/plugins/renderers/README.md` antes de desenvolver ou instalar plugins.
