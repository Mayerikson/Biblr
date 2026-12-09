# Biblr

**Estúdio de produção audiovisual educativa, com IA, rastreabilidade e revisão humana.**

O Biblr é um projeto local-first que transforma uma pauta em uma produção audiovisual revisável: pesquisa e evidências, roteiro, storyboard, preparação de mídia, narração, renderização, controle de qualidade e preparação para publicação.

A prioridade atual é **homologar e publicar o primeiro episódio bíblico completo**. A arquitetura deve servir a essa entrega; novas frentes de produto permanecem congeladas quando não forem necessárias para desbloquear a produção do episódio.

## Estado do projeto

- **Repositório canônico da aplicação:** [`video-biblico-pipeline/`](video-biblico-pipeline/).
- **Objetivo imediato:** um episódio de 8–15 minutos em PT-BR, 16:9, com voz e assets reais licenciados, legendas, thumbnail e pacote editorial.
- **Derivados do MVP:** 3–5 vídeos verticais com narrativa própria.
- **Publicação inicial:** manual ou privada, sempre após revisão e aprovação humana.
- **Não declarar como concluído:** TTS real, episódio integral, Shorts finais ou publicação externa sem evidência de execução.

Consulte o [plano de implementação do MVP](video-biblico-pipeline/docs/MVP-IMPLEMENTATION-PLAN.md) para os gates e ciclos de homologação.

## Começar

### Requisitos

- Windows 10/11, Linux ou macOS.
- Python 3.11 ou superior.
- FFmpeg e FFprobe no PATH.
- `uv` recomendado; pip também é suportado.

### Windows CMD

```cmd
cd video-biblico-pipeline
uv venv
uv pip install -e ".[dev]"
python scripts\vbp.py doctor
python scripts\vbp.py renderers
python scripts\vbp.py demo
```

Para instruções completas, configuração e operação, consulte o [README da aplicação](video-biblico-pipeline/README.md) e o [runbook](video-biblico-pipeline/docs/RUNBOOK.md).

## Mapa do repositório

| Caminho | Finalidade |
|---|---|
| [`.github/workflows/`](.github/workflows/) | CI do repositório |
| [`video-biblico-pipeline/`](video-biblico-pipeline/) | Aplicação ativa: código, testes, configuração, prompts e documentação |
| [`docs/`](docs/) | Documentação de organização e manutenção do repositório |
| [`scripts/maintenance/`](scripts/maintenance/) | Utilitários de manutenção do repositório |
| [`biblr/Biblr-main/`](biblr/Biblr-main/) | Snapshot histórico importado; não é a fonte de desenvolvimento ativa |
| [`BIBLR_AI_HANDOFF.md`](BIBLR_AI_HANDOFF.md) | Contexto de continuidade para sessões de IA |

A estrutura detalhada está em [docs/REPOSITORY-STRUCTURE.md](docs/REPOSITORY-STRUCTURE.md). O índice documental está em [docs/README.md](docs/README.md).

## Segurança e governança

- Trabalhe em branches e Pull Requests; não desenvolva diretamente em `main`.
- Execute a suíte de testes e `git diff --check` antes de solicitar revisão.
- Publicação e ações externas permanecem sujeitas a aprovação humana explícita.
- Use `.env` local para segredos; nunca os versione.
- Não confunda documentação, protótipos, demonstrações ou testes simulados com integrações reais homologadas.

## Escopo congelado até o primeiro episódio

Novos agentes, analytics avançado, comércio de afiliados, automação cross-platform, novos renderers e vertentes editoriais adicionais não entram no MVP, salvo se uma dependência concreta bloquear a produção do episódio-piloto.

## Licença

A licença do projeto ainda precisa ser definida pelo responsável.

## Execução no portfólio 2027

O Biblr mantém uma faixa de entrega protegida de 7 horas semanais no plano de portfólio. Consulte [Portfolio Execution Commitments 2027](video-biblico-pipeline/docs/PORTFOLIO-EXECUTION-COMMITMENTS-2027.md) e o contrato comum [Portfolio Execution Control](https://github.com/Mayerikson/Portfolio-Intelligence-Agent/blob/main/docs/PORTFOLIO-EXECUTION-CONTROL.md). A prioridade do MVP continua sendo homologar o primeiro episódio seguindo C0–C7; novas ideias não interrompem o ciclo ativo sem decisão explícita e registro do trade-off.

## Pesquisa pós-MVP

- [Estratégia de provedores de imagem](video-biblico-pipeline/docs/IMAGE-PROVIDER-STRATEGY.md): avaliação de Prodia e alternativas, custos, cotas, cache, proveniência e gates. Documento de oportunidade; não altera a prioridade C0–C7 nem autoriza integração.
