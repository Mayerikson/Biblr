# Biblr — Agentic Gap Analysis

**Data da auditoria:** 2026-12-07  
**Base inspecionada:** `main` — commit `161146ff5894ecdd0e0ca7061b3fe2b4ac65b801`  
**Branch desta auditoria:** `audit/agentic-gap-analysis`  
**Escopo:** comparação entre ADR-024, arquitetura/contratos agênticos e implementação disponível em `video-biblico-pipeline/`.  
**Natureza:** auditoria documental e inspeção estática remota. Os testes locais não foram executados nesta sessão.

## 1. Resumo executivo

A base 0.3.0 já possui controles operacionais relevantes: orquestração determinística, gate editorial humano, aprovação editorial vinculada ao hash de roteiro/storyboard, orçamento de execução, eventos correlacionáveis, explicações de artefatos, persistência SQLite, pesquisa local com proveniência e publicação em DRY_RUN por padrão.

Entretanto, a camada de governança transversal descrita no ADR-024 ainda não está implementada integralmente. Em particular, não foi identificado um motor central de políticas que classifique e autorize qualquer ação por risco, nem um contrato/runtime genérico de ferramentas que aplique permissões, limites e aprovação antes de cada efeito externo. A aprovação editorial atual é um controle específico de conteúdo; não equivale a uma autorização genérica para publicar, enviar mensagens, gastar, alterar permissões ou executar outras ações externas.

**Conclusão:** a fundação é reutilizável e há controles reais em código, mas a governança agêntica transversal permanece **PARTIAL**. Esta análise não declara homologação de segurança, produção real ou conformidade integral com ADR-024.

## 2. Critérios de status

Usar os estados definidos no handoff:

- `IMPLEMENTED_AND_TESTED`: implementação e teste correspondente identificados.
- `IMPLEMENTED_NOT_TESTED`: implementação identificada, mas não foi localizado teste suficiente nesta inspeção.
- `PARTIAL`: parte do requisito existe, mas falta cobertura funcional ou transversal.
- `DEMO_ONLY`: comportamento demonstrado apenas em caminho sintético/demo.
- `NOT_IMPLEMENTED`: não foi identificada implementação no escopo inspecionado.
- `UNKNOWN`: evidência insuficiente para concluir.

Os status descrevem somente a evidência localizada. Ausência de referência a um teste nesta matriz não prova que não exista outro teste no repositório.

## 3. Matriz de lacunas

| Requisito | Módulo atual | Evidência localizada | Status real | Lacuna | Próxima ação |
|---|---|---|---|---|---|
| Orquestração determinística e transições controladas por código | `vbp/pipeline.py`, `vbp/state.py` | Pipeline enumera etapas, consulta estado, interrompe em FAIL/BLOCKED e usa hashes/idempotência. `tests/test_pipeline.py::test_e2e_gate_aprovacao_render_e_idempotencia` cobre gate, render e idempotência. | `IMPLEMENTED_AND_TESTED` | Não é ainda um runtime genérico de planos/capacidades agênticas. | Preservar o pipeline como executor determinístico; não delegar estado ao LLM. |
| Gate de aprovação editorial | `vbp/approval.py`, `vbp/pipeline.py` | Aprovação/revisão do roteiro e storyboard; `content_hash` vincula a aprovação aos dois artefatos. Teste `test_alterar_conteudo_invalida_aprovacao`. | `IMPLEMENTED_AND_TESTED` | Escopo limitado à aprovação editorial; não representa autorização por ação externa, destino ou conta. | Manter como gate de conteúdo e criar autorização separada para efeitos externos. |
| Invalidação de aprovação quando o conteúdo muda | `vbp/approval.py` | `is_approved` compara hash persistido com hash atual; teste explícito em `tests/test_pipeline.py`. | `IMPLEMENTED_AND_TESTED` | Hash atual não cobre, por si só, destino, identidade da conta, permissões ou parâmetros de publicação. | Criar payload de autorização que inclua todos os parâmetros críticos da ação. |
| Orçamento de LLM, tokens estimados, custo, retries, cenas e tempo | `vbp/budget.py`, `vbp/pipeline.py` | Reserva antes da chamada, valida limites, verifica tempo antes/depois de cada etapa e bloqueia estouro. | `IMPLEMENTED_AND_TESTED` | Orçamento é principalmente por execução do pipeline; falta política comum para toda ferramenta/agente e efeitos externos. | Reutilizar `Budget`; adicionar limites por ferramenta e por classe de risco sem duplicar orçamento. |
| Observabilidade por execução, eventos e explicações | `vbp/obs.py`, `vbp/contracts.py`, `vbp/state.py` | `run_id`, eventos JSONL, sink SQLite, status de etapas, métricas e `*.explain.json`; contrato `biblr.event.v1`. | `IMPLEMENTED_AND_TESTED` | O contrato de evento não exige ainda ator/autoridade, ação solicitada, decisão de política, aprovação referenciada, destino e hash de autorização. | Evoluir contrato de auditoria com campos de governança e migração versionada. |
| Redação de segredos nos logs | `vbp/obs.py` | Função `redact` e padrões de chaves/valores sensíveis antes da gravação. | `IMPLEMENTED_NOT_TESTED` | Inspeção estática não verificou todos os caminhos de log nem cobertura de testes específica. | Localizar/adicionar testes de redaction para tokens, cookies, credenciais e dados pessoais. |
| Contratos versionados para eventos | `vbp/contracts.py` | Validação de versão, campos obrigatórios, IDs, timestamp, modo, status, tamanho e tipo de dados. | `IMPLEMENTED_AND_TESTED` | Contratos agênticos de plano, handoff, ferramenta e autorização estão documentados, mas não foram identificados como schemas executáveis. | Implementar schemas e validadores somente após fechar o modelo de política. |
| Contratos de agentes/capacidades e ferramentas | `docs/AGENTIC-CONTRACTS.md`; módulos existentes de pipeline/LLM/renderers | Documento declara explicitamente que schemas ainda precisam ser implementados e testados. | `NOT_IMPLEMENTED` | Não há evidência de registro genérico executável com identidade, permissões, allowlist, risco, timeout, custo, idempotência e aprovação. | Implementar registro mínimo tipado de capacidades/ferramentas; começar pelas ferramentas já existentes. |
| Motor central de políticas e permissões | ADR-024; pipeline e gates específicos | ADR-024 define separação entre agente, orquestrador, motor de políticas, executor e autoridade humana. Não foi localizado módulo transversal equivalente na inspeção. | `NOT_IMPLEMENTED` | Regras estão distribuídas em módulos específicos; não há ponto único de enforcement demonstrado. | Criar policy engine determinístico, fail-closed, independente do LLM. |
| Classificação de risco LOW/MEDIUM/HIGH | ADR-024 | Classes e exemplos definidos no ADR; não foi localizado catálogo de políticas executável. | `NOT_IMPLEMENTED` | Sem classificação central, ações novas podem não receber gate correto. | Versionar matriz de risco e mapear cada ferramenta/ação a uma classe. |
| Autorização humana para ações externas de alto risco | `vbp/publish.py`, `vbp/approval.py` | Publicação tem modo DRY_RUN/LIVE e caminho de aprovação editorial; o código LIVE exige aprovação válida, mas a aprovação é do conteúdo. | `PARTIAL` | Não foi comprovada aprovação específica para plataforma/conta/destino/visibilidade/agendamento/hash da operação; não cobre gastos, mensagens ou permissões em geral. | Criar autorização de ação de uso único, vinculada ao payload completo e invalidada quando qualquer parâmetro crítico mudar. |
| Separação DRY_RUN/LIVE e bloqueio de publicação por licença | `vbp/publish.py` | DRY_RUN grava plano; LIVE exige flag explícita e bloqueia pendências de licença. Teste E2E confirma DRY_RUN e privacidade private. | `IMPLEMENTED_AND_TESTED` | O teste encontrado cobre DRY_RUN; não prova integração OAuth/YouTube real, nem autorização granular. | Manter DRY_RUN padrão. Homologar LIVE separadamente em conta de teste e com autorização vinculada à ação. |
| Pausar execução e revogar autorizações | ADR-024, arquitetura agêntica | Requisito documentado; não foi localizado mecanismo transversal de pause/revoke. | `NOT_IMPLEMENTED` | Falta estado de autorização revogável, cancelamento cooperativo e enforcement antes da execução. | Definir estados PENDING/APPROVED/REVOKED/EXPIRED/CONSUMED e checkpoints de interrupção. |
| Não permitir autoaprovação ou elevação de privilégio por agente | ADR-024 | Princípio documentado; aprovação editorial atual recebe identificador/nome do aprovador, mas não há prova de identidade/autorização independente para todos os canais. | `PARTIAL` | A identidade do ator e a separação entre solicitante/aprovador/executor não estão demonstradas como regra transversal. | Exigir principal humano autenticado e impedir que identidade de agente satisfaça o papel de aprovador. |
| Pesquisa local com proveniência e evidência | `vbp/research_workflow.py`, `vbp/research_store.py`, `vbp/research_contracts.py` | Ingestão local limitada, chunking determinístico, SHA-256, persistência SQLite e FTS5; testes em `tests/test_research_workflow.py` e `tests/test_research_store.py`. | `IMPLEMENTED_AND_TESTED` | O workflow inspecionado ingere fontes/evidências; a criação e revisão de claims/citations em fluxo editorial completo ainda requer validação própria. | Integrar evidências ao roteiro com citações por afirmação e revisão de claims não suportadas/conflitantes. |
| Arquivamento de evidências seguro | `vbp/evidence.py` | Allowlist de arquivos, exclusão de segredos/bancos, rejeição de symlinks/junctions e validação de caminhos. | `IMPLEMENTED_NOT_TESTED` | Testes específicos e resistência a condições de corrida/path traversal precisam ser confirmados. | Revisar testes e adicionar casos adversariais para links, junctions, arquivos grandes e caminhos. |
| Preservação do conhecimento fora da conversa | `docs/`, `HANDOFF.md`, ADRs, contratos e schemas existentes | Há documentação versionada e handoffs operacionais. | `PARTIAL` | Parte da arquitetura agêntica e dos contratos permanece proposta; divergências e ownership precisam de governança contínua. | Manter ADRs, runbooks, changelog, contratos e decisões atualizados junto ao código. |
| Portabilidade entre provedores LLM | `vbp/llm.py` | Abstração `Provider`, `OpenAICompat`, `Gemini`, `FakeProvider` e cadeia configurável. | `PARTIAL` | Adaptadores existem, mas equivalência comportamental, fallback real, limites e regressão entre provedores não foram homologados nesta auditoria. | Criar suíte de contrato por provedor e benchmark editorial/factual antes de troca em produção. |
| Tratamento de conteúdo externo como dado não confiável | Ingestion, prompts e componentes de pesquisa | A ingestão local não executa código e limita raiz/tamanho; documentos de arquitetura estabelecem a regra. | `PARTIAL` | Não foi comprovada política uniforme de prompt-injection em todas as futuras ferramentas de busca, navegador e conectores. | Marcar conteúdo recuperado como dado, isolar instruções e testar ataques de prompt injection nos fluxos que consomem fontes externas. |
| Isolamento de ferramentas, filesystem, rede e processos | `vbp/evidence.py`, `vbp/research_workflow.py`, ferramentas existentes | Há restrições locais em fluxos específicos; não foi identificado sandbox geral de execução de ferramentas. | `PARTIAL` | Falta boundary de execução por ferramenta/capacidade. | Definir permissões por diretório/rede/processo e executar somente operações registradas. |
| Circuit breakers e proteção transversal contra loops | `vbp/budget.py`, `vbp/pipeline.py` | Limites de chamadas, retries e tempo reduzem loops no pipeline. | `PARTIAL` | Não há evidência de circuit breaker por ferramenta/provedor ou de limites globais para runtime agêntico futuro. | Reutilizar limites existentes e acrescentar contadores/limites por ferramenta e falhas consecutivas. |
| Auditoria independente e homologação real | `HANDOFF.md`, testes e registros de QA | Handoff histórico registra `independent: false`; integração externa real e publicação foram NOT_RUN em verificações anteriores. | `NOT_IMPLEMENTED` | A inspeção atual não executou testes locais nem revisão independente; a demo sintética não é piloto editorial real. | Executar suíte atual, testes adversariais, QA de episódio real e revisão independente antes de release. |

## 4. Achados críticos e interpretação

### 4.1 Aprovação editorial não é autorização de ação

`vbp/approval.py` protege roteiro e storyboard contra alteração após revisão. Esse é um controle válido e deve ser preservado. Porém, a autorização para uma ação externa precisa identificar, no mínimo:

- principal humano aprovador e mecanismo de autenticação;
- ação exata e ferramenta executora;
- conta/plataforma e destino;
- payload e parâmetros críticos;
- hash dos artefatos relevantes;
- escopo, validade e uso único;
- instante da decisão e motivo;
- estado de revogação/consumo.

Qualquer alteração material deve invalidar a autorização. O executor deve verificar a autorização imediatamente antes do efeito externo.

### 4.2 O LLM não pode decidir se uma política será ignorada

O ADR-024 exige que o modelo proponha resultados, enquanto código determinístico aplica permissões e limites. Falha de política deve resultar em bloqueio, não em uma nova consulta ao modelo para decidir se o bloqueio pode ser ignorado.

### 4.3 Não construir um enxame de agentes agora

A decisão de arquitetura existente é começar com um orquestrador determinístico e capacidades especializadas com contratos explícitos. O gap analysis não recomenda framework multiagente nem infraestrutura distribuída neste estágio.

### 4.4 Publicação real permanece fora da validação desta auditoria

O código contém caminho LIVE para YouTube, mas a evidência de teste localizada confirma DRY_RUN. Não afirmar que OAuth, upload real, agendamento, privacidade ou fluxo completo de publicação foram homologados.

## 5. Sequência recomendada de implementação

### Fase 0 — Fechar baseline (pré-condição)

1. Atualizar a cópia local a partir da branch revisada.
2. Executar a suíte completa e registrar commit, ambiente e resultado.
3. Executar `renderers` e `demo`.
4. Conferir `git status`, `git diff --check` e documentação.
5. Não usar o resultado histórico do HANDOFF como prova de que o snapshot atual passou.

**Gate:** baseline reproduzível; falhas e itens NOT_RUN explicitados.

### Fase 1 — Policy core e contratos (PR subsequente)

1. Definir enums e schema versionado para risco, permissão, ação, aprovação e decisão de política.
2. Criar catálogo de ferramentas/capacidades com allowlist, input/output schema, timeout, retry, idempotência, custo e permissões.
3. Criar policy engine determinístico com comportamento fail-closed.
4. Definir principal/ator e separação entre solicitante, aprovador e executor.
5. Adicionar testes unitários e negativos: ferramenta desconhecida, permissão ausente, risco desconhecido, orçamento excedido, tentativa de autoaprovação e alteração de política pelo agente.

**Gate:** nenhum efeito externo pode ser disparado sem passar pelo policy engine.

### Fase 2 — Autorização vinculada à ação

1. Implementar autorização humana de uso único.
2. Vincular aprovação a ação, conta, destino, payload, parâmetros e hashes.
3. Implementar expiração, revogação, consumo e invalidação por mudança.
4. Verificar autorização no executor imediatamente antes da execução.
5. Registrar aprovações, rejeições, cancelamentos, overrides e bloqueios.

**Gate:** testes provam que mudança de destino, conteúdo, conta ou parâmetro invalida a autorização.

### Fase 3 — Enforcement nas integrações existentes

1. Integrar policy engine ao caminho LIVE de publicação.
2. Manter DRY_RUN como padrão e sem efeitos externos.
3. Mapear TTS, conectores e ferramentas futuras por risco/permissão.
4. Implementar pause/checkpoint e circuit breakers.
5. Testar falhas de rede, retries, duplicação e recuperação.

**Gate:** integração real em ambiente de teste, com autorização específica, sem publicação pública acidental.

### Fase 4 — Preservação e portabilidade

1. Versionar contratos, políticas, runbooks e decisões.
2. Testar exportação/restauração de estado e artefatos.
3. Rodar suíte de contrato e avaliação editorial por provedor.
4. Documentar fallback e operação degradada.
5. Realizar revisão técnica independente.

**Gate:** operador consegue compreender, recuperar e substituir componentes sem depender do contexto conversacional original.

## 6. Escopo recomendado para a próxima PR

**Título sugerido:** `feat(governance): add deterministic policy core and tool contracts`

Escopo mínimo:
- contratos tipados/versionados de ação, ferramenta, risco e decisão;
- policy engine puro e determinístico;
- catálogo/registry inicial para capacidades já existentes;
- integração de enforcement em um ponto controlado, sem habilitar novas ações LIVE;
- testes negativos e de regressão;
- atualização de ADR/HANDOFF/CHANGELOG.

Fora do escopo:
- enxame de agentes;
- publicação automática em novas plataformas;
- integração comercial/afiliados;
- migração ampla de arquitetura;
- mudança de comportamento editorial não relacionada à governança.

## 7. Limitações desta auditoria

- Inspeção feita por leitura remota dos arquivos na branch `main`; nenhum checkout local foi executado nesta sessão.
- A suíte de testes, `doctor`, `renderers` e `demo` não foram executados nesta sessão.
- Não houve teste dinâmico de segurança, revisão independente, teste de OAuth ou publicação externa.
- Os nomes de testes citados são os localizados nos arquivos inspecionados; não representam inventário completo da suíte.
- O documento classifica evidência encontrada, não certifica segurança ou prontidão para produção.

## 8. Fontes internas consultadas

- `docs/ADR-024-HUMAN-GOVERNABILITY.md`
- `docs/AGENTIC-ARCHITECTURE.md`
- `docs/AGENTIC-DECISIONS.md`
- `docs/AGENTIC-CONTRACTS.md`
- `HANDOFF.md`
- `vbp/pipeline.py`
- `vbp/approval.py`
- `vbp/budget.py`
- `vbp/obs.py`
- `vbp/contracts.py`
- `vbp/llm.py`
- `vbp/publish.py`
- `vbp/compliance.py`
- `vbp/evidence.py`
- `vbp/research_workflow.py`
- `vbp/research_store.py`
- `tests/test_pipeline.py`
- `tests/test_research_workflow.py`
- `tests/test_research_store.py`
