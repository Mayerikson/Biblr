# Matriz de Permissões

Status: política-alvo; permissões efetivas dependem da implementação.

## Modelo
RBAC + ABAC, negação por padrão e privilégio mínimo. O executor valida a autorização; o prompt do agente não é mecanismo de segurança.

## Níveis
`READ`, `ANALYZE`, `DRAFT`, `EXECUTE_LOW_RISK`, `REQUEST_APPROVAL`, `ADMIN`.

## Matriz
| Ação | Agente | Condição |
|---|---|---|
| Pesquisa pública | Permitido | Registrar origem |
| Relatórios | Permitido | Respeitar classificação |
| Tarefas internas | Permitido | Registrar solicitante |
| Preparar código | Permitido | Branch isolada |
| Executar testes | Permitido | Sandbox/CI |
| Abrir PR | Permitido | CI obrigatório |
| Merge em main | Não | Aprovação humana |
| Atualizar dependência | Preparar/testar | Revisão humana |
| Publicar conteúdo | Preparar | Aprovação humana |
| Suporte simples | Condicional | Política aprovada e escalonamento |
| Reclamação sensível | Rascunho | Revisão humana |
| Campanha | Rascunho | Aprovação humana |
| Comprometer orçamento | Não | Aprovação humana |
| Pagamento/transferência | Não | Execução humana |
| Alterar banco de produção | Não | Mudança aprovada, backup e rollback |
| Alterar política de segurança | Não | Revisão humana independente |

A aprovação registra solicitante, agente/versão, ação e parâmetros, impacto, custo, risco, ambiente, validade e aprovador. É válida apenas para aquela ação.
