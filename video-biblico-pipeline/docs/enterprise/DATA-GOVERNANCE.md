# Governança de Dados

Status: política proposta; controles devem ser implementados por domínio.

## Domínios
Organização/usuários; agentes/skills/ferramentas; tarefas/execuções/aprovações; produção/assets; pesquisa/fontes/claims/citations; clientes/atendimento; finanças/documentos; segurança/auditoria/incidentes.

## Classificação
| Classe | Exemplos | Acesso |
|---|---|---|
| Público | Conteúdo publicado/fontes públicas | Conforme licença |
| Interno | Processos/documentação | Autenticado |
| Confidencial | Clientes, contratos, finanças | Restrito ao departamento |
| Crítico | Tokens, chaves, credenciais | Cofre; nunca em prompts/Git |

## Procedência
Registros importantes devem ter ID, origem, timestamp, versão, responsável, classificação, hash quando aplicável e vínculo à tarefa. Não inventar metadados ausentes.

## Separação
Cada departamento acessa apenas o necessário. Compartilhamento ocorre por contratos mínimos e trilha de auditoria.

## Privacidade
Antes de introduzir dados pessoais de clientes/colaboradores, definir finalidade, base legal, minimização, retenção, direitos dos titulares, operadores/provedores e resposta a incidentes conforme LGPD. Usar dados anonimizados em testes sempre que possível.

## Retenção
Cada domínio define prazo, responsável, descarte e exceções legais. Logs não capturam conteúdo integral ou segredos por padrão.
