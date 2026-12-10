# Biblr — Roadmap de Engenharia

Status: backlog inicial consolidado a partir dos documentos existentes; prioridades propostas, sujeitas à aprovação do owner.
Atualizado: 2026-12-07.
Regra: roadmap não declara funcionalidades implementadas. Cada entrega exige issue, critérios de aceite, evidência e PR.

## P0 — Governança e baseline confiável

- [ ] Auditar a main e registrar commit, ambiente, comandos, resultados e limitações.
- [ ] Reexecutar a suíte completa no clone atual; registrar contagem real de testes.
- [ ] Executar doctor, demo E2E e smoke tests aplicáveis.
- [ ] Atualizar HANDOFF, README e CHANGELOG com o estado observado.
- [ ] Aprovar e aplicar proteção da main (PR obrigatório, CI obrigatório, sem force-push/exclusão).
- [ ] Consolidar branches divergentes e arquivar ou excluir branches antigas somente após revisão individual.
- [ ] Aplicar a política de versionamento documentada em docs/VERSIONING.md.

Saída: baseline reproduzível, fluxo de integração protegido e continuidade confiável.

## P1 — Pesquisa e produção rastreáveis

- [ ] Auditar Research Store, contratos, ingestão, recuperação, claims, citations e workflow na main.
- [ ] Executar ingestão → recuperação → claim → citation → relatório em corpus pequeno e versionado.
- [ ] Confirmar localizadores verificáveis e tratamento explícito de ausência de evidência.
- [ ] Integrar o Knowledge Engine somente após confirmar código, testes e documentação no commit auditado.

## P1 — Editorial Intelligence

- [ ] Definir contrato versionado de avaliação editorial, separado de validação factual e revisão ética.
- [ ] Avaliar abertura, clareza, progressão, coerência, repetição, ritmo e adequação ao formato.
- [ ] Criar corpus positivo, negativo e ambíguo revisado pelo owner.
- [ ] Distinguir regras determinísticas, avaliação assistida por LLM e decisão humana.
- [ ] Registrar evidências por trecho, justificativa e limitações; nenhuma nota compensa falha factual, ética ou de direitos.

## P1 — Visual Intelligence

- [ ] Inventariar Bíblia Visual, seeds, presets, fichas e contratos existentes.
- [ ] Definir contrato versionado da Bíblia Visual por episódio.
- [ ] Relacionar cena, função narrativa, enquadramento, movimento motivado, referências e continuidade.
- [ ] Distinguir atributos observados, inferidos e aprovados.
- [ ] Criar Quality Gate por dimensão: PASS, WARN, FAIL, NOT_ASSESSED.
- [ ] Validar continuidade em episódio-piloto antes de automatizar correções.

## P1 — Model Intelligence e benchmark

- [ ] Definir benchmark versionado para extração de claims, citações, roteiro, revisão editorial e código.
- [ ] Registrar modelo, provedor, parâmetros, prompt, dataset, latência, erros, custo estimado e custo medido.
- [ ] Comparar modelos atuais antes de substituir qualquer provedor.
- [ ] Confirmar identidade, disponibilidade, documentação, API, preço, licença e política de dados de qualquer candidato não verificado.
- [ ] Promover modelos somente com benchmark reproduzível e aprovação do owner.

## P2 — Segurança operacional de agentes e ferramentas

- [ ] Inventariar permissões e pontos de execução.
- [ ] Definir capabilities explícitas por ferramenta/operação.
- [ ] Testar allowlist, limites, workspace confinado, redaction e kill switch.
- [ ] Separar leitura, escrita, execução externa e ações irreversíveis.
- [ ] Exigir aprovação específica para publicação e operações externas.
- [ ] Criar testes negativos para traversal, symlink escape, prompt injection em conteúdo recuperado e vazamento de segredos.

## P3 — Pesquisa experimental

- [ ] Manter registro de hipóteses, fontes, maturidade e resultados independentes.
- [ ] Comparar alternativas de memória/recuperação com o sistema atual em tarefas representativas.
- [ ] Avaliar custo, latência, reprodutibilidade, portabilidade e recuperação de evidências.
- [ ] Manter WSM e alternativas não verificadas em RESEARCH_ONLY até evidência suficiente.

## Critérios de entrada de trabalho

Toda issue deve conter problema, escopo, fora de escopo, dependências, critérios de aceite, estratégia de teste, risco e evidência esperada. Trabalho não priorizado não entra em implementação apenas por existir uma branch ou documento.

## Relação com outros documentos

- ROADMAP-INTELLIGENCE-EVOLUTION.md: roadmap de inteligência e produto.
- DECISIONS.md: decisões arquiteturais e seus estados.
- VERSIONING.md: versão do pacote e critérios de release.
- BRANCH-AUDIT.md: situação das branches na auditoria de 2026-12-07.

## Estratégia transversal — Evals e governança de IA

## Estratégia transversal — Evals e governança de IA

**Status:** diretriz aprovada para planejamento; piloto limitado ao Biblr. Não representa autorização para implantar uma plataforma corporativa nem declara capacidades implementadas.

### Objetivo
Adotar um método reutilizável para avaliar agentes e fluxos de IA com evidências, controlar regressões e tornar explícitos qualidade, custo, segurança e limites de autonomia. A avaliação deve acompanhar mudanças relevantes em modelos, prompts, harnesses, skills, ferramentas e arquitetura.

### Fase 1 — Piloto Biblr (sem ampliar o MVP audiovisual)
- [ ] Usar DSS001 como primeiro caso de referência, preservando roteiro, storyboard, fontes e decisões humanas aprovadas.
- [ ] Definir um conjunto pequeno e versionado de casos positivos, negativos e ambíguos.
- [ ] Estabelecer baseline reproduzível: modelo/provedor, parâmetros, prompts, versão do código, dataset e custo/latência quando disponíveis.
- [ ] Avaliar separadamente fidelidade factual e citações, coerência narrativa, qualidade documental, direção visual híbrida e integridade das fontes.
- [ ] Combinar verificações determinísticas, avaliação assistida por modelo e revisão humana; nenhum score isolado substitui o gate humano.
- [ ] Executar avaliações em mudanças relevantes e registrar comparação com baseline, limitações e decisão de aceitar/reverter.
- [ ] Integrar ao CI somente verificações estáveis, determinísticas e de baixo custo; avaliações subjetivas permanecem como relatório/revisão até calibração.

### Fase 2 — Padrão reutilizável
- [ ] Extrair apenas contratos, formato de resultados e práticas comprovadas no piloto.
- [ ] Definir esquema mínimo para tarefa, critério, evidência, resultado, versão, custo e decisão.
- [ ] Documentar como criar datasets sem dados sensíveis, como revisar amostras e como evitar contaminação do conjunto de avaliação.
- [ ] Não criar serviço central, dashboard ou framework próprio enquanto arquivos versionados e CI forem suficientes.

### Fase 3 — Expansão organizacional (fora do escopo do MVP Biblr)
- [ ] Avaliar pilotos independentes por departamento, cada um com seus próprios critérios, riscos e dados.
- [ ] Reutilizar os padrões aprovados, sem compartilhar datasets ou permissões automaticamente entre áreas.
- [ ] Exigir avaliação de segurança, privacidade, controle de acesso, auditoria, custo e responsável operacional antes de qualquer implantação corporativa.
- [ ] Submeter a expansão e eventual infraestrutura centralizada a uma decisão explícita do owner, baseada nos resultados dos pilotos.

### Regras de escopo
- Não abrir uma frente de produto nem atrasar a entrega do primeiro documentário.
- Não adicionar agentes, ferramentas ou serviços apenas para produzir métricas.
- Não tratar julgamento de LLM como verdade objetiva; registrar avaliador, rubrica, evidência e incerteza.
- Toda alteração relevante deve demonstrar benefício ou justificar claramente o risco aceito.
- Segurança, revisão humana e aprovação para ações externas permanecem independentes dos scores de qualidade.

**Critério de avanço:** só iniciar a Fase 2 após o piloto produzir resultados repetíveis e úteis no DSS001. A Fase 3 exige aprovação separada; não é compromisso de implementação.

## Adoção de ideias e otimização incremental

- Documento de adoção: [BIBLR-IDEAS-ADOPTION.md](BIBLR-IDEAS-ADOPTION.md).
- Decisão: preservar o MVP audiovisual e reutilizar Bounded Efficiency e Explainability & Observability existentes.
- P0: protocolo de decisão estruturada, evidências rastreáveis e baseline de avaliação.
- P1: experimentos controlados com Few-shot, raciocínio contrastante e Skills especializadas por etapa.
- P2: avaliar multiagentes, analytics pós-publicação e otimizações de renderer somente após evidência.
- DEFERRED: runtime multiagente, nova plataforma de observabilidade, orçamento/cache paralelos e publicação autônoma.
- Regra: nenhuma técnica entra em produção sem baseline, critérios de aceite, medição de custo/latência, evidência de ganho e plano de rollback.


## Execução no portfólio — 2027

- [ ] Proteger uma alocação-base de 7 horas semanais para Biblr, conforme o acordo de portfólio.
- [ ] Manter um único ciclo principal C0–C7 ativo até evidência de aceite ou bloqueio formal.
- [ ] Registrar diariamente plano, resultado, horas reais, evidência e impedimentos no check-in PEC.
- [ ] Revisar semanalmente progresso, horas planejadas versus realizadas e impacto de desvios.
- [ ] Encaminhar novas ideias para inbox; não ampliar escopo do MVP audiovisual antes da homologação do primeiro episódio.
- [ ] Após o MVP, validar serviço audiovisual pago com conversas de compradores, preço, custo de entrega e margem de contribuição.

Contrato comum: [Portfolio Execution Control (PIA)](https://github.com/Mayerikson/Portfolio-Intelligence-Agent/blob/main/docs/PORTFOLIO-EXECUTION-CONTROL.md). Compromissos específicos: [Portfolio Execution Commitments 2027](PORTFOLIO-EXECUTION-COMMITMENTS-2027.md).

**Gate de execução:** uma entrega só é concluída com evidência verificável; commits, prompts ou branches isolados não comprovam aceite audiovisual.

## Pós-MVP — avaliação de distribuição externa

A avaliação do OpenPost está registrada em [OPENPOST-ADOPTION-BOUNDARY.md](OPENPOST-ADOPTION-BOUNDARY.md). Ela permanece fora do caminho crítico C0–C7: Biblr continua responsável pela produção e pelo pacote editorial; OpenPost é apenas candidato externo para distribuição. Nenhuma instalação, conexão de conta ou publicação automática está autorizada.
