# Contratos da Camada Agêntica — Biblr

**Versão:** 1.0
**Status:** especificação proposta; schemas ainda precisam ser implementados e testados.

## 1. Regras gerais

- Todo contrato tem `schema_version`.
- IDs são estáveis e não dependem do nome do arquivo.
- Datas devem ser ISO 8601 com timezone.
- Caminhos de artefatos são relativos ao workspace do episódio sempre que possível.
- Saídas de LLM são dados não confiáveis até passar por validação.
- Um handoff contém somente o necessário ao próximo componente; não transporta toda a conversa.
- Segredos nunca aparecem nos contratos, prompts, logs ou artefatos.

## 2. Contrato de episódio

Campos mínimos:

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---:|---|
| `schema_version` | string | sim | Versão do contrato |
| `episode_id` | string | sim | Identificador estável |
| `created_at` | datetime | sim | Criação |
| `goal` | string | sim | Resultado pretendido |
| `topic` | string | sim | Tema |
| `audience_profile` | string | sim | Público pretendido |
| `editorial_profile` | string | sim | Regras editoriais/doutrinárias |
| `platform_targets` | array | sim | Plataformas de destino |
| `content_plan` | object | sim | Longo e derivados |
| `constraints` | object | sim | Limites editoriais/técnicos |
| `budget` | object | sim | Limites e consumo |
| `status` | enum | sim | Estado atual |
| `approvals` | array | sim | Histórico de decisões |

Exemplo ilustrativo:

```json
{
  "schema_version": "1.0",
  "episode_id": "EP-2026-0001",
  "created_at": "2026-12-02T10:00:00-03:00",
  "goal": "Produzir um episódio educativo e seus derivados",
  "topic": "Tema definido pelo operador",
  "audience_profile": "evangelico",
  "editorial_profile": "cristao-evangelico-v1",
  "platform_targets": ["youtube", "youtube_shorts", "tiktok", "instagram_reels", "facebook_reels"],
  "content_plan": {
    "long_form": true,
    "shorts_target": 3,
    "aspect_ratios": ["16:9", "9:16"]
  },
  "constraints": {
    "human_approval_required": true,
    "external_publishing_allowed": false
  },
  "budget": {
    "currency": "BRL",
    "max_episode_cost": null
  },
  "status": "CREATED",
  "approvals": []
}
```

`null` em orçamento significa que o operador ainda precisa configurar um limite; não autoriza gasto ilimitado.

## 3. Contrato de plano

O modelo pode propor um plano, mas o orquestrador valida e controla a execução.

Campos:
- `plan_id`;
- `episode_id`;
- `goal`;
- `steps[]`;
- `expected_outputs[]`;
- `estimated_cost`;
- `risk_level`;
- `requires_approval`;
- `stop_conditions`.

Cada etapa contém:
- `step_id`;
- `capability_id`;
- `input_ref`;
- `output_contract`;
- `tool_allowlist`;
- `max_attempts`;
- `timeout_seconds`;
- `approval_gate`.

Rejeitar planos que:
- invoquem ferramentas não registradas;
- ultrapassem orçamento ou limites;
- tentem saltar aprovação;
- solicitem publicação/compra/contato externo;
- criem ciclos sem limite;
- alterem políticas ou permissões.

## 4. Contrato de handoff entre capacidades

```json
{
  "schema_version": "1.0",
  "handoff_id": "HO-EP-2026-0001-03",
  "episode_id": "EP-2026-0001",
  "from_capability": "script",
  "to_capability": "storyboard",
  "created_at": "2026-12-02T11:00:00-03:00",
  "input_artifacts": [
    {
      "artifact_id": "ART-SCRIPT-01",
      "path": "artifacts/script/v1/script.md",
      "sha256": "computed-at-runtime"
    }
  ],
  "required_context": {
    "audience_profile": "evangelico",
    "editorial_profile": "cristao-evangelico-v1",
    "platform_targets": ["youtube", "youtube_shorts"]
  },
  "acceptance_criteria": [
    "Cada cena referencia um trecho do roteiro",
    "Assets necessários estão identificados",
    "Duração estimada está preenchida"
  ],
  "status": "PENDING"
}
```

Não colocar o texto literal `computed-at-runtime` em produção; o hash deve ser calculado pelo código.

## 5. Contrato de ferramenta

Toda ferramenta registrada declara:

| Campo | Descrição |
|---|---|
| `tool_id` | Identificador estável |
| `version` | Versão do contrato |
| `input_schema` | Schema validável |
| `output_schema` | Schema validável |
| `risk_class` | `READ`, `DRAFT`, `LOCAL_WRITE`, `EXTERNAL_SIDE_EFFECT` |
| `permissions` | Permissões exigidas |
| `timeout_seconds` | Timeout |
| `max_calls_per_run` | Limite |
| `idempotent` | Se pode ser repetida sem duplicar efeitos |
| `approval_required` | Gate humano obrigatório |
| `cost_model` | Como estimar/registrar custo |

A execução recebe um objeto validado. Nunca executar diretamente uma string de comando produzida pelo modelo.

## 6. Contrato de aprovação

```json
{
  "schema_version": "1.0",
  "approval_id": "AP-EP-2026-0001-G2",
  "episode_id": "EP-2026-0001",
  "gate": "CONTENT",
  "artifact_id": "ART-SCRIPT-01",
  "artifact_version": 1,
  "decision": "APPROVED",
  "actor": "human_operator",
  "decided_at": "2026-12-02T12:00:00-03:00",
  "comment": ""
}
```

Decisões permitidas: `APPROVED`, `REJECTED`, `REVISION_REQUESTED`. A aprovação é vinculada à versão exata do artefato. Alterar o artefato invalida a aprovação anterior.

## 7. Contrato de evidência

Cada alegação factual relevante deve poder apontar para:
- `claim_id`;
- texto da alegação;
- fonte e URL/identificador;
- autor ou entidade publicadora;
- data de publicação e consulta, se disponíveis;
- trecho ou localização de suporte;
- avaliação de confiabilidade;
- estado: `SUPPORTED`, `PARTIAL`, `UNSUPPORTED`, `CONFLICTING`;
- responsável pela revisão.

Uma alegação `UNSUPPORTED` ou `CONFLICTING` deve ser corrigida, contextualizada ou bloqueada antes da aprovação editorial.

## 8. Contrato de asset

Cada asset deve registrar:
- `asset_id`;
- tipo e caminho;
- origem;
- autor/criador, quando conhecido;
- licença e URL dos termos;
- atribuição exigida;
- restrições de uso;
- data de aquisição;
- episódio e cenas que o utilizam;
- hash do arquivo.

Não inferir licença pelo fato de um arquivo estar disponível publicamente.

## 9. Contrato de saída multiplataforma

Cada saída contém:
- `platform_id`;
- `content_variant_id`;
- `aspect_ratio`;
- resolução;
- duração;
- codec/container;
- legenda/caption;
- título/descrição/hashtags, quando aplicável;
- arquivo de vídeo;
- relatório QA;
- status de aprovação;
- status de publicação.

Estados de publicação:
- `NOT_REQUESTED`;
- `MANUAL_EXPORT_READY`;
- `PENDING_HUMAN_APPROVAL`;
- `PUBLISHED_CONFIRMED`;
- `FAILED`.

`MANUAL_EXPORT_READY` não pode ser apresentado como `PUBLISHED_CONFIRMED`.

## 10. Contrato de evento de execução

Registrar eventos append-only:
- `run_started`;
- `plan_proposed`;
- `plan_rejected`;
- `tool_started`;
- `tool_completed`;
- `tool_failed`;
- `approval_requested`;
- `approval_decided`;
- `checkpoint_saved`;
- `budget_threshold_reached`;
- `run_blocked`;
- `run_completed`.

Cada evento deve conter `run_id`, `episode_id`, timestamp, etapa, status, duração e referências a artefatos. Não incluir segredos ou dados pessoais desnecessários.

## 11. Compatibilidade e migração

- Novos campos opcionais podem ser adicionados dentro de uma versão compatível.
- Mudança semântica ou remoção exige nova versão major do contrato.
- Validar dados antigos antes de migrar.
- Manter fixtures de contratos e testes de compatibilidade.
- Nunca alterar silenciosamente o significado de um campo existente.
