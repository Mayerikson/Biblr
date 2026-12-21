# M2-01B — Benchmark de fontes gratuitas e primeiro recorte de busca

**Data de verificação:** 2026-12-20. **Entrega:** BIBLR-MVP2-MOTION-001 (ACTIVE; IN-SCOPE; WIP=1). **Orçamento:** R$ 0 incremental, inclusive infraestrutura. **Escopo:** comparar fontes e fechar a especificação do primeiro piloto; sem ativação de provedor, implantação, execução agendada ou ranking.

**Baseline:** [Biblr #181](https://github.com/Mayerikson/Biblr/pull/181), `ab8e2ee29065674c04d331e3b1eb325f0e3ef480`, ainda sem merge; [CI #2377](https://github.com/Mayerikson/Biblr/actions/runs/50628687426) PASS. Main de referência: `250d846719ce7e2a4428448b7326a64a920273cc`. A autorização de 20/12 cobre este próximo passo e exige pesquisa gratuita; não converte piloto documental em autorização de implantação ou de gasto.

## O que estamos fazendo

O piloto precisa responder se duas fontes públicas diferentes conseguem produzir evidência rastreável e útil para pensar uma pauta. Não precisa descobrir o melhor tema, buscar na web inteira nem provar demanda. Mercado editorial: Brasil; idioma editorial: pt-BR. Fixar duas pautas e 14 dias UTC completos, uma consulta por pauta por fonte, sem expansão automática, LLM, página extra, CSV ou novas dependências.

| Pauta experimental | Wikimedia, edição em português | GDELT DOC, cobertura de veículos brasileiros |
|---|---|---|
| Rute e Noemi | [Livro de Rute](https://pt.wikipedia.org/wiki/Livro_de_Rute) | `"Book of Ruth" "Naomi"` |
| Pirâmides de Gizé | [Necrópole de Gizé](https://pt.wikipedia.org/wiki/Necr%C3%B3pole_de_Giz%C3%A9) | `"pyramids of Giza"` |

Consultas GDELT propostas para o índice traduzido; o adaptador da #181 acrescenta `sourcecountry:brazil` e usa `timelinevolraw`. São textos candidatos fixos para teste, não termos validados ao vivo. `BR` é o país do veículo, não do leitor. A Wikimedia agrega a edição em português, não o público brasileiro. Preservar `ZZ` nas observações não geográficas, sem promover automaticamente cobertura ou atenção a demanda.

## Como vamos chegar lá

### Benchmark documental e técnico

| Fonte | Evidência, custo e cota | Escolha para este recorte |
|---|---|---|
| Wikimedia Analytics / Pageviews | [API pública](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/) e [política](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html): dados CC0, identificação do cliente e chamadas sequenciais; [limites](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits) dependem da identidade. A amostra histórica do Biblr tem 7/7 dias e foi reproduzida offline; não prova mercado nem homologação. | Primeira para atenção enciclopédica. Adaptador e replay existentes; piloto ainda não executado. |
| GDELT DOC 2.0 | [API pública](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/) e [termos dos dados](https://gdeltproject.org/about.html#termsofuse): dados sem taxa, com atribuição. Testes locais do adaptador passam com amostras sintéticas. Não verificada nesta rodada uma cota ou cadência operacional aplicável ao DOC. A licença dos dados não libera matérias de terceiros. | Melhor encaixe já implementado para cobertura jornalística. **BLOQUEADO para chamada do piloto** até documentar o limite aplicável. |
| Media Cloud | [FAQ](https://www.mediacloud.org/documentation/faqs) publica 4.000 chamadas por semana por padrão e limite de 2/min em certos endpoints. Chave/acesso e condições aplicáveis à conta não verificados; sem adaptador no Biblr. Também mede cobertura de imprensa. | Reserva se GDELT não puder ser usado; não abrir conta nem gastar cota nesta etapa. |
| Google Trends | [API oficial em alfa](https://developers.google.com/search/apis/trends?hl=pt-br); acesso e cota do Biblr não confirmados. RSS já existe, mas é feed de tendências, não API de série histórica por termo. O CSV do Sandbox é prova separada e não é dependência do piloto. | Candidato futuro para interesse de busca; não bloquear a prova técnica nem chamar via método não oficial. |
| YouTube Data API | [Cota padrão publicada](https://developers.google.com/youtube/v3/determine_quota_cost?hl=pt-br): 100 chamadas/dia no grupo `search.list`, sujeito à cota efetiva do projeto. Credencial e cota da conta não confirmadas; resultados de vídeo não são procura pelo tema. | Adiar. Acrescentaria configuração e um terceiro tipo de sinal. |
| Brave Search | O [guia oficial](https://api-dashboard.search.brave.com/documentation/quickstart) exige cartão para ativar mesmo com créditos mensais. | Fora deste MVP sem cartão; sem cadastro, entrada de cartão ou fallback. |

A comparação é de adequação ao recorte e evidência existente, não um ranking medido de qualidade, latência ou disponibilidade. Uma fonte pode passar no transporte e retornar zero observações relevantes. Nesse caso, utilidade insuficiente não vira falha de transporte nem demanda zero.

### Limites de execução e critérios de aceite propostos

- **Dry-run primeiro:** executar o mesmo plano com fixtures, sem rede, e mostrar o máximo reservado. A execução real precisa do opt-in existente mais registro verificável de termos, região/edição, cota, preço zero, data de conferência e responsável por fonte. Desconhecido, vencido ou incompatível fica bloqueado; política mais restritiva sempre vence. Não usar CI para coleta real.
- **Máximo de 4 chamadas HTTP de dados no total (2 por fonte)**, em série, sem retry, paginação, fallback, agendamento ou chamada extra para resolver título. Contar tentativa antes do transporte, mesmo se falhar; não seguir redirecionamento neste piloto. Parar a fonte em 429, 403, sinal de cobrança, próxima janela desconhecida ou erro de contrato. Registrar `Retry-After` quando presente, sem tentar de novo nesta rodada. Usar o identificador já existente e o menor limite entre política e orçamento interno.
- **Sem chamadas duplicadas:** chave de cache por fonte, modo, consulta/slug exato, país do veículo ou edição, período e versão do adaptador. A repetição do plano usa o resultado autorizado em cache ou fica pendente de nova rodada; nunca dispara silenciosamente. Reusar `Observation`, registro de execução, proveniência e deduplicação; não criar outro banco ou catálogo.
- **Medir a operação:** por fonte, tentativas reservadas/usadas, acertos de cache, HTTP, latência, bytes, custo estimado versus confirmado, período, dias esperados/recebidos, erros e hashes da consulta e do payload. Medir utilidade separadamente (observações aproveitáveis por chamada, comparadas dentro da mesma fonte), evitar soma de unidades diferentes. Não confundir dado ausente com zero publicado. Registrar versão, ambiente e evidência sanitizada; não versionar segredo, conteúdo de terceiros ou banco bruto.
- **Aceite técnico:** plano idempotente, amostras reais interpretáveis de duas fontes gratuitas, valores compatíveis com o contrato, rastreabilidade, R$ 0 e limites respeitados; `PARTIAL` se apenas uma fonte estiver apta. Homologação, pertinência editorial e sinais reais de interesse são avaliações posteriores. O teto proposto ainda **não é** uma proteção implementada no código desta PR.

### Aprendizado transversal e reaproveitamento

| Origem | Evidência lida | Decisão |
|---|---|---|
| Biblr MVP 1 | [#53](https://github.com/Mayerikson/Biblr/pull/53), [#55](https://github.com/Mayerikson/Biblr/pull/55), `vbp/research_benchmark.py`, fixtures V1/V2 | Reutilizar consultas fixas, avaliação reproduzível e deduplicação. Não aplicar métrica de ranking de documentos a séries de cobertura sem evidência. |
| Biblr MVP 1 | [#141](https://github.com/Mayerikson/Biblr/pull/141), `scripts/benchmark_models.py` | Reutilizar o padrão de opt-in, reserva antes da chamada, validade da evidência de custo e log de uso. Não usar o orçamento de tokens como cota HTTP nem copiar chamadas de modelo. |
| Biblr atual | [#181](https://github.com/Mayerikson/Biblr/pull/181), `vbp/source_ingestion.py`, `vbp/research_discovery.py`, `vbp/intelligence_registry.py` | Reutilizar adaptadores, fetcher identificado, estado local e contratos. O `pyproject.toml` já declara o pacote local `video-biblico-pipeline` v0.3.0; não substituir por pacote público de identidade/publicação não confirmada. |
| ICS | [SIRO-001, #194](https://github.com/Mayerikson/intelligence-commerce-studio/pull/194), blob `5edfe87b666147b3b468c0adbbe0af756e866892` | Reutilizar registro de permissões, reserva, cache e separação entre confiabilidade, utilidade e custo. Não copiar conectores, credenciais ou scoring comercial. ICS pausado. |
| PIA | [Opportunity & Learning Intelligence](https://github.com/Mayerikson/Portfolio-Intelligence-Agent/blob/main/archive/v0.1.1/Portfolio-Intelligence-Agent-v0.1.1/docs/OPPORTUNITY-LEARNING-SPEC.md), blob `d09aad50e5fc128c3cb2f22fdd12604f003c3605` | Aprendizado sanitizado: alternativa não verificada vira hipótese, não capacidade aprovada. PIA permanece congelado. |
| AVP | [Entrega ativa](https://github.com/Mayerikson/ai-venture-powerhouse/blob/main/portfolio/active-delivery.yml), blob `ca0bd7b297af8ec60ae62503f6c5b59cf3e7758f` | WIP=1, sem mudar portfólio. Nenhum dos três repositórios de referência foi alterado. |

### Evidência e continuidade

- **Medido:** 60 testes e 26 subtestes PASS no baseline (offline), incluindo benchmark de pesquisa/modelos, ingestão, GDELT e Wikimedia; o replay da captura anterior de Wikimedia foi incluído. Comando: `python -m pytest -o addopts='' -q -p no:cacheprovider tests/test_research_benchmark.py tests/test_model_benchmark.py tests/test_source_ingestion.py tests/test_gdelt_observations.py tests/test_wikimedia_observations.py tests/test_wikimedia_real_observations.py`. Nenhuma nova chamada aos endpoints de dados; somente consulta documental. Independent: false.
- **Não medido:** disponibilidade e latência atuais, cobertura real no recorte, gasto real em execução, sequer procura de mercado. Fonte em produção e integração nuvem NOT_RUN. M2-01B permanece parcial, M2-01C NOT_RUN.
- **Rollback:** reverter a documentação; nenhum runtime, banco, provedor ou quota foi alterado.
- **Próxima ação única (Biblr):** validar a cota operacional da segunda API gratuita e registrá-la como bloqueada se não for comprovável, antes de qualquer rodada na nuvem.

## Implementação 2026-12-20 — dry-run reproduzível

O comando abaixo não carrega configuração, não abre SQLite e não possui caminho de
rede. A data indica o dia UTC de referência; a janela exclui esse dia.

```sh
python scripts/vbp.py sources pilot-plan --as-of 2026-12-20
python scripts/vbp.py sources pilot-plan --as-of 2026-12-20 --replay-dir /path/to/local-fixtures
```

O plano contém quatro pedidos canônicos e seus hashes, uma janela fixa de 14 dias
e a distinção entre mercado editorial, país do veículo, idioma da consulta e
edição da Wikipedia. O replay optativo lê apenas os quatro nomes do plano:
`wiki-rute-noemi.json`, `gdelt-rute-noemi.json`, `wiki-piramides-gize.json`,
`gdelt-piramides-gize.json`. Cada arquivo é limitado a 256 KiB, e a tentativa
é reservada antes da leitura: no máximo 4 totais, 2 por fonte, nenhum duplicado.
Arquivo ausente, inválido ou acima do limite interrompe apenas aquela fonte,
sem nova tentativa. Janela incompleta é reportada, sem preenchimento artificial.

O replay reaproveita os conversores de Wikimedia e GDELT e registra hashes,
bytes, observações e lacunas, sem salvar conteúdo bruto. Saída 0 para plano ou
replay completo; 3 para replay parcial; 2 para data/argumentos inválidos. Os
readbacks de fixtures são **sintéticos**, não comprovam disponibilidade, cota
nem demanda. Os tetos de replay **não** equivalem a uma reserva durável de
cota do provedor; o coletor de produção não foi modificado ou ativado.

O recorte técnico foi conferido com fixtures completas pelo entry point real:
4 tentativas offline, 0 chamadas a provedores, PASS. Nenhum agendador, fonte
nova, deploy, cota real ou gasto. Independent: false. Para rollback, reverter
o comando, módulo, testes e atualização documental; não há migração.

**Próxima ação (Biblr):** validar e registrar cota e termos da segunda API
gratuita antes de habilitar qualquer rodada de rede do piloto.
