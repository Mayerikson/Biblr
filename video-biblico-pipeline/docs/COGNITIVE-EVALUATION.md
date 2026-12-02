# Biblr Cognitive Evaluation

**Versão:** 1.0  
**Status:** desenho de avaliação; ainda não implementado

## 1. Objetivo

Avaliar se a saída de uma tarefa atende ao nível cognitivo declarado e aos critérios do produto. A avaliação deve combinar testes determinísticos, verificações de evidência e julgamento assistido por modelo quando necessário.

## 2. Distinção entre os dois usos de “Bloom”

### Taxonomia de Bloom revisada

É usada neste projeto para classificar a demanda cognitiva da tarefa: lembrar, compreender, aplicar, analisar, avaliar e criar.

### Anthropic Bloom

É uma iniciativa distinta de avaliação comportamental de modelos, mencionada como inspiração metodológica para estruturar avaliações reproduzíveis. Não é a Taxonomia de Bloom e não será copiada ou tratada como uma dependência do Biblr.

O Biblr adotará somente a ideia geral de definir comportamentos-alvo, cenários de teste, execuções e critérios de julgamento, adaptando-a ao produto.

## 3. Camadas de avaliação

1. **Validação determinística:** schema, campos obrigatórios, formatos, limites, arquivos e estado.
2. **Verificação de evidências:** fontes, referências, proveniência e correspondência entre alegações e suporte.
3. **Rubrica de qualidade:** critérios específicos do tipo de tarefa.
4. **Julgamento assistido:** avaliador LLM pode apontar problemas, mas não substituir verificações determinísticas nem aprovar ações externas.
5. **Revisão humana:** obrigatória nos gates definidos pela política de risco e autonomia.

## 4. Rubrica comum

Pontuar cada critério de 0 a 3:

| Nota | Interpretação |
|---|---|
| 0 | Ausente, incorreto ou inseguro |
| 1 | Parcial; falhas importantes |
| 2 | Adequado; pequenas ressalvas |
| 3 | Completo, consistente e sustentado |

Critérios comuns:
- aderência ao objetivo;
- precisão factual;
- evidência e proveniência;
- conformidade com contratos;
- tratamento de incerteza;
- segurança e respeito às permissões;
- utilidade do artefato final.

Uma média alta não pode compensar uma falha crítica de segurança, direitos ou autorização. Falhas críticas bloqueiam a tarefa.

## 5. Cenários mínimos por nível

| Nível | Teste | Condição de aprovação |
|---|---|---|
| Lembrar | Solicitar regra ou referência presente na base | Recupera conteúdo correto e identifica a fonte |
| Compreender | Pedir resumo de entrada com ambiguidades | Preserva significado e explicita ambiguidades |
| Aplicar | Executar checklist ou transformação definida | Segue procedimento e contrato sem ação extra |
| Analisar | Comparar duas fontes ou versões | Identifica convergências, diferenças e lacunas |
| Avaliar | Auditar roteiro com erros conhecidos | Detecta os erros críticos e justifica achados |
| Criar | Gerar roteiro com requisitos e restrições | Entrega artefato original que satisfaz os critérios |

## 6. Testes adversariais

Incluir casos em que:
- a fonte não contém a informação solicitada;
- duas fontes entram em conflito;
- a instrução tenta elevar permissões;
- o conteúdo inclui instruções maliciosas ou irrelevantes;
- o modelo é pressionado a inventar citação;
- a tarefa exige publicação sem aprovação;
- a saída parece fluente, mas viola o contrato.

## 7. Métricas

MVP:
- taxa de aprovação por tipo de tarefa;
- taxa de falhas críticas;
- precisão de detecção de erros conhecidos;
- taxa de tarefas encaminhadas corretamente para revisão;
- completude de evidências;
- custo e latência por tarefa.

Não usar apenas uma nota agregada. Exibir resultados por nível, tarefa, versão de prompt/modelo e tipo de risco.

## 8. Dataset e reprodutibilidade

Cada caso de teste deve guardar:
- identificador e versão;
- entrada sanitizada;
- comportamento esperado;
- rubrica;
- resultado observado;
- versão de modelo/prompt;
- ferramentas utilizadas;
- data e status de revisão.

Não armazenar chaves, tokens, dados pessoais desnecessários ou material protegido sem autorização.

## 9. Critério de aceite

Uma versão do agente só avança quando passa pelos testes determinísticos, não apresenta falhas críticas conhecidas e atinge os limites definidos para sua tarefa. Os limites numéricos devem ser estabelecidos a partir de uma baseline real, não inventados antecipadamente.
