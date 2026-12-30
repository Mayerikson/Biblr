# Biblr --- Decisões Operacionais Aprovadas

**Data:** 02/12/2026\
**Status:** APROVADO COMO DIREÇÃO ARQUITETURAL / IMPLEMENTAÇÃO PENDENTE.

## DEC-2026-12-02-01 --- Computer-first

O computador é a estação principal para configuração, produção, revisão
e aprovação. Mobile e e-mail são complementares e posteriores; e-mail
não autoriza ações críticas.

## DEC-2026-12-02-02 --- Infraestrutura hybrid

Preservar local-first no MVP. Migrar componentes para cloud somente com
justificativa mensurável, estimativa de custo, segurança, backup, teste
de restauração e rollback. Manter modo local funcional.

## DEC-2026-12-02-03 --- Cibersegurança supervised

Testes ativos autorizados, staging como padrão. Produção exige aprovação
específica por alvo, técnica, janela e limites. Sem DoS, destruição,
persistência, exfiltração ou testes em terceiros. Exigir rate limits,
timeout, kill switch e logs.

## DEC-2026-12-02-04 --- MVP primeiro

0.4.0, 0.5.0 e 0.6.0 permanecem o caminho crítico. Tendências avançadas,
ML, inovação, agente Dev, cloud ampla e mobile avançado ficam para fases
posteriores. Fundamentos mínimos de custo, segurança, evidência e
observabilidade permanecem desde o início.

## DEC-2026-12-02-05 --- Inteligência comercial em dois sinais

Separar produto relacionado ao vídeo de produto com demanda comercial
observada. "Mais vendido" exige evidência. Comissão isolada não
determina recomendação. Cadastro manual e revisão precedem integrações
automáticas.

## DEC-2026-12-02-06 --- Localização progressiva

Planejar PT-BR, EN, ES, RU e ZH. Implementar PT-BR, depois EN, ES e, por
fim, RU/ZH após QA linguístico e cultural.

## DEC-2026-12-02-07 --- Explainability sem CoT privada

Registrar evidências, fontes, critérios, incertezas e justificativas
operacionais; não registrar cadeia de pensamento privada.

## DEC-2026-12-02-08 --- ML depois de dados

Primeiro normalizar dados históricos e estabelecer baselines. Adotar ML
apenas após ganho mensurável em validação temporal e monitoramento de
drift.
