# Biblr — Auditoria Agentic Pós-PR #39

**Data:** 2026-12-07  
**Base:** `main` após merge da PR #39 — commit local reportado pelo owner: `d922d05178e5ce673650b8f0622a5a6b3800596b`  
**Branch:** `audit/agentic-gap-analysis-post-pr39`  
**Tipo:** auditoria documental e inspeção estática de código; a suíte completa foi executada pelo owner no Windows e reportada como aprovada.  
**Limite:** esta auditoria não é homologação de segurança, nem teste de OAuth/upload real no YouTube, nem certificação de produção.

## 1. Resumo executivo

A PR #39 incorporou um primeiro Policy Core determinístico e conectou sua avaliação ao caminho LIVE de publicação no YouTube. A base agora tem uma barreira explícita de allowlist/permissões e exige uma referência de aprovação humana válida para a ferramenta `youtube.publish`.

Isso é um avanço concreto, mas ainda não equivale à governança agêntica transversal descrita no ADR-024 e na arquitetura agêntica. O código atual avalia uma ação em um ponto específico do pipeline; ainda não existe um runtime genérico de ferramentas que imponha contratos, identidade, limites, autorização vinculada ao payload completo, revogação e auditoria uniforme para todas as capacidades.

**Conclusão atual:** governança de publicação YouTube parcialmente implementada; governança agentic transversal ainda **PARTIAL**. Não iniciar enxame de agentes nem ampliar efeitos externos antes de fechar as lacunas P0/P1 abaixo.

## 2. Evidências verificadas após a PR #39

| Área | Evidência em `main` | Estado |
|---|---|---|
| Policy Core | `vbp/policy.py`: `RiskClass`, `DecisionStatus`, `ToolSpec`, `ActionRequest`, `ToolRegistry`, `PolicyEngine` | Implementado |
| Fail-closed | Ferramenta desconhecida/desabilitada e permissão não concedida retornam DENY; efeito externo sem aprovação retorna REQUIRE_APPROVAL | Implementado e testado |
| Registro explícito | `Pipeline.__init__` registra `youtube.publish` como `EXTERNAL_SIDE_EFFECT` e exige aprovação | Implementado para uma ferramenta |
| Enforcement LIVE | `stage_publish` avalia a política antes de chamar `publish.publish(... live=True ...)` | Implementado no caminho inspecionado |
| Aprovação persistida | O pipeline recupera a última aprovação, verifica decisão e compara `content_hash` atual | Implementado parcialmente |
| Evento de política | `policy_decision` registra status, ferramenta, classe de risco, decisão, motivo e approval_id | Implementado parcialmente |
| Testes | `tests/test_policy.py` e `tests/test_policy_integration.py` cobrem decisões e bloqueio/autorização no limite LIVE | Implementado e testado |
| Testes locais | Owner reportou `pytest -q` integral aprovado após sincronizar `main` em `d922d05` | Evidência reportada pelo owner |

## 3. Lacunas remanescentes

### P0 — Fechar antes de habilitar novas ações externas

| Requisito | Situação observada | Risco / trabalho necessário |
|---|---|---|
| Autorização vinculada à ação exata | `ActionRequest` recebe `human_approval_id` e booleano `approval_valid`; não carrega digest do payload, conta, destino, visibilidade, agendamento, metadados ou hash dos arquivos de mídia | Uma aprovação editorial válida não prova, por si só, que todos os parâmetros da operação externa foram aprovados. Criar um objeto de autorização de ação com escopo completo e digest canônico |
| Validação independente da aprovação | O PolicyEngine confia no booleano `approval_valid` fornecido pelo chamador | Mover a validação para um serviço/porta confiável de autorização, que carregue e valide o registro persistido; não aceitar booleano como prova suficiente |
| Identidade e separação de papéis | A integração atual usa o registro de aprovação editorial; a evidência inspecionada não demonstra principal humano autenticado nem separação solicitante/aprovador/executor | Definir principal autenticado, ator, papel e trilha de auditoria; impedir autoaprovação por agente |
| Consumo único, expiração e revogação | Não identificados no Policy Core atual | Implementar estados PENDING/APPROVED/REVOKED/EXPIRED/CONSUMED, validade e consumo atômico antes do efeito |
| Enforcement no executor | A verificação está em `Pipeline.stage_publish`; `publish.publish` continua sendo função executora que recebe `live` | Criar fronteira única de execução que exija decisão/autorização validada imediatamente antes do efeito externo, sem caminhos alternativos que contornem a política |

### P1 — Necessário para governança transversal

| Requisito | Situação observada | Próximo trabalho |
|---|---|---|
| Registry completo de ferramentas | Registro atual contém somente `youtube.publish` no construtor do Pipeline | Inventariar LLM, TTS, renderer, filesystem, pesquisa e conectores; registrar cada capacidade com contrato e permissões mínimas |
| Limites por ferramenta | `ToolSpec.max_calls_per_run` existe, mas não há contador/enforcement correspondente no PolicyEngine/trecho de integração inspecionado | Implementar quota por execução e ferramenta, persistência e testes de limite |
| Contratos de entrada/saída | `AGENTIC-CONTRACTS.md` ainda declara schemas propostos/pendentes | Transformar os contratos necessários em schemas executáveis e validadores versionados, começando por ToolSpec/ActionRequest/Authorization |
| Timeout, retry, idempotência e custo de ferramenta | O ToolSpec atual não declara esses campos; Budget cobre principalmente chamadas/custo de LLM, tentativas por etapa, cenas e tempo total | Definir política de execução por ferramenta, limites, retry seguro, custo e idempotência; não duplicar o Budget existente |
| Pause/cancelamento | Não foi identificado mecanismo transversal de pause/revoke de autorizações e cancelamento cooperativo | Definir checkpoints e cancelamento antes de cada efeito externo |
| Observabilidade de governança | Evento atual registra decisão e approval_id, mas não ator autenticado, versão da política, digest da ação, destino ou parâmetros críticos | Evoluir evento versionado e redigido, com correlação e dados suficientes para reconstrução |
| Proteção contra prompt injection | A arquitetura exige tratar fontes externas como dados não confiáveis; a auditoria anterior classificou a cobertura como parcial | Criar testes adversariais por fluxo de ingestão/pesquisa e garantir isolamento de instruções recuperadas |
| Isolamento de ferramentas | Há controles locais em alguns módulos, mas não sandbox/execução genérica por capacidade | Restringir filesystem, rede e processos por ferramenta; proibir execução de comandos livres produzidos por LLM |
| Circuit breaker global | Budget e limites do pipeline ajudam; não equivalem a circuit breaker por ferramenta/ação | Definir limites de falhas consecutivas, backoff e interrupção sem retry cego |

### P2 — Antes de escala comercial e multiplataforma

- Suíte de contrato e benchmark por provedor LLM; portabilidade não significa equivalência de qualidade.
- Exportação/restauração testada de estado, evidências, aprovações, manifestos e artefatos.
- QA editorial, factual/evidencial, visual, cinematográfico e técnico com status independentes.
- Homologação real isolada por integração/plataforma, com reconciliação de efeitos externos ambíguos.
- Métricas de produção, retenção, custos unitários e qualidade antes de otimização comercial.
- Camada de distribuição separada do núcleo audiovisual, conforme ADR-023.
- Afiliados e cross-sell como módulo posterior e separado da lógica editorial, conforme ADR-009; disclosure e rastreabilidade obrigatórios.

## 4. Arquitetura atual versus arquitetura-alvo

A arquitetura documentada permanece correta como direção: orquestrador determinístico, capacidades especializadas, políticas/gates, ferramentas registradas, estado/evidências e autoridade humana. O ADR-024 define quatro pilares: Human Authority, Agent Governance, Knowledge Preservation e Decision Auditability.

O Policy Core atual é o primeiro enforcement real dessa arquitetura, mas não cria sozinho:
- um agente planejador genérico;
- handoffs validados entre capacidades;
- um executor genérico de ferramentas;
- autorização humana completa para cada efeito externo;
- memória semântica/compartilhada entre agentes;
- um sistema de distribuição multiplataforma.

**Decisão preservada:** skills/capacidades antes de enxames. Não adotar LangGraph, CrewAI, AutoGen ou runtime distribuído sem evidência de que o pipeline determinístico atual não atende ao caso.

## 5. Sequência recomendada

### Fase A — Autorização de ação robusta (próxima entrega técnica)

1. Definir `ActionAuthorization` versionada e persistida.
2. Vincular autorização a principal humano autenticado, ferramenta, conta/plataforma, destino, payload canônico, parâmetros, hashes de roteiro/storyboard/mídia e janela de validade.
3. Implementar estados, revogação e consumo único atômico.
4. Fazer o executor validar a autorização imediatamente antes do efeito externo.
5. Testar alteração de qualquer parâmetro, expiração, revogação, replay, duplicidade, falha entre upload e confirmação e tentativa de autoaprovação.

**Gate:** nenhuma ação externa LIVE é executada sem autorização humana válida, específica, não expirada, não revogada e não consumida.

### Fase B — Registry e runtime mínimo

1. Ampliar o registry para capacidades existentes, sem criar agentes novos.
2. Validar schemas de entrada/saída.
3. Aplicar permissões, limites de chamadas, timeout, custo, retry e idempotência.
4. Adicionar pause/cancelamento e circuit breakers.
5. Registrar eventos de auditoria versionados.

**Gate:** cada ferramenta invocável é registrada, validada, limitada e auditável.

### Fase C — Qualidade e preservação de conhecimento

1. Fechar contratos de pesquisa/evidência/claim/citation no fluxo editorial.
2. QA multidimensional com evidências por dimensão.
3. Exportação/restauração e runbooks testados.
4. Benchmark por provedor e revisão técnica independente.

**Gate:** uma pessoa consegue compreender, operar, auditar, recuperar e substituir componentes sem depender do histórico de conversa ou do provedor original.

### Fase D — Produção e distribuição comercial

1. Homologar episódio editorial real ponta a ponta em DRY_RUN.
2. Medir qualidade, tempo, custo e retrabalho por episódio.
3. Só então homologar uma integração externa em ambiente controlado.
4. Manter distribuição separada do núcleo Biblr e monetização/afiliados fora do pipeline editorial.

**Gate:** evidência real de produção e unit economics antes de escalar frequência, plataformas ou despesas.

## 6. Escopo recomendado para a próxima PR

**Título sugerido:** `feat(governance): bind human authorization to external action payload`

Escopo:
- contrato versionado `ActionAuthorization`;
- persistência e ciclo de vida da autorização;
- digest canônico da ação;
- validação por principal/ator;
- consumo único/revogação/expiração;
- integração no limite LIVE do YouTube;
- testes negativos e de replay;
- evento de auditoria com versão da política e digest.

Fora de escopo:
- novos agentes;
- novos conectores/plataformas;
- publicação pública automática;
- afiliados/checkout;
- framework multiagente;
- refatoração ampla do pipeline.

## 7. Restrições operacionais

- Não alterar `main` diretamente; trabalhar em branch e PR.
- Não apagar os artefatos locais não rastreados/backups sem inventário e decisão explícita.
- Manter `DRY_RUN` como padrão.
- Não declarar OAuth, upload real, publicação, distribuição ou monetização homologados sem evidência específica.
- Testar no Windows do owner: testes focados, suíte completa e `git diff --check`.
- Merge somente com CI verde, revisão do diff e confirmação do owner.

## 8. Fontes internas

- `docs/ADR-023-DISTRIBUTION-BOUNDARY.md`
- `docs/ADR-024-HUMAN-GOVERNABILITY.md`
- `docs/AGENTIC-ARCHITECTURE.md`
- `docs/AGENTIC-DECISIONS.md`
- `docs/AGENTIC-CONTRACTS.md`
- `HANDOFF.md`
- `vbp/policy.py`
- `vbp/pipeline.py`
- `vbp/approval.py`
- `vbp/publish.py`
- `vbp/budget.py`
- `vbp/obs.py`
- `tests/test_policy.py`
- `tests/test_policy_integration.py`

## 9. Limitações

- A leitura foi feita remotamente sobre os arquivos de `main`; não houve execução de código nesta sessão.
- A aprovação dos testes da suíte completa foi reportada pelo owner após o merge da PR #39.
- Os testes de integração do Policy Core usam mocks para o publicador; não são upload real no YouTube.
- Não foi feita revisão independente de segurança nem homologação de produção.
- A inspeção estática não substitui inventário dinâmico de todos os pontos que podem invocar ferramentas/efeitos externos.
