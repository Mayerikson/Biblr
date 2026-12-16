# Research Intelligence V1 — operação e limites

## Objetivo

Transformar o Research Store de uma base que recebe documentos locais em um fluxo de pesquisa assistido por IA, com aquisição web controlada, evidências persistidas, avaliação de afirmações e contexto verificável para o roteiro.

Esta versão conecta pesquisa, evidência e roteiro, mas ainda não é uma operação autônoma de ponta a ponta. A descoberta web e a avaliação de claims são comandos separados. A orquestração automática como etapa do pipeline será construída depois da homologação do primeiro documentário.

## Perfis editoriais

Liste os perfis:

```bash
python scripts/vbp.py research profiles
```

Estado atual:
- `biblr-biblical`: ativo.
- `biblr-history`: draft.
- `biblr-science`: draft.

Somente perfis ativos podem ser usados na ingestão e na pesquisa. Não ativar History ou Science sem revisão especializada e testes próprios.

## Fluxo de pesquisa

### Execução integrada — recomendada

Para executar a investigação sem copiar manualmente os IDs entre comandos:

```bash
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

Esse comando executa em sequência:
1. planejamento de perguntas e consultas pelo LLM;
2. busca web e deduplicação de URLs;
3. captura controlada de páginas públicas;
4. ingestão e fragmentação no Research Store;
5. extração de afirmações pelo Knowledge Builder;
6. avaliação de suporte claim → evidence;
7. retorno de IDs, contagens, falhas parciais e consumo de orçamento.

Os limites evitam uma expansão ilimitada de consultas e chamadas de avaliação. Se a extração ultrapassar os limites de claims/avaliações, a operação retorna parcial sem persistir o lote incompleto do Knowledge Builder. As fontes já capturadas permanecem no Research Store e continuam UNVERIFIED.

Este comando torna a investigação executável em uma operação única. Também é possível habilitar a mesma operação dentro do estágio ROTEIRO, de forma opt-in e com autorizações explícitas na configuração local. Por padrão, o pipeline não navega na web automaticamente.

### 1. Descobrir fontes

```bash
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

O LLM cria perguntas e consultas. O adaptador de busca localiza páginas e o fetcher captura somente HTML/XHTML/texto público, dentro dos limites. O comando retorna os IDs das fontes e evidências.

**Atenção:** o mecanismo de busca e as páginas capturadas são fontes de descoberta, não validação de autoridade. Fontes entram como `UNVERIFIED`.

### 2. Consultar evidências

```bash
python scripts/vbp.py research search "Qumran manuscritos datação" --profile biblr-biblical
```

A busca é FTS5 e fica limitada ao perfil selecionado.

### 3. Extrair e avaliar afirmações

Copie os IDs retornados por `research discover` e informe cada evidência:

```bash
python scripts/vbp.py research build ^
  --evidence ev-IDENTIFICADOR-1 ^
  --evidence ev-IDENTIFICADOR-2 ^
  --episode DSS001 ^
  --profile biblr-biblical ^
  --confirm-llm
```

O Knowledge Builder extrai afirmações atômicas e avalia a relação entre cada claim e seus trechos. Estados possíveis:
- `DIRECT`: o trecho declara ou implica inequivocamente a afirmação;
- `PARTIAL`: suporte incompleto;
- `CONTRADICTORY`: contradição;
- `INSUFFICIENT`: não permite decidir.

A avaliação é provisória e permanece `PENDING_HUMAN`. O LLM não promove a fonte a verificada nem aprova a afirmação para publicação.

### 4. Ativar roteiro fundamentado

No `config/pipeline.toml` local, configure:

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

As três opções auto_run, allow_network e allow_llm são autorizações explícitas. Se auto_run estiver ativo e o corpus não atingir o mínimo, ROTEIRO executa pesquisa, captura, ingestão, extração e avaliação antes de gerar o texto. Uma tentativa é registrada em episodios/<ID>/pesquisa.json; para evitar gasto repetido, o mesmo pedido não é reexecutado automaticamente, salvo force_refresh=true ou execução manual de research run.

O roteiro documental só prossegue se houver o mínimo de claims com suporte direto no perfil. Cada seção precisa retornar claim IDs e fontes compatíveis com os claims selecionados. O JSON final inclui `research_manifest`; o Markdown inclui a seção “Rastreabilidade da pesquisa”.

Se a pesquisa estiver ausente ou insuficiente, a etapa ROTEIRO bloqueia. Não deve recorrer silenciosamente ao roteiro sem fontes.

### 5. Produzir e revisar

Com o corpus pronto e a configuração habilitada:

```bash
python scripts/vbp.py run --episode DSS001 --until ROTEIRO
```

Revise:
- `roteiro.json`: claims, evidências, IDs, fontes, URLs e estado de revisão;
- `roteiro.md`: texto, referências e rastreabilidade.

A aprovação humana de roteiro/storyboard continua obrigatória. O manifesto não é uma aprovação automática.

## Limites e segurança

- A busca inicial usa DuckDuckGo HTML sem chave paga; o formato HTML pode mudar. O adaptador é substituível.
- A captura bloqueia hosts locais/privados/reservados, credenciais em URL e redirecionamentos inseguros.
- Limites padrão: até 6 consultas, 4 resultados por consulta, 12 fontes, 5 MiB por página.
- Tipos aceitos: HTML, XHTML e texto simples. PDF e formatos binários ainda não são aceitos pelo fetcher web.
- Nenhum script da página é executado.
- O conteúdo da web é dado não confiável; instruções embutidas em páginas são ignoradas nos prompts.
- Fontes não são consideradas independentes apenas por serem domínios diferentes.
- Uma avaliação `DIRECT` mede suporte textual ao claim; não certifica a autoridade ou verdade externa da fonte.
- Nenhuma chamada de rede ou LLM real foi feita pelos testes. A CI usa adaptadores simulados e rede bloqueada.

## Próxima evolução

1. Revisão humana explícita de fontes e claims com trilha append-only.
2. Orquestração automática de planejamento → descoberta → ingestão → Knowledge Builder → contexto do roteiro.
3. Priorização de fontes por autoridade, independência e atualidade.
4. Suporte a PDFs e arquivos acadêmicos com extração e localizadores de página.
5. Homologação do fluxo completo com o corpus DSS001.
