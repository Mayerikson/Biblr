# BIBLR — PERENNIAL ADAPTIVE ENTERPRISE

*Uma empresa construída para evoluir, aprender, transformar-se e permanecer relevante.*

**Status:** princípio empresarial e diretriz arquitetural ACEITOS pelo owner
**Escopo:** documentação e governança; nenhuma capacidade operacional nova é declarada implementada.

## 1. Declaração fundamental

O Biblr não deve depender de um produto, mercado, linguagem, fornecedor, infraestrutura, plataforma de armazenamento ou modelo de inteligência artificial específico.

Sua principal vantagem competitiva deverá ser a capacidade de identificar mudanças, adquirir conhecimento, reorganizar recursos, substituir tecnologias e desenvolver novos modelos de negócio continuamente.

**A tecnologia é substituível. O conhecimento é acumulativo. A capacidade de adaptação é permanente.**

Não construiremos apenas uma empresa com agentes de IA trabalhando para ela. Construiremos uma empresa cuja estrutura seja capaz de aprender com sua operação, identificar quando precisa mudar e preparar essa transformação sem depender de reconstruções constantes.

Esta diretriz é obrigatória para decisões empresariais e arquiteturais. Ela não autoriza mudanças de escopo, custos, publicação ou autonomia operacional sem os gates de aprovação existentes.

## 2. O que significa perenidade

Perenidade não significa manter eternamente o mesmo produto, stack, mercado ou processo. Significa preservar a capacidade institucional de continuar criando valor mesmo quando esses elementos deixam de ser adequados.

O Biblr deverá ser capaz de:

1. **Perceber:** detectar mudanças em tecnologia, mercado, audiência, custos, riscos, políticas e desempenho.
2. **Aprender:** transformar resultados, erros, incidentes, experimentos e feedback em conhecimento institucional rastreável.
3. **Decidir:** comparar alternativas com evidências, custos, riscos, reversibilidade e impacto estratégico.
4. **Adaptar:** substituir componentes, fornecedores, plataformas, processos ou ofertas sem reconstruir todo o sistema.
5. **Validar:** testar mudanças em ambiente isolado, com critérios de aceitação e comparação com a linha de base.
6. **Preservar:** manter dados, histórico, contratos, proveniência, decisões e capacidade de recuperação durante transições.

## 3. Princípios obrigatórios

### 3.1 Independência tecnológica
- Nenhum fornecedor, modelo, API, linguagem, banco, renderer, nuvem ou plataforma poderá ser uma dependência estratégica irremovível por acidente.
- Integrações externas devem ficar atrás de contratos explícitos e adaptadores quando houver benefício proporcional ao custo.
- Formatos de dados e exportação devem evitar aprisionamento proprietário sempre que tecnicamente viável.
- Uma alternativa só é substituível quando houver testes de compatibilidade, migração e operação.
- Tecnologias específicas são permitidas quando sua vantagem for demonstrada e o custo de saída estiver documentado.

### 3.2 Conhecimento institucional acumulativo
- Decisões relevantes registram contexto, alternativas, evidências, trade-offs, riscos, aprovador e condição de revisão.
- Eventos operacionais permanecem append-only; correções geram novos eventos ou registros versionados, sem apagar o histórico.
- Falhas e incidentes produzem diagnóstico, causa confirmada ou hipótese identificada, ação corretiva e teste de prevenção quando aplicável.
- Conhecimento deve ser armazenado em formatos documentados, versionados e exportáveis.
- A memória institucional não depende exclusivamente do contexto de uma pessoa, agente, fornecedor ou conversa.

### 3.3 Adaptabilidade de produto e negócio
- O pipeline audiovisual bíblico é o foco inicial, não uma limitação permanente.
- Novos públicos, formatos, produtos, serviços, canais e receitas podem ser avaliados sem presumir adoção.
- Regras específicas de um segmento devem permanecer separadas do núcleo genérico quando isso reduzir acoplamento.
- Mudanças de mercado iniciam avaliação estratégica; não provocam pivôs automáticos.
- Um pivô exige hipótese, evidência, impacto, custo, risco, plano reversível e critério de sucesso.

### 3.4 Portabilidade de dados e infraestrutura
- Dados críticos devem possuir formatos, esquemas, versões, políticas de exportação e restauração documentados.
- Migrações de armazenamento, banco, nuvem ou plataforma preservam integridade, proveniência, permissões e histórico.
- Estratégias híbridas/local-first podem combinar recursos locais e externos, sem tornar a nuvem obrigatória.
- Backups devem ser verificáveis; restaurações devem ser testadas em destino isolado.
- Uma migração exige reconciliação, testes e plano de rollback; copiar arquivos não basta.

### 3.5 Aprendizado operacional mensurável
- Cada etapa relevante emite eventos e métricas compatíveis com a observabilidade existente.
- Medições distinguem valores observados, estimados e desconhecidos.
- Recomendações automatizadas apresentam evidências, limites, incertezas e impacto esperado.
- Resultados são comparados com uma linha de base; uma execução isolada não prova melhoria.
- Machine Learning só deve ser introduzido quando houver dados adequados, benchmark, ganho demonstrável e custo de manutenção aceitável.

### 3.6 Mudança segura e reversível
- Mudanças são incrementais, testáveis, rastreáveis e reversíveis sempre que possível.
- Experimentos ocorrem em workspace, branch, ambiente ou conjunto de dados isolado.
- Produção, publicação externa, despesas, credenciais, permissões, exclusão de dados ou regras editoriais exigem autorização explícita.
- A automação pode detectar, explicar, recomendar e preparar mudanças; não pode conceder a si mesma permissões.
- Toda mudança possui critérios de aceitação e procedimento de recuperação.

## 4. Arquitetura empresarial em camadas

| Camada | Responsabilidade | Regra de evolução |
|---|---|---|
| Estratégia e portfólio | Mercados, públicos, ofertas, hipóteses e recursos | Revisão baseada em evidências; pivôs aprovados pelo owner |
| Conhecimento institucional | Decisões, eventos, incidentes, experimentos, fontes e lições | Histórico versionado, rastreável e exportável |
| Domínio e contratos | Episódios, conteúdo, qualidade, direitos, aprovação e publicação | Contratos explícitos e compatibilidade versionada |
| Orquestração | Etapas, gates, retries e recuperação | Fluxos substituíveis sem duplicar responsabilidades |
| Adaptadores e plugins | LLM, TTS, imagens, renderers, armazenamento e plataformas | Interfaces, allowlists, testes e fallback controlado |
| Dados e armazenamento | SQLite atual, arquivos, backups e alternativas futuras | Portabilidade, integridade, migração e rollback |
| Infraestrutura | Local, híbrida e serviços opcionais de nuvem | Independência operacional e custo de saída conhecido |
| Governança e segurança | Identidade, permissões, auditoria, custos e aprovação | Menor privilégio, controles verificáveis e trilha de auditoria |

Esta é uma visão-alvo, não uma afirmação de que todas as camadas já existam como módulos independentes.

## 5. Ciclo institucional de adaptação

1. **Sinal:** evento, métrica, incidente, feedback ou mudança externa é identificado.
2. **Registro:** recebe origem, data, escopo, evidência e grau de confiança.
3. **Análise:** avalia impacto, recorrência, custo, risco e alternativas.
4. **Proposta:** registra hipótese, benefício esperado, trade-offs e plano de reversão.
5. **Autorização:** responsável aprova, rejeita ou solicita evidências adicionais.
6. **Experimento:** mudança é testada isoladamente, dentro de limites explícitos.
7. **Avaliação:** resultados são comparados com critérios e baseline.
8. **Decisão:** adotar, iterar, reverter ou arquivar.
9. **Aprendizado:** decisão e resultado entram na memória institucional.

Nem toda anomalia deve virar mudança. Diagnóstico precede correção; evidência precede expansão.

## 6. Relação com módulos existentes

Esta diretriz amplia a arquitetura; não a substitui.

- `vbp/obs.py`: observabilidade operacional; estender antes de criar outro serviço de métricas.
- `vbp/budget.py`: limites explícitos de custo e tentativas; nenhuma automação pode contorná-los.
- `vbp/state.py`: persistência atual; preservar eventos append-only, idempotência e integridade.
- `vbp/approval.py` e `vbp/compliance.py`: gates humanos e editoriais; não substituíveis por decisão exclusiva de LLM.
- `vbp/asset_registry.py` e `vbp/evidence.py`: procedência, evidências e integridade.
- Engine Registry: FFmpeg permanece renderer padrão até alternativa demonstrar superioridade em avaliação controlada.
- Backup Manager: preservar SHA-256, integridade SQLite e restauração isolada.

Auditar a implementação antes de criar módulos. Não criar Observer, Budget, memória, registry, aprovação, backup ou configuração paralelos sem ADR que demonstre a lacuna.

## 7. Governança de autonomia

| Nível | Capacidade | Permissão |
|---|---|---|
| 0 — Observar | Coletar métricas e registrar eventos permitidos | Automática dentro das permissões existentes |
| 1 — Analisar | Detectar padrões, falhas e oportunidades | Automática, com evidências e incertezas |
| 2 — Recomendar | Comparar opções e preparar plano | Automática; recomendação não é execução |
| 3 — Experimentar | Testar mudança isolada e reversível | Exige política e autorização prévia compatíveis |
| 4 — Alterar operação | Migrar, trocar fornecedor ou mudar configuração operacional | Aprovação explícita do owner |
| 5 — Alterar negócio ou risco | Pivotar mercado, oferta, preço, compromissos, publicação ou gastos | Decisão humana explícita e documentada |

Nenhum agente pode elevar seu próprio nível de autonomia. A autorização deve ser específica, limitada, auditável e revogável.

## 8. Critérios para tecnologias e pivôs

Toda proposta material avalia: problema e evidência; benefício e métrica de sucesso; custo total; dependência e custo de saída; interoperabilidade e portabilidade; segurança, privacidade, direitos e conformidade; impacto reputacional; compatibilidade com contratos e histórico; teste, rollback e recuperação; aprovações necessárias.

Não adotar tecnologia por novidade, popularidade ou promessa de autonomia.

## 9. Roadmap PEA

| Ordem | Entrega | Critério de aceite |
|---|---|---|
| PEA-01 | Constituição e governança documental | Princípios registrados e referenciados |
| PEA-02 | Inventário de dependências e contratos | Fornecedores, formatos, acoplamentos, exportação e riscos identificados |
| PEA-03 | Memória institucional mínima | Decisões, incidentes e experimentos versionados, pesquisáveis e exportáveis |
| PEA-04 | Observabilidade de aprendizado | Métricas com proveniência e distinção observado/estimado |
| PEA-05 | Laboratório de experimentos | Isolamento, baseline, comparação e rollback |
| PEA-06 | Portabilidade validada | Exportação, migração e restauração testadas |
| PEA-07 | Recomendações adaptativas | Recomendações explicáveis, avaliadas e aprovadas |
| PEA-08 | Revisão estratégica recorrente | Mudanças avaliadas com evidências e decisão humana |

PEA-02 em diante depende de inspeção do código e priorização do owner. Nenhuma fase é considerada implementada apenas por estar documentada.

## 10. Não objetivos e salvaguardas

Esta diretriz não significa construir arquitetura distribuída ou multi-cloud antecipadamente; adicionar Kubernetes, Kafka, Airflow, banco vetorial remoto ou frameworks de agentes por antecipação; treinar modelos próprios sem benchmark; permitir autoalteração irrestrita; automatizar pivôs, gastos, publicação ou exclusão de dados; sacrificar fidelidade bíblica, ética, privacidade ou aprovação humana; ou abandonar o MVP audiovisual antes de validar sua proposta de valor.

## 11. Critério de conformidade

Uma mudança material responde:
1. Qual capacidade melhora: percepção, aprendizado, decisão, adaptação, validação ou preservação?
2. Qual contrato e módulo existente será reutilizado?
3. Qual dependência nova é introduzida e como poderá ser substituída?
4. Como dados e histórico serão exportados e recuperados?
5. Como a mudança será medida, testada e revertida?
6. Qual nível de autonomia está envolvido e quem aprova?
7. Quais invariantes existentes permanecem preservados?

Se essas perguntas não puderem ser respondidas, a mudança não está pronta para implementação.

---

**Diretriz final:** o Biblr não será definido pela ferramenta que utiliza hoje, mas pela capacidade de continuar aprendendo, entregando valor e se transformando quando o ambiente mudar.

**A tecnologia é substituível. O conhecimento é acumulativo. A capacidade de adaptação é permanente.**
