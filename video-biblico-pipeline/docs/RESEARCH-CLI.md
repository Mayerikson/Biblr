# Research CLI

The research commands reuse the main Biblr SQLite database in the configured
workspace. They do not create a second database.

## 1. Initialize the research store

Initialization is automatic when a research command first opens the store:

```bat
python scripts\vbp.py research status
```

## 2. Ingest an authorized local document

Always choose an explicit root directory and a path relative to that root:

```bat
python scripts\vbp.py research ingest --root "D:\Biblr\fontes-autorizadas" --file "DSS001\documento.md"
```

The ingestion layer enforces the existing document size, path and format
controls. It creates deterministic evidence chunks and reconciles the source
without deleting evidence already protected by citations.

## 3. Search evidence

```bat
python scripts\vbp.py research search "manuscritos comunidade" --limit 10
```

Optionally filter by source:

```bat
python scripts\vbp.py research search "manuscritos" --source-id "src-..."
```

## 4. Build claims and assess evidence

First inspect the configured LLM limits and the evidence IDs returned by search.
The build command requires an explicit confirmation because it can consume the
LLM budget configured for the project:

```bat
python scripts\vbp.py research build --evidence "ev-..." --confirm-llm
```

Repeat `--evidence` for each evidence record to include. The operation reuses
the pipeline's `LLMClient` and shared `Budget`, persists claims/citations/
assessments through `KnowledgeBuilder`, and prints the budget report.

For deterministic offline integration tests, the command also accepts
`--fake-llm`; this selects the existing demo provider and does not call an
external model. The demo provider is not intended to produce useful research
claims.

Every assessment remains `PENDING_HUMAN`. Model output is not editorial
approval and must not be treated as verified fact without human review.

## 5. Inspect results

```bat
python scripts\vbp.py research claims --limit 50
python scripts\vbp.py research status
```

## Safety notes

- No research command publishes content or changes episode approval.
- Ingestion reads only the explicitly selected local file under the supplied
  root; it does not execute documents or access the network.
- The build command is the only subcommand here that invokes the LLM.
- Build requires `--confirm-llm`, unless `--fake-llm` is selected.
- Provider calls remain subject to the existing pipeline budget and provider
  configuration.

## 6. Exportar a fila de revisão humana

Gera um pacote JSON somente de leitura com fontes e afirmações ainda sem decisão
humana válida, incluindo decisões obsoletas (STALE_REVIEW), hashes, amostras
de evidência, citações e avaliações disponíveis:

```bat
python scripts\\vbp.py research review-queue --profile biblr-biblical --limit 100 --output workspace\\reports\\review-queue.json
```

O comando não chama LLM, não consulta a rede, não altera registros e não aprova
fontes ou afirmações. A decisão continua sendo registrada separadamente pelos
comandos review-source e review-claim. O limite é aplicado após filtrar
registros já revisados, para não esconder itens pendentes.

### Escopo editorial e compatibilidade

A fila aplica o perfil solicitado tanto às fontes quanto às evidências anexadas
às afirmações. Uma citação cujo documento de origem pertença a outro perfil não
é incluída no pacote de revisão. Isso protege o isolamento mesmo se houver uma
referência cruzada inconsistente no banco.

Afirmações antigas que não possuem `editorial_profile_id` são tratadas como
`biblr-biblical` para manter a compatibilidade com o corpus bíblico existente.
Essa regra não concede acesso a esses registros aos perfis History ou Science.


## 7. Execução técnica não significa liberação editorial

O comando `research run` informa separadamente:

- `execution_status`: resultado técnico da execução de pesquisa e avaliação;
- `editorial_release_status`: estado de liberação editorial;
- `release_eligible`: permanece `false` enquanto houver revisão humana pendente.

Mesmo quando `status` e `execution_status` forem `PASS`, o resultado significa
somente que a execução técnica concluiu com evidências e avaliações diretas.
Não significa que fontes foram verificadas, afirmações aprovadas ou roteiro
liberado. A liberação depende dos ledgers de revisão humana e dos gates do
manifesto do roteiro.
