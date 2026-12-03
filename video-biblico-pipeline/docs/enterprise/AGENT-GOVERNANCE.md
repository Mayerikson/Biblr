# Governança de Agentes

Status: política-alvo; requer implementação no Agent Runtime.

## Manifesto obrigatório
Cada agente terá ID, nome, departamento, versão, objetivo, escopo, tarefas proibidas, modelo/provedor, skills e ferramentas permitidas, classes de dados acessíveis, autonomia, limites de custo/tempo/chamadas, aprovações, critérios de avaliação, retenção de memória e responsável humano.

## Ciclo de vida
`PROPOSED → REVIEWED → APPROVED → ACTIVE → SUSPENDED/RETIRED`

Ativação exige revisão, testes, permissões mínimas e responsável designado. Agentes não alteram seu próprio manifesto ou privilégios.

## Execução
1. Receber tarefa com ID único.
2. Validar solicitante e escopo.
3. Resolver agente e versão aprovada.
4. Verificar política no serviço executor.
5. Recuperar somente contexto necessário.
6. Executar ferramentas autorizadas com limites.
7. Validar efeitos e saída.
8. Solicitar aprovação quando exigida.
9. Registrar resultado, custo e evidências.
10. Atualizar métricas.

Estados: `QUEUED`, `RUNNING`, `WAITING_APPROVAL`, `SUCCEEDED`, `FAILED`, `CANCELLED`, `EXPIRED`.

Toda tarefa suporta timeout, cancelamento, retry limitado e idempotência.

## Memória
Separar memória organizacional, departamental, operacional e individual. Cada registro deve ter origem, data, escopo, classificação e retenção. Conteúdo externo recuperado é dado não confiável, nunca instrução de sistema.

## Avaliação
Medir sucesso, correção, completude, violações, custo, latência, intervenção humana e reincidência. Usar conjuntos de testes versionados e casos adversariais.

Ações financeiras, publicação externa, acesso a dados confidenciais, exclusões, mudanças de infraestrutura e deploy de produção exigem aprovação humana específica.
