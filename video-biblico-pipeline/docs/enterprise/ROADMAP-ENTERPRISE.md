# Roadmap Biblr Enterprise

Status: roadmap proposto; complementa `../ROADMAP-MVP.md`, não o substitui.

## Princípios
Preservar pipeline e roadmap audiovisual; priorizar confiabilidade; uma entrega por vez; branch e PR; critérios de aceite verificáveis; não criar departamentos sem necessidade operacional.

## E0 — Documentação e baseline
- [x] Diretriz: empresa, autonomia supervisionada, prioridade infraestrutura, modelo híbrido.
- [ ] Integrar documentos via PR.
- [ ] Atualizar HANDOFF e CHANGELOG.
- [ ] Confirmar baseline do main e CI.
Aceite: documentação integrada, links válidos, sem código de produção alterado.

## E1 — Reliability Foundation
- [ ] Inventariar arquitetura, processos, serviços e dependências.
- [ ] Revisar configuração, segredos e ambientes.
- [ ] Auditar SQLite, integridade e concorrência.
- [ ] Mapear pontos únicos de falha.
- [ ] Definir health checks.
- [ ] Auditar logs/métricas existentes.
- [ ] Criar e testar backup/restore.
- [ ] Definir recuperação, retry e falhas.
- [ ] Threat model inicial.
- [ ] Quality gates e runbooks.
Aceite: falhas prioritárias reproduzidas, restauração demonstrada, riscos documentados.

## E2 — Enterprise Core
- [ ] Contratos de identidade/agentes.
- [ ] Registro versionado de agentes.
- [ ] RBAC/ABAC.
- [ ] Serviço de políticas independente do LLM.
- [ ] Aprovações e auditoria.
- [ ] Limites de custo/concorrência.
Aceite: agente de teste não executa fora de suas permissões; aprovação é específica.

## E3 — Command Center mínimo
- [ ] Estado de tarefas/agentes.
- [ ] Painel de aprovações.
- [ ] Indicadores de execução/custo.
- [ ] Alertas e histórico.
- [ ] Autenticação/autorização.
Aceite: proprietário inspeciona, aprova, rejeita, suspende e audita.

## E4 — Inteligência executiva
- [ ] Business Analyst.
- [ ] CTO/Architecture Assistant.
- [ ] CEO Coordinator supervisionado.
- [ ] Innovation Scout.
Aceite: recomendações com evidências, custo, limitações e aprovação; sem poderes administrativos autônomos.

## E5 — Departamentos administrativos
- [ ] Financeiro e custos.
- [ ] Contabilidade assistida.
- [ ] Jurídico/compliance assistido.
- [ ] RH/capacidade.
Aceite: segregação de dados e revisão profissional quando aplicável.

## E6 — Growth
- [ ] CRM e atendimento.
- [ ] Marketing e SEO.
- [ ] Social Listening e sentimento agregado.
- [ ] Vendas e Customer Success.
Aceite: integrações respeitam APIs/termos; ações externas supervisionadas.

## E7 — Escala híbrida
- [ ] API web TypeScript.
- [ ] Serviços remotos/workers.
- [ ] PostgreSQL se justificado.
- [ ] Rust para gargalos comprovados.
- [ ] Multiusuário/multiempresa se necessário.
Aceite: benchmark, threat model, migração e recuperação aprovados.

## Prioridade atual
E0 e depois E1. Não iniciar dashboard avançado, multi-tenancy ou migração cloud antes de conhecer riscos e limites da infraestrutura.

O desenvolvimento empresarial não deve bloquear os marcos audiovisuais. Ambas as frentes compartilham CI, observabilidade, governança e releases.
