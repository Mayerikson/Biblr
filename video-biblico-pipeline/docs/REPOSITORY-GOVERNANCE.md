# Governança do repositório Biblr

Status: política proposta; configuração remota ainda pendente.
Atualizado: 2026-12-07.

## Fluxo obrigatório

1. Criar branch a partir da main atualizada.
2. Manter uma finalidade por branch/PR.
3. Incluir testes e documentação pertinentes.
4. Abrir PR para main; não fazer push direto.
5. Aguardar CI verde.
6. Revisar diff, dependências, segurança, evidências e impacto documental.
7. Fazer merge somente após checks e aprovações exigidos.
8. Excluir branch de trabalho após merge, quando não houver necessidade de retenção.

## Proteção recomendada para main

Configurar ruleset ou branch protection com:
- Require a pull request before merging.
- Require at least one approval (owner review, se for o único mantenedor).
- Dismiss stale approvals when new commits are pushed.
- Require status checks to pass before merging.
- Exigir o check do workflow CI / job testes.
- Require branches to be up to date before merging.
- Block force pushes.
- Block branch deletion.
- Não permitir bypass rotineiro; exceções administrativas devem ser raras e justificadas.

Importante: o status do GitHub retornou protected=false para main em 2026-12-07. A conexão GitHub utilizada nesta execução não disponibilizou uma operação de escrita para rulesets/branch protection. Portanto, este documento não afirma que a proteção foi aplicada.

## Labels existentes

A consulta encontrou apenas labels padrão do GitHub: bug, documentation, duplicate, enhancement, good first issue, help wanted, invalid, question, wontfix e accessibility.

Usar as labels padrão disponíveis nesta fase. A criação de labels customizadas e milestones fica pendente de uma operação administrativa compatível.

## Critério de exceção

Hotfix urgente também deve gerar branch, PR e CI. Se uma indisponibilidade exigir bypass, registrar motivo, responsável, commit e follow-up de revisão.
