# Biblr Cognitive Framework

**Versão:** 1.0  
**Status:** proposta arquitetural aprovada para planejamento; ainda não implementada  
**Autonomia:** Supervised  
**Mercado:** Platform  
**Compatibilidade:** Biblr 0.3.0 e arquitetura agêntica documentada

## 1. Objetivo

Definir uma camada explícita para classificar a demanda cognitiva das tarefas executadas pelo Biblr, orientar o encaminhamento aos agentes especializados e estabelecer critérios verificáveis de qualidade.

O framework adapta a Taxonomia de Bloom revisada (2001) ao desenho de tarefas de agentes. Ele não mede inteligência geral do modelo, não comprova raciocínio interno e não concede permissões de execução.

## 2. Os seis níveis

| Nível | Nome | Tarefas típicas no Biblr | Evidência esperada |
|---|---|---|---|
| 1 | Lembrar (*Remember*) | Recuperar regras editoriais, referências, fatos previamente aprovados, configurações e dados de projeto | Fonte, registro ou referência recuperável |
| 2 | Compreender (*Understand*) | Resumir uma passagem, interpretar uma solicitação, explicar contexto e identificar público/objetivo | Interpretação coerente com entradas e fontes |
| 3 | Aplicar (*Apply*) | Aplicar um template, adaptar roteiro a formato, executar checklist ou chamar ferramenta autorizada | Saída conforme procedimento e contrato |
| 4 | Analisar (*Analyze*) | Comparar fontes, decompor narrativa, detectar lacunas, contradições e padrões em métricas | Relações, diferenças e evidências explicitadas |
| 5 | Avaliar (*Evaluate*) | Auditar precisão, coerência, qualidade audiovisual, direitos, políticas e riscos | Rubrica preenchida, achados e justificativas |
| 6 | Criar (*Create*) | Propor conceitos, roteiros, storyboards, formatos, campanhas e soluções originais | Artefato novo, rastreável e sujeito a revisão |

## 3. Princípios de classificação

1. Classificar a tarefa, não rotular permanentemente o agente.
2. Uma tarefa pode exigir mais de um nível; registrar o nível principal e os níveis secundários.
3. Usar o menor nível suficiente para cumprir a tarefa com qualidade.
4. Não elevar o nível apenas porque a tarefa usa um LLM.
5. Classificação incerta deve ser marcada como `needs_review`, não convertida em certeza.
6. O nível cognitivo não altera o nível de risco nem as permissões.
7. A execução deve produzir evidências verificáveis, não apenas uma justificativa textual do modelo.

## 4. Exemplos compostos

### Produzir um vídeo bíblico longo

- Lembrar: recuperar regras editoriais, fontes e configurações do canal.
- Compreender: interpretar o tema e o público.
- Analisar: decompor o tema, verificar contexto e lacunas.
- Criar: propor narrativa, roteiro e storyboard.
- Avaliar: revisar fidelidade, clareza, qualidade e conformidade.
- Aplicar: renderizar usando o renderer autorizado.

### Adaptar para Shorts, Reels e TikTok

- Compreender: identificar a mensagem central.
- Analisar: comparar duração, ritmo e enquadramento por plataforma.
- Criar: produzir versões derivadas, não apenas cortar aleatoriamente.
- Avaliar: verificar legibilidade, ritmo, direitos e especificações.
- Aplicar: exportar os formatos aprovados.

### Analisar desempenho de conteúdo

- Lembrar: recuperar métricas e definições.
- Analisar: comparar visualizações, retenção, compartilhamentos e cliques.
- Avaliar: separar correlação de evidência causal e apontar limitações.
- Criar: propor experimentos editoriais para validação.

## 5. Mapeamento inicial de capacidades

| Capacidade/agente lógico | Níveis mais frequentes | Limite |
|---|---|---|
| Knowledge / Memory | Lembrar, Compreender | Não inventar fonte ausente |
| Research / Analysis | Lembrar, Compreender, Analisar | Registrar proveniência e incerteza |
| Editorial / Script | Compreender, Analisar, Criar | Não transformar hipótese em fato |
| Production / Renderer | Aplicar | Executar somente ferramentas autorizadas |
| Quality / Compliance | Analisar, Avaliar | Bloquear ou encaminhar achados críticos |
| Audience / Analytics | Lembrar, Analisar, Avaliar | Não inferir causalidade sem experimento |

Esses nomes são papéis lógicos. Não exigem seis agentes independentes. O Orchestrator pode encaminhar tarefas a um mesmo agente com instruções e ferramentas diferentes.

## 6. Fora do escopo

- Treinar um modelo para “subir de nível” em Bloom.
- Usar Bloom como pontuação de inteligência ou autonomia.
- Permitir que um agente aprove a própria ação sensível.
- Automatizar publicação, compra, gasto ou uso de credenciais.
- Introduzir arquitetura multiagente complexa antes de validar o MVP.

## 7. Critério de sucesso

Uma tarefa está corretamente classificada quando:
- o nível principal corresponde ao trabalho realmente solicitado;
- a classificação tem justificativa curta e verificável;
- o agente/fluxo selecionado é compatível;
- o risco e a autonomia são avaliados separadamente;
- a saída atende à rubrica e mantém trilha de auditoria.
