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

## 8. Capture one curated public URL

When a source register already identifies an exact institutional or academic URL,
prefer `ingest-url` over search discovery. It captures only the supplied URL,
uses the same public-address validation, redirect limit, timeout and 5 MiB cap
as web discovery, and stores the canonical URL, capture timestamp, content
SHA-256 and deterministic evidence chunks in the existing SQLite database.

The command performs **no LLM calls**. It requires explicit network confirmation
and leaves the source `UNVERIFIED`:

```bat
python scripts\\vbp.py research ingest-url --url "https://www.loc.gov/exhibits/scrolls/intr.html" --title "Scrolls from the Dead Sea: Introduction" --organization "Library of Congress" --confirm-network
```

Optional metadata: `--author`, `--organization`, and `--published-at`.
Select an active editorial profile with `--profile`; draft profiles are rejected.
The operation is idempotent for the same canonical URL and captured content.
A changed page produces a different source identity and new evidence hash.

The output includes `source_id`, `evidence_ids`, `canonical_url`,
`content_sha256`, `verification_status`, and `llm_calls=0`. Preserve those
IDs in the episode's research log. Re-run `research status` and
`research search` to inspect the captured material.

### DSS001 curated capture sequence

Run these one at a time from `video-biblico-pipeline` on Windows CMD. Each
command contacts only its explicit public URL and does not invoke an LLM:

```bat
python scripts\\vbp.py research ingest-url --url "https://www.loc.gov/exhibits/scrolls/intr.html" --title "Scrolls from the Dead Sea: Introduction" --organization "Library of Congress" --confirm-network
python scripts\\vbp.py research ingest-url --url "https://academic.oup.com/edited-volume/62249/chapter-abstract/551366799" --title "Dead Sea Scrolls" --author "James C. VanderKam" --organization "Oxford Research Encyclopedia of Religion" --published-at "2025-04-16" --confirm-network
python scripts\\vbp.py research ingest-url --url "https://academic.oup.com/edited-volume/62249/chapter-abstract/551359071" --title "Archaeology of Qumran and the Dead Sea Scrolls" --author "Jodi Magness" --organization "Oxford Research Encyclopedia of Religion" --published-at "2024-10-23" --confirm-network
python scripts\\vbp.py research ingest-url --url "https://journals.sagepub.com/doi/full/10.1177/1476993X231185789" --title "A History of Research on the Aramaic Dead Sea Scrolls" --author "Robert E. Jones" --organization "Journal for the Study of the Pseudepigrapha" --published-at "2023-07-25" --confirm-network
python scripts\\vbp.py research ingest-url --url "https://dss.collections.imj.org.il/" --title "The Digital Dead Sea Scrolls" --organization "The Israel Museum, Jerusalem" --confirm-network
python scripts\\vbp.py research ingest-url --url "https://www.imj.org.il/en/node/6594533" --title "Conserving the Great Isaiah Scroll: What We Know — and What We Still Don’t" --author "Hasia Rimon" --organization "The Israel Museum, Jerusalem" --confirm-network
```

**Access limitation:** the Oxford Research Encyclopedia URLs above expose
abstract/metadata pages when full text is restricted. Ingesting an abstract
does not create evidence for claims that require the inaccessible chapter.
Record the captured scope accurately; obtain authorized full text before using
chapter-level arguments. The Jones article is open access. The Israel Museum
digital collection is primary-object context, not a substitute for scholarly
interpretation.

After capture:

```bat
python scripts\\vbp.py research status
python scripts\\vbp.py research search "Dead Sea Scrolls Qumran caves" --profile biblr-biblical --match any --limit 30
python scripts\\vbp.py research review-queue --profile biblr-biblical --limit 100 --output workspace\\reports\\DSS001-review-queue.json
```

Only after inspecting the source itself should a reviewer record
`research review-source`. Only after checking a specific claim against its
actual excerpt and locator should a reviewer record `research review-claim`.
Do not bulk-mark the six sources or all generated claims as approved.

## 9. Capture a curated manifest of public URLs

For a source register with several known URLs, use one JSON manifest instead
of issuing repeated commands. The entire manifest is validated before the first
HTTP request. Capture then runs sequentially, isolates individual failures,
preserves successful records, and returns the manifest SHA-256 plus each
source key and its generated IDs.

```bat
python scripts\\vbp.py research ingest-manifest --file "docs\\episodes\\DSS001\\research\\SOURCE-MANIFEST.json" --confirm-network --output "workspace\\reports\\DSS001-capture.json"
```

Manifest contract:

- UTF-8 JSON, `schema_version: 1`, one active `editorial_profile_id`, and
  1–20 source entries (maximum file size 256 KiB).
- Each entry requires a unique `source_key`, an explicit public HTTP(S) `url`,
  and a bibliographic `title`. Optional fields: `author`, `organization`,
  and `published_at`.
- Unknown fields, duplicate source keys/URLs, credentials in URLs, invalid
  schemes, draft profiles, malformed metadata and oversized manifests are
  rejected before network access begins.
- Every URL still passes the shared SSRF/public-address, redirect, timeout,
  content-type and 5 MiB response checks.
- The command makes no LLM calls. A partial failure returns `PARTIAL` and a
  nonzero exit code while retaining successful captures; all failures return
  `BLOCKED`. Re-running unchanged URLs/content returns the same IDs and
  `already_ingested=true`.
- Every source remains `UNVERIFIED`; the manifest command does not review,
  approve, or release any source or claim.
- Optional `--output` saves the complete source-key-to-ID mapping as JSON.
  Existing reports are protected by default; use `--overwrite` only when
  intentionally replacing the selected report. The report path cannot equal
  the input manifest path.

Use `research ingest-url` for a single source or an isolated retry. Do not
repeat individual URL commands after a successful manifest run unless the
source content changed or a specific failed entry needs retrying.
