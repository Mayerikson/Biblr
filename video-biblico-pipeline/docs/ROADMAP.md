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
