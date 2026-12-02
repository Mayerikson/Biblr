# Biblr Cognitive Task Contracts

**Versão:** 1.0  
**Status:** contrato proposto; implementação pendente

## 1. Objetivo

Padronizar como o Orchestrator registra, classifica, encaminha e recebe tarefas cognitivas. O contrato é independente do provedor de LLM e deve poder ser validado antes da execução.

## 2. Modelo conceitual

Cada tarefa deve conter, no mínimo:

| Campo | Tipo | Regra |
|---|---|---|
| `task_id` | string | Identificador único |
| `goal` | string | Resultado esperado em linguagem objetiva |
| `primary_level` | enum | `remember`, `understand`, `apply`, `analyze`, `evaluate`, `create` |
| `secondary_levels` | array | Níveis adicionais necessários |
| `risk_level` | enum | `low`, `medium`, `high`, `critical` |
| `autonomy_mode` | enum | `supervised` no MVP |
| `required_evidence` | array | Evidências necessárias para aceitar a saída |
| `allowed_tools` | array | Ferramentas explicitamente permitidas |
| `approval_required` | boolean | Aprovação humana exigida |
| `acceptance_criteria` | array | Critérios objetivos de conclusão |
| `source_refs` | array | Referências de entrada e proveniência |

## 3. Exemplo JSON ilustrativo

```json
{
  "task_id": "script.review.001",
  "goal": "Auditar um roteiro bíblico antes da aprovação editorial",
  "primary_level": "evaluate",
  "secondary_levels": ["remember", "understand", "analyze"],
  "risk_level": "medium",
  "autonomy_mode": "supervised",
  "required_evidence": [
    "referencias_biblicas",
    "lista_de_alegacoes_verificadas",
    "achados_com_localizacao"
  ],
  "allowed_tools": ["knowledge_lookup", "source_checker"],
  "approval_required": true,
  "acceptance_criteria": [
    "todas as alegacoes factuais relevantes possuem fonte ou ressalva",
    "divergencias estao identificadas",
    "nenhuma alteracao editorial sensivel foi aplicada sem aprovacao"
  ],
  "source_refs": []
}
```

O exemplo é ilustrativo; não representa uma API já existente.

## 4. Resultado de execução

A resposta de um agente deve permitir ao Orchestrator verificar:

- `task_id` correspondente;
- status: `completed`, `needs_review`, `blocked` ou `failed`;
- artefato ou referência ao artefato;
- evidências produzidas;
- critérios atendidos e não atendidos;
- incertezas, limitações e dependências;
- ferramentas efetivamente utilizadas;
- necessidade de aprovação humana.

Não aceitar uma resposta apenas porque o modelo declarou que concluiu a tarefa.

## 5. Regras de validação

1. Rejeitar nível cognitivo fora do enum.
2. Rejeitar ferramenta que não esteja na allowlist da tarefa.
3. `high` ou `critical` deve exigir revisão humana.
4. No modo `supervised`, publicação externa, compras, gastos, exclusões irreversíveis e alteração de credenciais exigem aprovação explícita.
5. Se evidência obrigatória estiver ausente, retornar `needs_review` ou `blocked`.
6. Se o classificador não tiver confiança suficiente, sinalizar revisão em vez de escolher silenciosamente.
7. Registrar versão do contrato para permitir migrações futuras.

## 6. Separação obrigatória de dimensões

- Bloom responde: “Que tipo de trabalho cognitivo é necessário?”
- Risco responde: “Qual o impacto potencial de erro ou execução?”
- Autonomia responde: “O que o sistema pode fazer sem autorização adicional?”

Nenhum campo pode ser inferido automaticamente a partir de outro. Exemplo: `create` não significa risco alto; `remember` não significa risco baixo.

## 7. Idempotência e rastreabilidade

Operações com efeitos externos devem possuir chave de idempotência, registro de tentativa e resultado. Repetir uma solicitação não pode publicar duas vezes, duplicar compras ou repetir uma ação irreversível sem controle.

## 8. Compatibilidade

O contrato deve ser implementado inicialmente como modelos Python validados (por exemplo, dataclasses ou Pydantic, conforme as dependências já adotadas no projeto). A escolha final deve respeitar o `pyproject.toml` e a arquitetura existente; não adicionar dependência apenas por preferência.
