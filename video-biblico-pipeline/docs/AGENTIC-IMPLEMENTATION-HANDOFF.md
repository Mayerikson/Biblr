# Handoff de Implementação — Biblr Agêntico

**Versão:** 1.0
**Público:** próxima sessão de IA, operador e contribuidores
**Status:** pronto para iniciar auditoria; não é prova de implementação.

## 1. Contexto do projeto

Biblr é um pipeline local-first para produção audiovisual educativa com IA, revisão humana, orçamento e observabilidade. A base 0.3.0 já contém módulos para pipeline, LLM, aprovação, estado, evidências, conformidade, orçamento, observabilidade, assets, voz, renderers e publicação.

Direção de produto aprovada:
- autonomia supervisionada;
- mercado multiplataforma;
- vídeo longo e Shorts;
- equipe: proprietário + IA;
- capacidade disponível: cerca de 10 horas por semana;
- MVP o mais rápido possível, sem contratar desenvolvedores.

## 2. Estado conhecido — não extrapolar

Com base nos registros de trabalho anteriores:
- branch `main` foi atualizada a partir de `origin/main`;
- uma branch de documentação `docs/biblr-agentic-architecture` foi criada;
- a base 0.3.0 teve 75 testes reportados como aprovados localmente;
- o renderer FFmpeg foi detectado e selecionado;
- a demo percorreu o gate humano e concluiu a segunda execução;
- a publicação permaneceu em DRY_RUN;
- o piloto Rute 1 foi explicitamente marcado como `NOT_RUN`.

Esses resultados são históricos. A próxima sessão deve reexecutar testes na cópia atual antes de declarar que continuam passando.

## 3. Documentos de referência

Ler nesta ordem:
1. `README.md` da raiz;
2. `BIBLR_AI_HANDOFF.md`;
3. `video-biblico-pipeline/README.md`;
4. `video-biblico-pipeline/HANDOFF.md`;
5. `video-biblico-pipeline/docs/ROADMAP-MVP.md`;
6. `video-biblico-pipeline/docs/AGENTIC-ARCHITECTURE.md`;
7. `video-biblico-pipeline/docs/ROADMAP-MVP-AGENTIC-REVISION.md`;
8. `video-biblico-pipeline/docs/AGENTIC-CONTRACTS.md`;
9. `video-biblico-pipeline/docs/AGENTIC-DECISIONS.md`.

Se houver divergência entre documentação e código, inspecionar o código e os testes e registrar a divergência. Não inventar status.

## 4. Regras de colaboração com IA

- Não pedir ao usuário para repetir contexto que já está neste handoff ou nos arquivos do repositório.
- Não afirmar que uma capacidade existe apenas porque está no roadmap.
- Não reescrever grandes módulos sem auditoria e plano incremental.
- Preferir comandos Windows CMD.
- Preservar a estrutura e os arquivos de trabalho locais.
- Não apagar workspace, mídia, banco de dados, `.env` ou configurações locais.
- Não fazer `git reset --hard`, `git clean -fd`, force push ou alteração destrutiva sem autorização específica.
- Não publicar em redes sociais nem realizar ações externas.
- Não expor credenciais; `.env` e arquivos privados nunca devem ser adicionados ao Git.
- Sempre mostrar comandos separados, um por linha, sem concatenar comandos CMD.
- Antes de cada commit, executar testes relevantes e `git diff --check`.
- Não confundir demo com piloto real.

## 5. Próxima tarefa obrigatória — Semana 1

Fazer auditoria de código e testes, sem iniciar refatoração ampla.

### 5.1 Preparar ambiente

Na raiz do repositório:

```bat
git status --short
git branch --show-current
git log -1 --oneline
git fetch origin
git status -sb
```

Não trocar de branch se houver alterações locais não compreendidas.

### 5.2 Executar testes

Na pasta `video-biblico-pipeline`:

```bat
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\vbp.py renderers
.venv\Scripts\python.exe scripts\vbp.py demo
```

Se `.venv` não existir, verificar o guia de instalação e usar `uv`; não instalar dependências globalmente.

### 5.3 Inspecionar módulos

Revisar:
- `vbp/pipeline.py`;
- `vbp/state.py`;
- `vbp/contracts.py`;
- `vbp/approval.py`;
- `vbp/llm.py`;
- `vbp/evidence.py`;
- `vbp/compliance.py`;
- `vbp/budget.py`;
- `vbp/obs.py`;
- `vbp/assets.py`;
- `vbp/asset_registry.py`;
- `vbp/voices.py`;
- `vbp/renderers/`;
- `vbp/publish.py`.

### 5.4 Produzir matriz de auditoria

Criar `docs/AGENTIC-GAP-ANALYSIS.md` com colunas:

| Requisito | Módulo atual | Evidência/teste | Status real | Lacuna | Próxima ação |
|---|---|---|---|---|---|

Status permitidos:
- `IMPLEMENTED_AND_TESTED`;
- `IMPLEMENTED_NOT_TESTED`;
- `PARTIAL`;
- `DEMO_ONLY`;
- `NOT_IMPLEMENTED`;
- `UNKNOWN`.

Cada status deve apontar para arquivo, função ou teste. Não classificar como implementado sem evidência.

## 6. Sequência de implementação após a auditoria

1. Corrigir bloqueios encontrados nos testes.
2. Formalizar contratos de episódio, plano, ferramenta, handoff e aprovação.
3. Implementar/ajustar transições determinísticas e checkpoints.
4. Integrar capacidades existentes ao orquestrador com allowlist.
5. Garantir limites de passos, tentativas, timeouts e orçamento.
6. Fechar fluxo de vídeo longo.
7. Derivar três Shorts com edição própria.
8. Criar perfis de exportação por plataforma.
9. Completar QA e retomada.
10. Só então avaliar analytics e afiliados.

## 7. Critério para encerrar a auditoria

A auditoria está concluída quando:
- os testes foram executados e o resultado registrado;
- cada módulo relevante foi inspecionado;
- a matriz de lacunas está preenchida;
- riscos e dependências estão priorizados;
- existe uma única próxima tarefa pequena e verificável;
- nenhuma implementação nova foi iniciada sem evidência da necessidade.

## 8. Prompt de início para nova sessão

> Estamos continuando o Biblr. Leia primeiro `BIBLR_AI_HANDOFF.md`, `video-biblico-pipeline/HANDOFF.md`, `docs/ROADMAP-MVP.md` e os cinco documentos `AGENTIC-*` listados neste handoff. Nosso direcionamento aprovado é autonomia supervisionada e produto multiplataforma, com vídeo longo e Shorts. Temos aproximadamente 10 horas semanais e somos apenas eu e IA. Não assuma que itens do roadmap já estão implementados. Comece pela tarefa da Semana 1: audite código e testes, produza a matriz `AGENTIC-GAP-ANALYSIS.md` e recomende a próxima alteração mínima. Preserve o trabalho local, não execute ações destrutivas e não publique nada externamente.
