# Biblr

> **Referência documental complementar (21/12/2026 — inteligência visual e thumbnails):** [Checkpoint de inteligência visual](video-biblico-pipeline/docs/checkpoints/MVP2-VISUAL-THUMBNAIL-KNOWLEDGE-2026-12-21.md). CAPTURE-ONLY; #196–199 integradas no baseline `df24bac`; próxima auditoria deve reconciliar visual design system, gerador de thumbnail e inteligência editorial com a main e CURRENT. Não abrir novo motor, importar ativos, escolher nicho ou promover novo trabalho. WIP=1, R$0, M2-01B PARTIAL/BLOCKED, M2-01C NOT_RUN.

> **Referência documental complementar (21/12/2026 — áudio e direção criativa):** [Checkpoint de áudio, criação audiovisual e inteligência de produção](video-biblico-pipeline/docs/checkpoints/MVP2-AUDIO-CREATIVE-KNOWLEDGE-2026-12-21.md). CAPTURE-ONLY; consolidação #196 e #197/#198 verificadas MERGED na main `2e8ea35`; preserva CURRENT, escopo, WIP=1, R$0 e bloqueio operacional M2-01B. Próxima auditoria: reconciliar referências com código integrado, sem nova arquitetura. Consultar o checkpoint também na branch documental enquanto a PR não for integrada.


**Estúdio automatizado de produção audiovisual, orientado por inteligência de audiência, rastreabilidade e revisão humana.**

O Biblr mantém execução local-first para mídia e hardware, com GitHub como fonte de verdade para código, documentação, CI e checkpoints. Transforma uma pauta em uma produção audiovisual revisável: pesquisa e evidências, roteiro, storyboard, preparação de mídia, narração, renderização, controle de qualidade e preparação para publicação.

**Decisão do owner (18/12/2026):** o MVP 1 foi encerrado como prova de conceito ilustrada, preservando o checkpoint DSS001. O foco proposto para a entrega principal é o **MVP 2 cinematográfico**, com personagens, diálogo, movimento e continuidade, sujeito à reconciliação do WIP central.

> **Referência documental complementar (20/12/2026):** [Checkpoint de conhecimentos cinematográficos para a próxima auditoria do MVP2](video-biblico-pipeline/docs/checkpoints/MVP2-CINEMATIC-KNOWLEDGE-2026-12-20.md). Captura sanitizada, sem alteração do estado operacional, WIP, escopo ou autorização de ferramentas. Ler também CURRENT e HANDOFF antes de agir. Se a PR estiver aberta, consultar a branch/PR; não presumir merge.

> **Referência complementar (21/12/2026):** [Checkpoint de inteligência editorial competitiva e motion para a próxima auditoria MVP2](video-biblico-pipeline/docs/checkpoints/MVP2-EDITORIAL-INTELLIGENCE-2026-12-21.md) — síntese de 32 ideias e 18 referências no [AVP PR #42](https://github.com/Mayerikson/ai-venture-powerhouse/pull/42), recorte do Biblr e instrução de reconciliar a PR #196 sem duplicação. CAPTURE-ONLY; não altera CURRENT, handoffs, escopo, tema, WIP ou permissões. Verificar o estado real da PR e da main antes de usar.

## Estado do projeto

- **Repositório canônico da aplicação:** [`video-biblico-pipeline/`](video-biblico-pipeline/).
- **MVP 1:** 27 cenas editoriais aprovadas; prova ilustrada assistida pelo owner, com voz e imagens reais reportadas; episódio integral e publicação não concluídos.
- **MVP 2:** prova de movimento de 10–20 segundos, depois curta original de 60–120 segundos com dois personagens e continuidade. O tema comercial depende de evidências de audiência; crítica externa, publicação autorizada e aprendizado integram o aceite. A fundação de seleção e avaliação de temas está especificada em [Editorial Opportunity & Experiment Intelligence 001](video-biblico-pipeline/docs/EDITORIAL-OPPORTUNITY-AND-EXPERIMENT-INTELLIGENCE-001.md), com primeiro contrato puro e testes offline em desenvolvimento; ainda não integrada ao fluxo de produção.
- **Publicação:** não autorizada nesta etapa; revisão humana e direitos continuam obrigatórios.
- **Evidências e limites:** [encerramento MVP 1 e plano MVP 2](video-biblico-pipeline/docs/MVP1-CLOSURE-MVP2-PLAN.md).

O [plano C0–C7](video-biblico-pipeline/docs/MVP-IMPLEMENTATION-PLAN.md) permanece histórico; o [plano MVP 2](video-biblico-pipeline/docs/MVP1-CLOSURE-MVP2-PLAN.md) define a nova sequência proposta.

## Continuidade e execução remota

O fluxo de desenvolvimento é GitHub-first: [modelo operacional](video-biblico-pipeline/docs/REMOTE-FIRST-OPERATING-MODE.md), [checkpoint atual](video-biblico-pipeline/docs/checkpoints/CURRENT.md) e [snapshot operacional DSS001](video-biblico-pipeline/docs/checkpoints/DSS001-operational-checkpoint-2026-12-18.json). Bancos SQLite brutos, segredos e mídias sem direitos verificados não são publicados no repositório público.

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

## Escopo congelado do MVP 1

Não concluir as 27 cenas do DSS001, reabrir auditorias ou gerar mídia adicional. No MVP 2, reutilizar motores editoriais para selecionar a oportunidade, validar motion e fechar um ciclo mínimo de feedback externo e audiência real após autorização. O nicho bíblico é uma linha editorial inicial, não uma limitação; futura integração com ICS não duplica o motor audiovisual. Analytics avançado e integração ICS ficam fora do caminho crítico.

## Licença

A licença do projeto ainda precisa ser definida pelo responsável.

## Execução no portfólio 2027

O Biblr mantém uma faixa de entrega protegida de 7 horas semanais no plano de portfólio. Consulte [Portfolio Execution Commitments 2027](video-biblico-pipeline/docs/PORTFOLIO-EXECUTION-COMMITMENTS-2027.md) e o contrato comum [Portfolio Execution Control](https://github.com/Mayerikson/Portfolio-Intelligence-Agent/blob/main/docs/PORTFOLIO-EXECUTION-CONTROL.md). A decisão de 18/12 substitui a prioridade C0–C7; a mudança de entrega principal depende da reconciliação do quadro central (WIP = 1).

## Pesquisa pós-MVP

- [Estratégia de provedores de imagem](video-biblico-pipeline/docs/IMAGE-PROVIDER-STRATEGY.md): avaliação de Prodia e alternativas, custos, cotas, cache, proveniência e gates. Documento de oportunidade; não autoriza integração.
