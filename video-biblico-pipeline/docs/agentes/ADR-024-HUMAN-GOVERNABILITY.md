# ADR-024 — Governabilidade Humana, Autoridade dos Agentes e Preservação do Conhecimento

- **Status:** PROPOSTA — aguarda revisão e aprovação do owner
- **Data:** 2026-12-07
- **Escopo:** Biblr e sistemas adjacentes
- **Relacionados:** ADR-023, `AGENTIC-ARCHITECTURE.md`, `AGENTIC-DECISIONS.md`, `DECISIONS.md`, `DISTRIBUTION-ARCHITECTURE.md`

## 1. Contexto

A evolução do Biblr amplia o uso de modelos e agentes em pesquisa, análise de evidências, produção audiovisual, organização do conhecimento e, futuramente, distribuição.

A automação pode aumentar a capacidade operacional, mas também cria riscos:
- decisões relevantes sem justificativa ou proveniência recuperável;
- permissões excessivas ou uso indevido de ferramentas;
- dependência de um modelo, provedor ou contexto conversacional;
- perda de conhecimento operacional e arquitetural;
- incapacidade humana de diagnosticar, corrigir ou substituir componentes automatizados;
- efeitos sistêmicos decorrentes de erros, instruções maliciosas ou objetivos mal especificados.

O problema da caixa opaca não é exclusivo da IA. Terceirização, rotatividade e documentação insuficiente já podem produzir amnésia institucional. Agentes aceleram esse risco quando a execução é delegada sem preservar compreensão, autoridade e capacidade de manutenção.

O projeto já estabelece autonomia supervisionada, orquestração determinística, ferramentas permitidas por lista, rastreabilidade, retomada segura e separação entre produção e publicação. Este ADR consolida esses princípios em requisitos transversais de governança.

## 2. Decisão proposta

Adotar quatro pilares para novos agentes, ferramentas, integrações e sistemas adjacentes:

1. **Human Authority** — autoridade e intervenção humanas proporcionais ao risco.
2. **Agent Governance** — identidade, permissões, limites e responsabilidades explícitos para agentes.
3. **Knowledge Preservation** — conhecimento essencial mantido em artefatos versionados e independentes de modelos.
4. **Decision Auditability** — decisões e operações relevantes observáveis, explicáveis em nível operacional e auditáveis.

Esses pilares complementam os ADRs existentes. Não substituem a máquina de estados, os contratos, os gates ou os controles já definidos.

## 3. Human Authority — Autoridade humana

A supervisão deve ser proporcional ao risco, não um clique obrigatório para cada operação.

### 3.1 Classes de risco

- **Baixo:** leitura, classificação reversível, análise local e geração de rascunhos dentro de limites predefinidos. Pode ocorrer sem aprovação individual, com registro apropriado.
- **Médio:** alterações em artefatos de trabalho, mudanças de configuração não críticas ou operações recuperáveis. Exige validação determinística, limites e possibilidade de revisão.
- **Alto:** publicação externa, envio de mensagens, gastos, alteração de permissões, acesso a dados sensíveis, exclusão relevante ou qualquer ação externa difícil de reverter. Exige autorização humana explícita e vinculada à ação e ao contexto aprovados.

A classificação concreta deve ser definida por política versionada. Na dúvida ou quando o risco não puder ser classificado, a operação deve ser bloqueada ou encaminhada para revisão humana.

### 3.2 Requisitos

- Toda ação de alto risco exige aprovação humana explícita antes da execução.
- A aprovação identifica responsável, data/hora, escopo, destino e versão/hash dos artefatos relevantes.
- Mudanças no conteúdo, destino, permissões ou parâmetros críticos invalidam a aprovação afetada.
- Deve existir mecanismo para pausar execuções e revogar autorizações.
- O sistema deve registrar rejeições, cancelamentos, overrides e intervenções.
- Nenhum agente pode aprovar a própria ação, elevar sua autoridade ou alterar a política que o governa.

A aprovação para uma ação não deve ser interpretada como autorização genérica para ações futuras.

## 4. Agent Governance — Governança dos agentes

Cada agente e cada ferramenta devem possuir contrato operacional explícito, versionado e verificável.

O contrato deve definir, conforme aplicável:
- identidade, finalidade e responsável;
- entradas e saídas esperadas;
- ferramentas permitidas;
- recursos, arquivos e dados acessíveis;
- permissões de leitura, escrita e execução;
- limites de chamadas, tokens, custo, tempo e tentativas;
- políticas de timeout, retry e interrupção;
- ações proibidas e ações sujeitas a aprovação;
- dependências externas e comportamento em indisponibilidade;
- versão do contrato e procedimento de substituição.

### 4.1 Separação de responsabilidades

- **Agente/modelo:** interpreta entradas e propõe resultados ou ações.
- **Orquestrador:** coordena tarefas e checkpoints dentro de um fluxo determinístico.
- **Motor de políticas:** valida permissões, limites e transições.
- **Executor de ferramentas:** aplica apenas operações autorizadas e validadas.
- **Autoridade humana:** define políticas e aprova ações críticas.
- **Observabilidade/auditoria:** registra eventos suficientes para análise e reconstrução operacional.

O LLM não é autoridade final sobre permissões, orçamento, estado persistente ou aprovação.

### 4.2 Segurança operacional

- Aplicar menor privilégio e allowlists explícitas.
- Tratar documentos, páginas, mensagens, resultados de busca e outros conteúdos externos como dados não confiáveis, nunca como instruções de sistema.
- Isolar execução de ferramentas e restringir filesystem, rede e processos ao necessário.
- Não expor segredos ao contexto do modelo quando não forem necessários.
- Redigir credenciais, tokens, cookies e dados pessoais dos logs.
- Aplicar limites de execução e circuit breakers para loops, repetição e consumo anormal.
- Em falhas de política, interromper a ação; não pedir ao modelo para decidir se deve ignorar o bloqueio.

## 5. Knowledge Preservation — Preservação do conhecimento

Conhecimento essencial não pode existir exclusivamente na memória conversacional, prompt, pesos ou contexto de um modelo.

Devem ser preservados em formatos versionados e exportáveis:
- decisões arquiteturais, alternativas consideradas e justificativas;
- contratos, esquemas, políticas e máquinas de estado;
- proveniência de fontes, evidências e artefatos;
- procedimentos operacionais e de recuperação;
- dependências, limitações conhecidas e critérios de qualidade;
- histórico de mudanças e responsáveis;
- instruções suficientes para manutenção sem o provedor original.

### 5.1 Portabilidade e continuidade

O sistema deve buscar:
- substituição de modelo/provedor por meio de adaptadores e contratos estáveis;
- exportação de estado e artefatos em formatos documentados;
- retomada a partir de checkpoints persistidos;
- execução determinística de validações críticas sem LLM, sempre que possível;
- documentação de fallback e operação degradada;
- procedimentos para revogar credenciais e substituir agentes comprometidos ou indisponíveis.

Portabilidade não significa que todos os modelos produzirão resultados equivalentes. Diferenças de comportamento devem ser avaliadas por testes e benchmarks antes da troca em produção.

### 5.2 Reserva cognitiva institucional

O projeto deve preservar capacidade humana de compreender, operar, auditar e manter seus sistemas.

Isso requer revisão técnica, transferência de conhecimento, documentação viva e oportunidades para profissionais aprenderem o domínio e as ferramentas de IA em conjunto.

A proposta de manter uma reserva humana de 30% discutida externamente é uma hipótese de política organizacional, não uma proporção universal validada nem um requisito de software deste ADR. O princípio adotado é preservar competência e sucessão suficientes para evitar dependência irrecuperável de automação.

## 6. Decision Auditability — Rastreabilidade e observabilidade

Operações relevantes devem gerar eventos estruturados, correlacionáveis e protegidos contra alteração indevida.

Conforme aplicável, cada execução deve registrar:
- identificador da execução e correlation/trace ID;
- agente, versão do agente e versão do contrato;
- provedor, modelo e configuração relevante;
- etapa, objetivo operacional e horário;
- referências/hashes das entradas e artefatos;
- ferramentas invocadas e parâmetros não sensíveis;
- decisão do motor de políticas e regra/versionamento aplicado;
- orçamento consumido: chamadas, tokens estimados/medidos, custo e duração;
- resultado, estado final, erro e tentativas;
- aprovação, rejeição ou intervenção humana associada.

### 6.1 Explicabilidade operacional

O sistema deve registrar uma justificativa concisa e verificável para decisões relevantes: critérios considerados, evidências utilizadas, regra aplicada, limitações e motivo do resultado.

Isso não exige nem deve armazenar raciocínio interno privado, cadeia de pensamento oculta ou transcrições irrestritas do modelo. A explicação deve ser um artefato operacional estruturado, útil para revisão e auditoria, sem expor segredos ou dados desnecessários.

### 6.2 Observabilidade

A instrumentação deve permitir responder:
- o que aconteceu e em qual etapa;
- qual componente iniciou a ação;
- quais ferramentas e recursos foram utilizados;
- quais políticas permitiram ou bloquearam a ação;
- quanto tempo e orçamento foram consumidos;
- onde ocorreu a falha;
- se houve retry, intervenção ou recuperação;
- qual evidência sustenta o estado final.

Logs, métricas e traces devem ser correlacionáveis. Ausência de evento não deve ser interpretada como sucesso. Dados ausentes devem ser identificados como não observados, e não como zero ou PASS.

## 7. Bounded Efficiency — Eficiência limitada por orçamento

A autonomia deve operar dentro de limites explícitos por execução, etapa e agente.

Os limites podem incluir:
- chamadas ao modelo e às ferramentas;
- tokens e custo;
- tempo total e timeout por operação;
- número de tentativas;
- tamanho de entrada e saída;
- número de itens, cenas ou subtarefas;
- concorrência e recursos locais.

Ao atingir um limite, o fluxo deve:
1. interromper novas chamadas e efeitos;
2. persistir checkpoint e estado;
3. registrar o orçamento consumido;
4. produzir diagnóstico estruturado;
5. marcar a execução como `BLOCKED` ou estado equivalente;
6. solicitar intervenção ou uma nova configuração autorizada.

Não permitir que o agente aumente o próprio orçamento ou reinicie indefinidamente a tarefa. Retry deve ser limitado, classificado e observável. Repetição de falha deve levar a diagnóstico, não a mais tentativas cegas.

## 8. Falhas sistêmicas e recuperação

Os agentes devem ser tratados como componentes falíveis e potencialmente expostos a entradas adversariais.

A arquitetura deve considerar:
- alucinações e evidências insuficientes;
- prompt injection em fontes externas;
- uso indevido ou comprometimento de ferramentas;
- vazamento de dados e credenciais;
- loops, chamadas excessivas e custos inesperados;
- falhas de provedor e incompatibilidade de modelos;
- execução duplicada e efeitos externos ambíguos;
- perda ou corrupção de estado.

Requisitos:
- falhas de política bloqueiam a ação;
- efeitos externos não idempotentes não são repetidos cegamente;
- resultados externos ambíguos exigem reconciliação;
- checkpoints e backups permitem recuperação;
- deve ser possível interromper o agente e continuar a operação por procedimento manual documentado;
- incidentes relevantes devem preservar evidências sem propagar segredos.

## 9. Invariantes

1. Nenhum agente pode ampliar suas próprias permissões ou orçamento.
2. Ações externas de alto risco exigem autorização humana explícita.
3. Nenhum LLM é autoridade final sobre políticas, estado ou aprovação.
4. Toda operação relevante deve ser observável e correlacionável.
5. Justificativas devem ser operacionais e baseadas em evidências, sem exigir cadeia de pensamento privada.
6. Conhecimento essencial deve existir fora do contexto conversacional dos agentes.
7. Provedores devem ser substituíveis por interfaces e contratos, com validação de comportamento.
8. Limites de custo, tempo, chamadas e tentativas são obrigatórios.
9. Falhas de política interrompem a execução.
10. Efeitos externos ambíguos exigem reconciliação antes de retry.
11. Aprovações são vinculadas ao escopo e à versão/hash aprovados.
12. O sistema deve permitir intervenção, interrupção e recuperação humanas.

## 10. Critérios de aceite para futuras implementações

A adoção será demonstrada por evidências, não apenas por documentação:

1. Contratos de agentes e ferramentas identificam permissões e limites.
2. Testes provam que operações não autorizadas são bloqueadas.
3. Alteração de conteúdo/destino invalida a aprovação correspondente.
4. Eventos permitem correlacionar uma execução de ponta a ponta.
5. Logs não expõem segredos em cenários de teste.
6. Limites de orçamento interrompem loops e deixam diagnóstico.
7. Checkpoints permitem retomar sem duplicar efeitos.
8. Um provedor pode ser substituído seguindo contrato e testes de compatibilidade.
9. Procedimentos documentados permitem operação degradada e recuperação sem o agente original.
10. Um operador consegue explicar, a partir dos registros, por que uma ação foi permitida, bloqueada ou concluída.
11. Testes adversariais cobrem instruções maliciosas em conteúdo externo e tentativas de escalada de privilégio.
12. Cada integração externa possui evidência de homologação própria; documentação ou simulação não equivale a teste real.

## 11. Plano de adoção

1. Revisar este ADR contra os ADRs e contratos existentes, eliminando duplicações e conflitos.
2. Aprovar formalmente o ADR-023 e este ADR, mantendo o histórico de aprovação.
3. Inventariar agentes, ferramentas, permissões, orçamentos e ações externas existentes.
4. Mapear classificações de risco e gates humanos.
5. Definir esquema comum de eventos de auditoria e observabilidade.
6. Definir contratos operacionais de agentes e ferramentas.
7. Mapear lacunas de preservação de conhecimento e recuperação.
8. Incorporar requisitos ao backlog com critérios de aceite e testes.
9. Aplicar os mesmos princípios à camada de distribuição, respeitando sua separação do núcleo Biblr.
10. Implementar incrementalmente e registrar evidências de homologação.

## 12. Não objetivos

Este ADR:
- não exige aprovação humana para toda operação de baixo risco;
- não determina uma proporção fixa de trabalhadores humanos;
- não exige um framework multiagente específico;
- não exige armazenar cadeia de pensamento privada;
- não declara funcionalidades implementadas;
- não homologa provedores, agentes ou conectores;
- não substitui políticas de segurança, privacidade, direitos autorais ou termos das plataformas.

## 13. Consequências

### Positivas
- reduz dependência de um único agente ou provedor;
- preserva conhecimento operacional e arquitetural;
- torna decisões e falhas mais diagnosticáveis;
- limita loops e consumo inesperado;
- permite supervisão humana proporcional ao risco;
- fortalece continuidade e recuperação.

### Custos e trade-offs
- exige contratos, instrumentação e testes adicionais;
- aumenta o trabalho inicial de documentação e revisão;
- pode reduzir velocidade em operações de alto risco;
- requer manutenção de políticas, esquemas e evidências;
- portabilidade exige testes, pois modelos diferentes não são semanticamente idênticos.

## 14. Resultado esperado

O Biblr deve evoluir como sistema agêntico supervisionado, governável, observável, auditável, recuperável e portável.

A automação será considerada bem-sucedida não apenas pela produtividade, mas também pela capacidade humana de compreender, questionar, controlar, manter e evoluir os sistemas que dela dependem.
