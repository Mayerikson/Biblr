# Roadmap MVP — Integração do Cognitive Framework

**Versão:** 1.0  
**Base:** `ROADMAP-MVP.md` e `ROADMAP-MVP-AGENTIC-REVISION.md`  
**Disponibilidade:** 10 horas por semana  
**Equipe:** proprietário do projeto + IA  
**Autonomia:** Supervised  
**Mercado:** Platform  
**Status:** adendo de planejamento; não altera retrospectivamente entregas concluídas

## 1. Decisão de escopo

Integrar a classificação cognitiva e avaliação por Bloom ao Agent Runtime sem transformar o MVP em uma plataforma de pesquisa de agentes. O objetivo é um fluxo confiável e auditável, não uma arquitetura multiagente extensa.

## 2. Princípios de implementação

- Primeiro contratos e testes; depois execução.
- Classificador inicialmente baseado em regras e configuração, com LLM como apoio opcional.
- O Orchestrator continua responsável pelo plano e pelo encaminhamento.
- Bloom não controla permissões.
- Avaliação não depende exclusivamente de outro LLM.
- Publicação externa permanece bloqueada por padrão e sujeita a aprovação humana.

## 3. Sequência incremental

| Marco | Estimativa | Entregável | Critério de saída |
|---|---:|---|---|
| C0 — Contratos | 1 semana / 10 h | Enum Bloom, modelo de tarefa, schema e exemplos | Contratos validados por testes |
| C1 — Classificador | 1 semana / 10 h | Classificação determinística por tipo de tarefa, com `needs_review` | Casos conhecidos classificados corretamente |
| C2 — Orquestração | 1–2 semanas / 10–20 h | Orchestrator lê contrato, escolhe agente/ferramenta autorizada e registra decisão | Fluxo de ponta a ponta em ambiente local |
| C3 — Avaliação | 1–2 semanas / 10–20 h | Rubricas, cenários por nível e bloqueios de falha crítica | Testes automatizados e relatório reproduzível |
| C4 — Observabilidade | 1 semana / 10 h | Métricas por nível, tarefa, risco e custo | Relatório local sem segredos |
| C5 — Piloto supervisionado | 1–2 semanas / 10–20 h | Um fluxo de produção de vídeo completo em modo supervisionado | Aprovação humana, render local e auditoria demonstrados |

Estimativa adicional de planejamento: **6 a 8 semanas**, dependendo da integração com o código existente e das falhas encontradas. Isso não substitui nem soma automaticamente às 12 semanas do roadmap original; as atividades devem ser encaixadas nas fases correspondentes do Agent Runtime.

## 4. Ordem de prioridade para o MVP

1. Contrato e validação.
2. Classificação determinística.
3. Encaminhamento controlado pelo Orchestrator.
4. Evidências e rubrica mínima.
5. Fluxo local de roteiro → revisão → storyboard → render.
6. Observabilidade essencial.

## 5. Adiar para depois do MVP

- Benchmark comportamental amplo inspirado no Anthropic Bloom.
- Agentes autônomos de marketing e otimização de audiência.
- Publicação automática em plataformas.
- Compra de mídia, impulsionamento e operações comerciais.
- Aprendizado automático de roteamento baseado em métricas.
- Arquitetura multiagente distribuída e execução paralela complexa.

## 6. Dependências

- Arquitetura agêntica e contratos aprovados.
- Pipeline atual executável e testes existentes verdes.
- Configuração segura e ferramentas registradas.
- Estratégia de evidências e compliance.
- Um caso de uso de vídeo selecionado para o piloto.

## 7. Definition of Done do Cognitive MVP

- Toda tarefa agêntica do fluxo piloto tem classificação registrada.
- Risco e autonomia são campos independentes.
- Ferramentas são verificadas contra allowlist.
- Falta de evidência impede aprovação automática.
- Ações externas permanecem sujeitas à aprovação humana.
- Testes cobrem os seis níveis e casos adversariais.
- Logs não contêm segredos.
- O fluxo piloto é reproduzível e gera artefatos rastreáveis.

## 8. Regra de escopo

Se a implementação ultrapassar o tempo previsto, reduzir o número de agentes e manter os contratos, a classificação, os gates de segurança e o fluxo de vídeo. Não remover controles para cumprir prazo.
