# ADR-026 — Núcleo compartilhado e perfis editoriais isolados

- **Status:** ACEITA para a direção arquitetural; ativação dos perfis futuros permanece bloqueada.
- **Data:** 2026-12-16.
- **Aprovador:** owner, por autorização explícita para concluir o MVP bíblico, integrar pesquisa/evidências/roteiro e preparar expansão multi-editorial.
- **Escopo:** Research Store, Knowledge Builder, roteiro documental e regras editoriais.
- **Não altera:** ADRs de produto/canal, contratos de voz, distribuição, Biblr Kids ou integração Biblr–ICS.

## Contexto

O primeiro produto validado pelo Biblr é um documentário bíblico. A plataforma, porém, não deve ficar limitada à Bíblia. Futuras linhas podem abordar história, ciência, cultura, biografias e tecnologia.

Uma simples troca de prompt não é isolamento suficiente: fontes, afirmações, avaliações e recuperação de evidências de domínios diferentes não podem ser misturadas implicitamente.

## Opções consideradas

1. **Fork por domínio:** manter uma cópia do pipeline para cada nicho. Rejeitada por duplicar manutenção, testes, renderização e governança.
2. **Banco global sem namespace:** compartilhar fontes e claims e confiar apenas no prompt para separar temas. Rejeitada por permitir contaminação entre domínios.
3. **Núcleo compartilhado + perfil editorial versionado + namespace persistente:** escolhida.

## Decisão

### 1. Núcleo compartilhado

O Biblr Core mantém os componentes transversais:

- planejamento e execução de pesquisa;
- ingestão, fragmentação e armazenamento de fontes/evidências;
- Knowledge Builder e avaliações de suporte;
- roteiro segmentado e rastreabilidade;
- storyboard, geração de mídia, voz, renderização, QA e empacotamento.

### 2. Perfis editoriais

Cada perfil declara, em contrato versionado:

- identidade e domínio;
- idioma e público;
- prioridades de fontes;
- distinções epistemológicas obrigatórias;
- orientação de pesquisa;
- princípios editoriais;
- regras visuais;
- funções de revisão humana.

O perfil não executa código e não pode conceder permissões de ferramentas.

### 3. Isolamento de pesquisa

Cada fonte recebe um `editorial_profile_id` imutável. A tabela `research_source_scopes` mantém o vínculo persistente. A busca FTS pode filtrar por perfil. O Knowledge Builder rejeita lotes que misturem fontes de perfis diferentes e inclui as distinções do perfil no prompt.

Fontes antigas, sem perfil, são migradas conservadoramente para `biblr-biblical`, pois o pipeline existente era bíblico. Uma fonte existente não pode mudar de perfil por atualização implícita; deve ser reingerida com identidade própria.

### 4. Pesquisa web e proveniência

A primeira implementação usa um adaptador HTML sem chave paga, substituível por outros provedores. Consultas são planejadas pelo LLM, mas resultados e páginas são dados não confiáveis.

A captura:
- aceita somente HTTP(S) público;
- bloqueia loopback, redes privadas e endereços reservados;
- valida redirecionamentos;
- limita consultas, resultados, tamanho e tipos de conteúdo;
- não executa scripts nem trata texto capturado como instrução.

Toda fonte web entra como `UNVERIFIED`. Encontrar uma página não equivale a verificar sua autoridade, independência ou precisão.

### 5. Roteiro fundamentado

Quando `research.require_evidence=true`, o roteiro documental:

- consulta apenas o namespace do perfil selecionado;
- recebe afirmações com avaliação `DIRECT`;
- exclui afirmações com avaliação contraditória;
- exige claim IDs e referências por seção;
- grava um manifesto determinístico de claims, evidências e fontes;
- preserva o estado `PENDING_HUMAN` e exige a aprovação humana existente antes da produção de mídia.

O contexto de pesquisa e seu hash integram o hash de entrada do roteiro. Mudanças nas evidências invalidam o checkpoint de roteiro.



## Atualização — revisão humana de fontes (2026-12-17)

- Adicionado ledger append-only `research_source_reviews`, separado da avaliação automática de suporte textual.
- Cada decisão humana (`VERIFIED`, `REJECTED`, `REVIEW_REQUIRED`, `INACCESSIBLE`) registra revisor, justificativa, timestamp, perfil e hash do conteúdo da fonte.
- A revisão não altera o registro de ingestão nem promove automaticamente `verification_status`; a proveniência original permanece preservada.
- O contexto e o manifesto do roteiro passam a expor `source_review_gate` e a decisão de revisão por fonte. Fontes cuja decisão humana mais recente seja `REJECTED` deixam de fornecer claims ao roteiro.
- Ausência de revisão mantém o gate em `PENDING`; avaliações `DIRECT` continuam significando apenas suporte textual, não autoridade da fonte.
- Cobertura automatizada adicionada para decisões, histórico append-only, rejeição de fontes e manifesto de rastreabilidade. Homologação depende da CI do novo HEAD.

## Estado inicial dos perfis

| Perfil | Estado | Uso |
|---|---|---|
| `biblr-biblical` | active | MVP DSS001 e domínio inicial |
| `biblr-history` | draft | Modelo futuro; ingestão operacional bloqueada |
| `biblr-science` | draft | Modelo futuro; ingestão operacional bloqueada |

Perfis futuros não serão ativados apenas por existirem como arquivos. Exigem revisão de fontes, critérios epistemológicos, visual, revisão especializada e testes próprios.

## Consequências e trade-offs

**Benefícios**
- Um único motor de produção e manutenção.
- Isolamento persistente na recuperação e no Knowledge Builder.
- Roteiros rastreáveis até evidências e fontes.
- Novos domínios podem ser adicionados por perfil, sem fork do pipeline.

**Custos**
- Migração do Research Store.
- Maior exigência de qualidade e revisão editorial.
- A pesquisa web inicial depende de um adaptador HTML que pode mudar; a interface de provedor permite substituição.
- O comando research run orquestra planejamento, descoberta, ingestão, extração e avaliação em uma operação limitada. O estágio ROTEIRO também pode disparar esse fluxo quando research.auto_run, research.allow_network e research.allow_llm estiverem explicitamente ativos. Todos são false por padrão; uma tentativa é persistida para impedir repetição automática e gasto recorrente.

## Critérios de conclusão desta ADR

- [x] Contrato versionado de perfil.
- [x] Perfil bíblico ativo e modelos History/Science em draft.
- [x] Namespace persistente por fonte.
- [x] Busca filtrada por perfil.
- [x] Bloqueio de lotes de evidências de perfis mistos.
- [x] Contexto de roteiro limitado ao perfil.
- [x] Manifesto de rastreabilidade.
- [x] CI verde na PR de implementação (608 testes PASS no HEAD 7252644).
- [ ] Homologação do fluxo DSS001 com corpus real.
- [ ] Ativação de qualquer perfil não bíblico.

## Referências

- `vbp/editorial_profiles.py`
- `vbp/research_store.py`
- `vbp/research_discovery.py`
- `vbp/research_script.py`
- `docs/RESEARCH-INTELLIGENCE-V1.md`
