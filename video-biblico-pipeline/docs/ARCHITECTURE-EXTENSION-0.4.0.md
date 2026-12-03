# Extensão arquitetural 0.4.0 — Evidências, qualidade editorial e segurança

**Status:** proposta técnica documentada; implementação de código ainda não iniciada
**Base analisada:** ZIP Biblr baseline de 02/12/2026 e ZIP Batente-Harness-main fornecido pelo owner
**Regra de integração:** incremental, local-first, sem substituir módulos existentes e sem alterações diretas na `main`.

## 1. Objetivo

Evoluir o Biblr 0.4.0 com pesquisa rastreável, recuperação de contexto (RAG), observabilidade de ponta a ponta, avaliação editorial em três dimensões e proteção do workspace. A integração aproveita padrões arquiteturais observados no Batente-Harness, mas não importa sua aplicação Django, banco EpochDB, infraestrutura multi-tenant ou runtime de agentes.

O resultado pretendido é um pipeline em que afirmações factuais do roteiro possam ser ligadas às fontes que as sustentam, cada etapa tenha custo e execução observáveis, arquivos sejam processados dentro de limites explícitos e o conteúdo passe por avaliação de qualidade, credibilidade e ética antes da aprovação humana.

## 2. Auditoria de capacidades existentes no Biblr

A inspeção do código do ZIP identificou capacidades que devem ser reutilizadas, não duplicadas:

| Área | Implementação existente | Decisão |
|---|---|---|
| Eventos e rastreamento | `vbp/obs.py`: `run_id`, eventos JSONL, sinks, spans, métricas e redação de segredos | Estender os eventos e métricas existentes; não criar outro observability service |
| Limites e custos | `vbp/budget.py`: limites de chamadas, tokens estimados, custo BRL, tentativas, cenas e tempo | Reutilizar `Budget`; separar custos estimados de valores efetivamente medidos |
| Procedência de mídia | `vbp/asset_registry.py` e `vbp/assets.py`: origem, licença, hash e validação de assets | Manter como registro de mídia; não confundir com fontes que sustentam afirmações editoriais |
| Compliance | `vbp/compliance.py`: checklist, evidências e aprovação vinculada ao hash | Ampliar os checks editoriais sem substituir o contrato atual |
| Aprovação humana | `vbp/approval.py`: aprovação/rejeição ligada ao hash do roteiro e storyboard | Preservar como gate obrigatório |
| Pacote de evidências | `vbp/evidence.py`: bundle limitado, manifesto e exclusão de segredos/bancos | Reutilizar para empacotar evidências de episódio; não tratar o bundle como mecanismo RAG |
| Validação de roteiro | `vbp/script.py`: estrutura, duração, referências bíblicas, CTA/POV e lista de frases proibidas | Evoluir para checks explicáveis e separação entre qualidade, credibilidade e ética |
| Governança | `docs/COGNITIVE-GOVERNANCE.md`, `prompts/revisao.md` e `prompts/platform-policy-review.md` | Consolidar regras editoriais e de risco em contratos verificáveis |

### Lacunas confirmadas na cópia analisada

- Não foi identificado um registro estruturado de fontes externas ligado a afirmações individuais do roteiro. As referências bíblicas e o registro de licenças de assets não substituem esse recurso.
- Não foi identificado um pipeline RAG de ingestão, chunking, recuperação, reranking e avaliação de recuperação.
- A observabilidade e o orçamento já existem, mas a cobertura de métricas específicas de pesquisa, citações, avaliação editorial e operações de arquivos ainda precisa ser especificada.
- Há validações de caminho em `asset_registry.py` e limites no pacote de evidências, mas não foi identificado um sandbox comum que imponha a raiz autorizada a todas as operações de arquivo.
- A validação de roteiro contém bloqueios determinísticos contra algumas iscas, mas ainda não implementa uma avaliação formal, separada, de qualidade, credibilidade e ética.

## 3. Arquitetura proposta

```mermaid
flowchart TD
    A[Pauta e perfil editorial] --> B[Pesquisa e ingestão autorizada]
    B --> C[Registro de fontes + documentos + hashes]
    C --> D[Chunking e índice local]
    D --> E[Recuperação lexical / semântica]
    E --> F[Contexto com referências de origem]
    F --> G[Roteiro com IDs de afirmações e citações]
    G --> H[Content Quality Gate]
    H -->|Revisar / bloquear| G
    H -->|Checks concluídos| I[Revisão humana]
    I --> J[Storyboard, assets e produção]
    J --> K[Render e pacote de evidências]
    K --> L[Compliance e aprovação de publicação]

    O[Observer + Budget] -. mede .-> B
    O -. mede .-> D
    O -. mede .-> E
    O -. mede .-> G
    O -. mede .-> H
    S[Workspace Sandbox] -. limita arquivos .-> B
    S -. limita arquivos .-> J
    S -. limita arquivos .-> K
```

A arquitetura continua local-first e orientada a contratos. O RAG é um serviço interno do pipeline, não um agente autônomo com permissão para publicar, comprar, apagar ou alterar configurações.

## 4. RAG com fontes rastreáveis

### 4.1 Registro de fontes

Criar um contrato versionado próprio para fontes editoriais, separado de `assets_registry.json`. Cada fonte deve registrar, quando disponível:

- `source_id` estável e `schema_version`;
- título, autor ou organização responsável;
- URL canônica e tipo de fonte;
- data de publicação e data/hora de acesso;
- página, seção, capítulo, timestamp ou outro localizador;
- trecho utilizado e hash do conteúdo capturado;
- idioma, observações e estado de verificação;
- relação com uma ou mais afirmações (`claim_id`) do roteiro.

Não inventar metadados ausentes. Fonte sem autor, data ou paginação deve permanecer com o campo ausente e uma nota de limitação, em vez de receber valores inferidos.

### 4.2 Ingestão e recuperação

1. Aceitar documentos locais e URLs explicitamente autorizadas pelo fluxo de pesquisa.
2. Validar tipo, tamanho, extensão real e origem antes da extração.
3. Extrair texto preservando páginas/seções e metadados de localização.
4. Dividir em chunks determinísticos, com sobreposição configurável e referência ao documento original.
5. Começar com recuperação lexical local (SQLite FTS5, se compatível com o ambiente) e interface de backend substituível.
6. Adicionar embeddings/recuperação semântica somente após benchmark local demonstrar ganho relevante e custo/armazenamento aceitáveis.
7. Aplicar reranking opcional e registrar quais resultados entraram no contexto final.

Não adotar EpochDB, ChromaDB, pgvector, Neo4j ou o banco multi-tenant do Harness como dependências do MVP. O projeto Harness demonstra padrões úteis de chunking, proveniência, recuperação e avaliação; a implementação do Biblr deve respeitar seu stack Python/SQLite atual.

### 4.3 Citações por afirmação

O roteiro deve permitir identificar afirmações factuais e associar cada uma a uma ou mais fontes. A referência precisa apontar para um trecho/localizador verificável, não apenas para a URL geral. A validação deve detectar afirmações factuais sem suporte, citações que não correspondem ao trecho e fontes inacessíveis ou não verificadas.

A presença de uma citação não prova que a afirmação está correta. A revisão humana continua responsável por conferir contexto, interpretação, tradução, atualidade e confiabilidade da fonte.

### 4.4 Avaliação do RAG

Criar corpus de avaliação pequeno, versionado e reproduzível, sem depender de APIs pagas. Medir pelo menos:

- Recall@k e MRR para consultas com fontes esperadas;
- precisão de atribuição da fonte e do localizador;
- taxa de afirmações sem fonte;
- taxa de citações que não sustentam a afirmação;
- latência e custo por consulta.

O RAG não deve ser considerado pronto apenas porque retorna chunks. A aprovação depende da qualidade da recuperação e da fidelidade das citações.

## 5. Observabilidade e custos

Reutilizar `Observer` e `Budget`. Acrescentar eventos/métricas para:

- fontes consultadas, documentos ingeridos, chunks indexados e recuperados;
- consultas, backend utilizado, latência, quantidade de resultados e reranking;
- afirmações extraídas, afirmações com suporte e pendências de citação;
- resultados do Content Quality Gate por dimensão;
- arquivos lidos, criados, rejeitados e tamanho total processado;
- custo estimado versus custo efetivamente informado pelo provedor.

Não registrar texto integral de documentos privados por padrão. Registrar IDs, hashes, localizadores e metadados mínimos; conteúdo só poderá ser incluído em evidências quando necessário e permitido. A redação de segredos existente deve permanecer ativa.

## 6. Content Quality Gate — três dimensões independentes

O Gate será uma etapa explicável entre a geração do roteiro e a aprovação humana. Não deve ser reduzido a uma pontuação única opaca.

### 6.1 Qualidade

Avaliar estrutura, clareza, coerência, ritmo, repetição, contribuição de cada seção, adequação ao formato, duração estimada e qualidade do gancho/CTA. O objetivo é conteúdo envolvente e útil, não retenção a qualquer custo.

### 6.2 Credibilidade

Avaliar suporte das afirmações, correspondência entre citação e fonte, contexto, atualidade, distinção entre fato e interpretação, atribuições, números, datas e incertezas. Afirmações importantes sem fonte adequada devem ser marcadas para correção ou revisão humana.

### 6.3 Ética

Detectar e sinalizar, com evidências, padrões como:

- medo ou ameaça inventados para induzir consumo ou permanência;
- urgência artificial, culpa ou pressão para compartilhar;
- promessa infundada de cura, prosperidade, proteção ou resultado;
- exploração de luto, doença, vulnerabilidade, insegurança ou crença;
- falsa autoridade, depoimento ou estudo;
- título/thumbnail que prometem algo que o vídeo não entrega;
- ocultação deliberada de informação essencial para manter dependência.

Curiosidade, suspense, emoção, storytelling e títulos fortes não são automaticamente antiéticos. O Gate deve avaliar contexto e intenção observável, apontar o trecho e explicar o motivo; casos ambíguos seguem para revisão humana. Não inferir intenção psicológica do autor como fato.

### 6.4 Saída do Gate

Cada check deve produzir `status` (`PASS`, `REVIEW`, `FAIL` ou `NOT_RUN`), regra aplicada, trecho/artefato afetado, justificativa e evidência. Regras determinísticas podem bloquear violações claras. Avaliações feitas por LLM são recomendações sujeitas a revisão e não podem, sozinhas, conceder aprovação final.

O Gate não substitui `vbp.approval` nem `vbp.compliance`. A aprovação humana permanece obrigatória e vinculada ao hash dos artefatos.

## 7. Sandbox e gestão segura de arquivos

Criar uma fronteira comum de filesystem para operações de ingestão, extração, geração, cache e empacotamento. Requisitos mínimos:

- resolver caminhos e exigir que permaneçam sob a raiz autorizada do workspace/episódio;
- rejeitar caminhos absolutos, `..`, traversal por symlink e escapes após `resolve()`;
- usar allowlist de extensões e validar MIME/conteúdo quando aplicável;
- limitar tamanho individual, tamanho total, quantidade de arquivos e profundidade de diretórios;
- proteger extração de ZIP contra Zip Slip, arquivos especiais e bombas de descompressão;
- escrever primeiro em diretório temporário controlado e mover atomicamente após validação;
- não executar arquivos baixados nem plugins não confiáveis;
- manter segredos, tokens, bancos e configurações locais fora dos bundles e do Git;
- registrar rejeições e motivos no Observer, sem incluir conteúdo sensível.

A validação atual em `asset_registry.py` é uma boa base para caminhos relativos, mas não cobre sozinha todas as operações do pipeline. O novo serviço deve ser introduzido por etapas e chamado pelos pontos de entrada de arquivo existentes.

## 8. Relação com o Batente-Harness

Padrões conceituais aproveitáveis após adaptação:

- contratos de backend desacoplados do mecanismo de armazenamento;
- chunks com referência ao documento, página/seção e localizador;
- recuperação lexical/semântica e reranking avaliáveis;
- logs de consulta e métricas de recuperação;
- isolamento de dados, limites de ingestão e tratamento explícito de erros;
- governança com trilha de auditoria e revisão humana.

Não copiar módulos ou dependências do Harness nesta etapa. O ZIP contém licença AGPL-3.0; qualquer reutilização literal de código exige análise de compatibilidade de licença e obrigações de distribuição. Esta proposta reaproveita conceitos arquiteturais, não código-fonte.

## 9. Plano de implementação incremental

| Ordem | Entrega | Critério de conclusão |
|---|---|---|
| 0.4.0-A | Contratos de fonte, afirmação e citação | JSON versionado, validação determinística e testes |
| 0.4.0-B | Ingestão e recuperação lexical local | Importação segura, chunks com localizadores e Recall@k medido |
| 0.4.0-C | Citações no roteiro | Afirmações ligadas a trechos; relatório de pendências e revisão humana |
| 0.4.0-D | Content Quality Gate | Três dimensões separadas, resultados explicáveis e casos de teste positivos/negativos |
| 0.4.0-E | Métricas ampliadas | Observer/Budget registram pesquisa, qualidade, arquivos e custos sem duplicar infraestrutura |
| 0.4.0-F | Workspace sandbox | Testes contra traversal, symlink, Zip Slip, excesso de tamanho e tipos proibidos |
| 0.4.0-G | Integração E2E | Demo offline ponta a ponta, DRY_RUN, sem credenciais nem chamadas pagas |

Cada entrega deve ter testes unitários, regressão dos 85 testes do baseline e atualização de `HANDOFF.md`, `CHANGELOG.md` e documentação. Não alterar a `main` diretamente; trabalhar em branch dedicada e Pull Request.

## 10. Fora do escopo imediato

- Agentes autônomos com capacidade de executar ações externas.
- Banco vetorial remoto obrigatório ou infraestrutura Django/PostgreSQL/Redis.
- Multi-tenancy empresarial.
- Publicação automática sem aprovação humana.
- Treinamento de modelo próprio.
- Scoring psicológico de espectadores ou otimização para criar dependência.
- Classificação ética automática como verdade absoluta.

## 11. Critérios de aceite do marco

O marco só será considerado concluído quando:

1. Uma afirmação factual do roteiro puder ser rastreada até um trecho/localizador de fonte.
2. O sistema identificar afirmações sem suporte e citações inválidas.
3. A recuperação tiver corpus e métricas de avaliação reproduzíveis.
4. O Gate emitir resultados separados para qualidade, credibilidade e ética.
5. Sinalizações éticas forem explicáveis e casos ambíguos forem encaminhados a uma pessoa.
6. Operações de arquivo permanecerem confinadas ao workspace e respeitarem limites testados.
7. Observer e Budget registrarem métricas sem duplicar os módulos existentes.
8. Os testes offline e a demo DRY_RUN passarem sem chamadas pagas.
9. A aprovação humana existente continuar obrigatória e vinculada ao hash.

**Estado desta entrega documental:** arquitetura especificada; nenhum código de produção foi alterado ou declarado implementado.


## 12. Diretriz transversal — Perennial Adaptive Enterprise

A arquitetura 0.4.0 deve ser lida em conjunto com `BIBLR-PERENNIAL-ADAPTIVE-ENTERPRISE.md` e ADR-018 (`ACEITA`). A diretriz não substitui as entregas de evidências, RAG, Content Quality Gate e sandbox; estabelece critérios transversais para sua evolução.

### Requisitos transversais

- Contratos de fonte, afirmação, citação e eventos devem ser versionados e exportáveis.
- Backends de recuperação, armazenamento e provedores devem ser substituíveis por interfaces testáveis; não introduzir abstrações sem caso de uso.
- Métricas devem alimentar Observer e Budget existentes, distinguindo observado, estimado e desconhecido.
- Decisões de ingestão, recuperação, avaliação e mudanças de backend devem produzir evidências e registros auditáveis.
- Experimentos de recuperação, embeddings ou reranking devem ser isolados e avaliados contra corpus e baseline versionados.
- Migrações de banco ou armazenamento devem possuir exportação, reconciliação, restauração isolada e rollback.
- Nenhum resultado de LLM pode aprovar conteúdo, alterar política editorial ou autorizar publicação sozinho.

### Sequenciamento

A ordem 0.4.0-A a 0.4.0-G permanece válida. Antes de adicionar tecnologia ou infraestrutura, cada etapa deve registrar: contrato afetado, dependência introduzida, alternativa de saída, impacto nos dados, custo, risco, benchmark e plano de reversão.

A diretriz PEA não antecipa cloud, multi-cloud, banco vetorial remoto ou treinamento de modelos. O primeiro caminho continua local-first e determinístico, com adoção de novas tecnologias somente após evidência de benefício.
