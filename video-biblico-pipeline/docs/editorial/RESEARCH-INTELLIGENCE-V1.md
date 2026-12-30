# Research Intelligence V1 — operação e limites

## Objetivo

Transformar o Research Store em um fluxo controlado de pesquisa assistida por IA: planejar consultas, descobrir fontes públicas, capturar documentos, persistir evidências, extrair e avaliar afirmações e fornecer contexto rastreável para a elaboração do roteiro.

A implementação V1 já conecta pesquisa, evidência e roteiro por meio do comando integrado `research run` e de uma integração opt-in no estágio `ROTEIRO`. Isso torna o fluxo executável em uma operação delimitada, mas **não o torna autônomo nem editorialmente aprovado**.

## Perfis editoriais

Liste os perfis:

```bash
python scripts/vbp.py research profiles
```

Estado atual:
- `biblr-biblical`: ativo e único perfil liberado para ingestão/roteiro.
- `biblr-history`: template em draft.
- `biblr-science`: template em draft.

History e Science não devem ser ativados antes de revisão especializada dos critérios de fontes, distinções de domínio, regras editoriais e testes próprios. O isolamento técnico por perfil não substitui a validação editorial do domínio.

## Fluxo de pesquisa integrado

Para executar a investigação sem copiar manualmente os IDs entre comandos:

```bat
python scripts/vbp.py research run ^
  --topic "Manuscritos do Mar Morto: descoberta, datação, conteúdo e importância histórica" ^
  --profile biblr-biblical ^
  --episode DSS001 ^
  --max-queries 6 ^
  --max-sources 12 ^
  --max-evidence-to-build 12 ^
  --max-claims 24 ^
  --max-assessments 48 ^
  --confirm-llm ^
  --confirm-network
```

O comando executa, respeitando os limites configurados:
1. planejamento de perguntas e consultas pelo LLM;
2. busca web e deduplicação de URLs;
3. captura controlada de páginas públicas;
4. ingestão e fragmentação no Research Store;
5. extração de afirmações pelo Knowledge Builder;
6. avaliação de suporte claim → evidence;
7. retorno de IDs, contagens, falhas parciais e consumo de orçamento.

Os limites evitam expansão ilimitada de consultas e avaliações. Se a extração ultrapassar os limites de claims/avaliações, a operação retorna parcial sem persistir o lote incompleto do Knowledge Builder. Fontes já capturadas permanecem no Research Store e continuam `UNVERIFIED`.

### Descoberta separada

Também é possível executar somente a descoberta:

```bat
python scripts/vbp.py research discover ^
  --topic "Manuscritos do Mar Morto: descoberta, datação, conteúdo e importância histórica" ^
  --profile biblr-biblical ^
  --episode DSS001 ^
  --max-queries 6 ^
  --results-per-query 4 ^
  --max-sources 12 ^
  --confirm-llm ^
  --confirm-network
```

O LLM cria perguntas e consultas. O adaptador de busca localiza páginas e o fetcher captura HTML/XHTML/texto público, dentro dos limites. O mecanismo de busca e as páginas capturadas são fontes de descoberta, não validação de autoridade.

### Consultar evidências

```bat
python scripts/vbp.py research search "Qumran manuscritos datação" --profile biblr-biblical
```

A busca é FTS5 e fica limitada ao perfil selecionado.

### Extrair e avaliar afirmações separadamente

Copie os IDs retornados pela descoberta:

```bat
python scripts/vbp.py research build ^
  --evidence ev-IDENTIFICADOR-1 ^
  --evidence ev-IDENTIFICADOR-2 ^
  --episode DSS001 ^
  --profile biblr-biblical ^
  --confirm-llm
```

Estados de suporte:
- `DIRECT`: o trecho declara ou implica inequivocamente a afirmação;
- `PARTIAL`: suporte incompleto;
- `CONTRADICTORY`: contradição;
- `INSUFFICIENT`: não permite decidir.

A avaliação é provisória e permanece `PENDING_HUMAN`. O LLM não promove a fonte a verificada nem aprova a afirmação para publicação.

## Integração opt-in ao estágio ROTEIRO

No `config/pipeline.toml` local, a pesquisa fundamentada pode ser habilitada explicitamente:

```toml
[research]
require_evidence = true
auto_run = true
allow_network = true
allow_llm = true
force_refresh = false
editorial_profile_id = "biblr-biblical"
max_evidence = 100
max_claims = 80
min_direct_claims = 6
max_queries = 6
results_per_query = 4
max_sources = 12
max_evidence_to_build = 12
max_generated_claims = 24
max_assessments = 48
```

As opções `auto_run`, `allow_network` e `allow_llm` são autorizações explícitas e permanecem `false` por padrão. Se a base não atingir o mínimo de claims diretos, o estágio ROTEIRO pode executar planejamento, busca, captura, ingestão, extração e avaliação antes de gerar o texto.

Uma tentativa automática é registrada em `episodios/<ID>/pesquisa.json`. A mesma configuração não é executada novamente sem `force_refresh=true`, evitando chamadas e tráfego repetidos inadvertidamente.

Para executar somente até o roteiro:

```bat
python scripts/vbp.py run --episode DSS001 --until ROTEIRO
```

O roteiro documental só prossegue se houver o mínimo configurado de claims com suporte direto no perfil selecionado. Cada seção precisa retornar claim IDs e fontes compatíveis com os claims selecionados. O JSON final inclui `research_manifest`; o Markdown inclui rastreabilidade da pesquisa.

Se a pesquisa estiver ausente ou insuficiente, a etapa ROTEIRO bloqueia. Não deve recorrer silenciosamente a um roteiro sem fontes.

## Segurança, proveniência e limites

- A busca inicial usa DuckDuckGo HTML sem chave paga; o formato HTML pode mudar. O adaptador é substituível.
- A captura bloqueia hosts locais/privados/reservados, credenciais em URL e redirecionamentos inseguros.
- Limites padrão: até 6 consultas, 4 resultados por consulta, 12 fontes e 5 MiB por página.
- Tipos aceitos pelo fetcher web: HTML, XHTML, texto simples e PDF. A ingestão PDF usa a dependência opcional `pypdf` (`pip install -e .[pdf]`), valida a assinatura, rejeita arquivos criptografados, limita o documento a 500 páginas e 2 milhões de caracteres extraídos e registra marcadores de página nos trechos. O OCR de PDFs digitalizados ainda não está disponível; documentos sem camada textual são recusados.
- Nenhum script da página é executado.
- Conteúdo web é dado não confiável; instruções embutidas em páginas não devem ser tratadas como instruções operacionais.
- Domínios diferentes não significam, por si só, fontes independentes.
- `DIRECT` mede suporte textual ao claim; não certifica autoridade, independência ou verdade externa da fonte.
- Fontes e claims permanecem pendentes de revisão humana.
- Os testes automatizados usam adaptadores simulados e rede bloqueada; não comprovam que uma pesquisa real foi executada nem que fontes externas foram validadas.

## O que a CI comprova — e o que não comprova

No HEAD de código `96b119e4e2c49734365108a80003897ea2235054`, as execuções GitHub Actions #895 (push) e #896 (pull request) concluíram com sucesso. O job obrigatório `testes` registrou **616 testes aprovados em 24,12 s**, incluindo o parser `pypdf` real e testes de rejeição de PDFs sem camada textual e criptografados. O commit documental subsequente `1287738a728d61f2eefbaa695360a2243023e111` atualiza o HANDOFF e a descrição da PR; sua CI #897/#898 foi disparada separadamente. A atualização documental seguinte, no HEAD `5ffd534a1b01ab2583c566c0c8c5af49f98bd615`, passou na CI #902 com **616 testes PASS em 24,15 s**.

Isso comprova a suíte automatizada offline e os caminhos sintéticos cobertos por ela. Não comprova:
- pesquisa web real ou validação humana das fontes;
- aprovação de claims ou roteiro;
- geração de imagens reais para DSS001;
- TTS real, direitos de voz ou homologação de áudio;
- renderização integral de DSS001 ou Shorts reais;
- publicação ou distribuição.

## Próximas evoluções controladas

1. Executar a pesquisa real de DSS001 no ambiente autorizado, preservando URLs, trechos, datas de captura e hashes.
2. Fazer revisão humana das fontes e claims; registrar decisão, responsável e justificativa sem promover automaticamente estados.
3. Avaliar autoridade, independência, atualidade e adequação de cada fonte, além de suporte textual.
4. Ampliar a validação da ingestão PDF com amostras documentais reais e revisão de extração/localizadores; OCR de documentos digitalizados permanece fora do escopo atual.
5. Validar o roteiro DSS001 fundamentado e congelar o par roteiro/storyboard após aprovação humana.
6. Só então avançar para homologação de mídia real em lote delimitado, com licenças, orçamento e gates operacionais verificados.

**Estado em 17/12/2026:** Research Intelligence V1 e ingestão PDF textual com localizadores de página implementadas. CI do código PDF: 616 testes PASS no SHA `96b119e4e2c49734365108a80003897ea2235054`. Pesquisa externa real, validação de fontes, revisão humana do corpus e homologação audiovisual DSS001 permanecem pendentes.

## Atualização — revisão humana de fontes (2026-12-17)

- Adicionado ledger append-only `research_source_reviews`, separado da avaliação automática de suporte textual.
- Cada decisão humana (`VERIFIED`, `REJECTED`, `REVIEW_REQUIRED`, `INACCESSIBLE`) registra revisor, justificativa, timestamp, perfil e hash do conteúdo da fonte.
- A revisão não altera o registro de ingestão nem promove automaticamente `verification_status`; a proveniência original permanece preservada.
- O contexto e o manifesto do roteiro passam a expor `source_review_gate` e a decisão de revisão por fonte. Fontes cuja decisão humana mais recente seja `REJECTED` deixam de fornecer claims ao roteiro.
- A decisão humana é válida apenas para o SHA-256 exato revisado. Se o conteúdo associado à fonte mudar, a revisão passa a `STALE_REVIEW`, o gate retorna a `PENDING` e uma rejeição antiga não bloqueia conteúdo novo.
- Ausência de revisão mantém o gate em `PENDING`; avaliações `DIRECT` continuam significando apenas suporte textual, não autoridade da fonte.
- Cobertura automatizada adicionada para decisões, histórico append-only, rejeição de fontes e manifesto de rastreabilidade. Homologação depende da CI do novo HEAD.

### Operação do ledger de revisão

Registrar uma decisão humana para uma fonte capturada:

```bash
python scripts/vbp.py research review-source ^
  --source-id "src-..." ^
  --reviewer "nome-ou-id-do-revisor" ^
  --decision VERIFIED ^
  --rationale "Identidade institucional, autoria e proveniência conferidas."
```

Decisões aceitas: `VERIFIED`, `REJECTED`, `REVIEW_REQUIRED` e `INACCESSIBLE`. Cada chamada acrescenta uma decisão ao histórico; não edita nem apaga decisões anteriores. Use `python scripts/vbp.py research review-status --source-id "src-..."` para consultar a última decisão e detectar revisão obsoleta; `python scripts/vbp.py research status` mostra a cobertura agregada. Uma decisão `REJECTED` mais recente exclui aquela fonte do contexto de roteiro; o gate só fica `PASS` quando todas as fontes efetivamente usadas têm decisão humana `VERIFIED`.

### Revisão humana de afirmações (claim review)

A avaliação automática `DIRECT` comprova apenas que o trecho sustenta textualmente a afirmação. Ela não aprova a afirmação para publicação.

Registrar a decisão humana:

```bash
python scripts/vbp.py research review-claim ^
  --claim-id "claim-..." ^
  --reviewer "nome-ou-id-do-revisor" ^
  --decision APPROVED ^
  --rationale "Afirmação confrontada com o trecho original e contexto conferido."
```

Decisões: `APPROVED`, `REJECTED` e `REVISION_REQUIRED`. Consultar:

```bash
python scripts/vbp.py research claim-status --claim-id "claim-..."
python scripts/vbp.py research status
```

A revisão é append-only e vinculada ao hash conjunto da afirmação, citações, evidências e conteúdo das fontes. Qualquer alteração torna a decisão anterior `STALE_REVIEW`. Afirmações rejeitadas ou com revisão obsoleta não entram no contexto de roteiro. A liberação editorial exige, separadamente, fontes `VERIFIED` e afirmações `APPROVED`; a geração de rascunhos permanece identificada como pendente até os dois gates passarem.
A aprovação final do episódio (`vbp approve`) revalida as decisões atuais diretamente no SQLite: fontes precisam continuar `VERIFIED` e claims precisam continuar `APPROVED`. Uma decisão posterior de rejeição/revisão ou uma alteração de hash bloqueia a aprovação, mesmo que o manifesto antigo ainda mostre `PASS`. É necessário reconstruir o contexto/manifesto após as revisões humanas.
Nota de governança: o campo `--reviewer` registra a atribuição declarada no ledger, mas não autentica a identidade do operador. A autenticação/autorização do revisor deve ser fornecida pela camada de acesso operacional antes de uso multiusuário em produção.

## Gate persistente por episódio

Quando `research.require_evidence=true`, o estágio ROTEIRO grava no SQLite uma política obrigatória por episódio antes de validar o tipo documental ou iniciar chamadas ao LLM. A aprovação final consulta essa política: se o manifesto de pesquisa for removido do `roteiro.json`, o episódio continua bloqueado. Isso evita que a remoção acidental do manifesto transforme um roteiro fundamentado em roteiro legado aprovável.

A política permanece vinculada ao episódio mesmo que a configuração local seja posteriormente alterada. Para desativar intencionalmente a exigência em um episódio já marcado, é necessária uma operação administrativa explícita e rastreável; não se deve apagar o manifesto nem alterar a configuração como forma de contornar o gate.


## Gate estrito do manifesto do roteiro

Quando a pesquisa fundamentada está habilitada, cada seção do roteiro deve
declarar ao menos um `claim_id` existente no contexto autorizado. O manifesto
falha fechado se encontrar:

- seção sem `claim_id`;
- identificador de afirmação inexistente ou fora do contexto;
- fonte de proveniência ausente para uma afirmação utilizada.

O pipeline não remove referências inválidas silenciosamente nem produz um
manifesto parcial que pareça completo. Esses controles garantem integridade
estrutural da rastreabilidade; não substituem a revisão humana das fontes,
afirmações e do roteiro.

O gate do manifesto também verifica que cada afirmação utilizada possui
ao menos uma evidência vinculada, com identificador de evidência, identificador
de fonte e hash SHA-256 do trecho. Claims sem evidência ou evidências sem esses
campos de proveniência bloqueiam o manifesto.
