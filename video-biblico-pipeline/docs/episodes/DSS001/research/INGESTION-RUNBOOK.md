# DSS001 — Runbook de captura de fontes e revisão

**Objetivo:** executar a primeira captura controlada das fontes identificadas em `SEED-SOURCE-REGISTER.md` para o Research Store existente do Biblr.

**Estado:** pronto para execução local; nenhuma fonte deste runbook é declarada como ingerida ou aprovada por este documento.

## 1. Guardrails

- Usar o workspace e o SQLite já configurados pelo Biblr; não criar banco paralelo.
- Fazer backup consistente antes da primeira captura.
- Capturar apenas as URLs explícitas deste runbook.
- A captura usa HTTP(S) público, validação SSRF, limite de redirecionamentos, timeout e limite de 5 MiB por resposta.
- `research ingest-url` não chama LLM e não gera custos de inferência.
- Toda fonte entra como `UNVERIFIED`; captura bem-sucedida não significa autoridade ou aprovação.
- Não marcar fontes ou claims em lote.
- A etapa de Knowledge Builder pode chamar o provedor LLM configurado. Não executá-la com fallback remoto se o orçamento incremental continuar em R$ 0.
- Nenhuma chamada TTS, geração de imagem, renderização ou publicação faz parte deste runbook.

## 2. Pré-verificação — Windows CMD

Executar no diretório `video-biblico-pipeline`:

```bat
python scripts\\vbp.py doctor
python scripts\\vbp.py research profiles
python scripts\\vbp.py research status
python scripts\\vbp.py backup create
```

Conferir que `biblr-biblical` está `active`. Guardar o identificador do backup e validá-lo:

```bat
python scripts\\vbp.py backup list
python scripts\\vbp.py backup verify ID_DO_BACKUP
```

Antes de qualquer operação que invoque LLM, inspecionar `config/pipeline.toml` e confirmar que a cadeia de provedores está restrita a um modelo local funcional (por exemplo, Ollama/LM Studio). O template de exemplo pode conter fallback remoto Gemini; não assumir que a execução é gratuita só porque o primeiro provedor é local.

## 3. Captura de URLs curadas

A captura em lote é o caminho preferencial: o manifesto versionado contém as oito URLs, metadados bibliográficos e chaves de origem. O comando valida todas as entradas antes de iniciar a rede, executa sequencialmente, isola falhas e preserva os sucessos:

```bat
python scripts\\vbp.py research ingest-manifest --file "docs\\episodes\\DSS001\\research\\SOURCE-MANIFEST.json" --confirm-network --output "workspace\\reports\\DSS001-capture.json"
```

O resultado informa o SHA-256 do manifesto, o status de cada chave `DSS-SRC-001` a `DSS-SRC-008`, os IDs de fonte/evidência e eventuais falhas. `PARTIAL` retorna código diferente de zero, mas não desfaz as capturas concluídas. Todas as fontes continuam `UNVERIFIED`. O relatório JSON é salvo em `workspace\\reports\\DSS001-capture.json`; se esse arquivo já existir, interrompa e confira o conteúdo antes de decidir se deve substituí-lo com `--overwrite`.


Para repetir somente uma fonte que falhou, use `research ingest-url` com a URL e os metadados correspondentes do manifesto. Não execute novamente as oito URLs após um lote concluído, salvo necessidade de atualizar conteúdo.

Para cada execução, registrar em uma planilha/nota operacional:

- ID editorial do registro (DSS-SRC-001 a DSS-SRC-008);
- `source_id`;
- lista de `evidence_ids`;
- `canonical_url`;
- `content_sha256`;
- tamanho capturado;
- data de captura;
- eventual erro ou restrição de acesso.

Se uma URL falhar, não substituir silenciosamente por um resultado de busca semelhante. Registrar a falha e investigar a fonte específica.

## 4. Verificação técnica da captura

```bat
python scripts\\vbp.py research status
python scripts\\vbp.py research search "Dead Sea Scrolls Qumran caves" --profile biblr-biblical --match any --limit 30
python scripts\\vbp.py research review-queue --profile biblr-biblical --limit 100 --output workspace\\reports\\DSS001-review-queue.json
```

Critérios mínimos:

- Todas as fontes capturadas têm URL canônica e SHA-256.
- Todas as evidências retornam `evidence_id`, localizador e hash do trecho.
- Todas as fontes permanecem `UNVERIFIED`.
- A busca não apresenta evidências dos perfis History ou Science.
- Reexecução da mesma captura, com conteúdo inalterado, retorna os mesmos IDs e `already_ingested=true`.
- Falha de uma fonte não invalida nem apaga fontes capturadas anteriormente.

## 5. Restrições de escopo e acesso

- Oxford Research Encyclopedia pode expor apenas resumo e metadados quando o capítulo completo estiver sob acesso restrito. O resumo não sustenta afirmações que dependam do texto integral.
- O artigo de Robert E. Jones é apresentado como open access.
- Digital Dead Sea Scrolls é um acervo de objetos/manuscritos e fonte visual primária; não deve ser tratado como substituto de literatura acadêmica.
- O texto do Israel Museum sobre conservação é uma contribuição curatorial assinada por Hasia Rimon, publicada em abril de 2026; separar observação técnica, interpretação e questões ainda abertas.
- O conteúdo capturado pode incluir HTML incompleto, tabelas ou elementos omitidos. A revisão deve comparar o trecho indexado com a página original.

## 6. Knowledge Builder — etapa separada e condicionada

Somente depois de inspecionar os IDs e trechos retornados por `research search`, selecionar evidências relevantes e verificar o orçamento LLM.

Antes de executar, confirmar em `config/pipeline.toml` que `llm.cadeia` não inclui provedores remotos, caso o teto incremental continue em R$ 0. Se o modelo local estiver indisponível, interromper a etapa; não permitir fallback pago.

Exemplo com IDs reais copiados do output (não usar placeholders):

```bat
python scripts\\vbp.py research build --evidence "ev-ID-REAL-1" --evidence "ev-ID-REAL-2" --profile biblr-biblical --episode DSS001 --confirm-llm
```

O Knowledge Builder gera afirmações e avaliações de suporte; não aprova editorialmente. Toda claim fica pendente de revisão humana.

## 7. Revisão humana append-only

Para cada fonte, consultar o conteúdo original, autoria/instituição, data, URL, integridade e adequação da evidência antes de registrar uma decisão:

```bat
python scripts\\vbp.py research review-status --source-id "src-ID-REAL"
python scripts\\vbp.py research review-source --source-id "src-ID-REAL" --reviewer "IDENTIFICACAO-DO-REVISOR" --decision VERIFIED --rationale "URL, instituição, autoria, data, conteúdo capturado e hash conferidos contra a fonte original."
```

Para cada afirmação, confrontar a redação com os trechos e localizadores que a sustentam:

```bat
python scripts\\vbp.py research claim-status --claim-id "claim-ID-REAL"
python scripts\\vbp.py research review-claim --claim-id "claim-ID-REAL" --reviewer "IDENTIFICACAO-DO-REVISOR" --decision APPROVED --rationale "Afirmação confrontada com o trecho original e o localizador; não excede o que a evidência sustenta."
```

Usar `REVISION_REQUIRED` ou `REJECTED` quando aplicável. Não registrar `VERIFIED`/ `APPROVED` sem inspeção humana real. O campo `reviewer` é atribuição declarada, não autenticação criptográfica da identidade do operador.

## 8. Gate de saída

A primeira fase de pesquisa DSS001 só está concluída quando:

1. as fontes efetivamente capturadas estão identificadas por `source_id` e hash;
2. as evidências relevantes têm localizadores verificáveis;
3. as decisões de fonte e claim estão atuais (sem `STALE_REVIEW`);
4. as claims usadas no roteiro pertencem ao perfil `biblr-biblical`;
5. o manifesto recalculado registra `source_review_gate=PASS`, `claim_review_gate=PASS` e `script_release_gate=PASS` para as claims realmente utilizadas;
6. a revisão histórica/bíblica do roteiro e a aprovação do storyboard seguem seus gates separados.

**Não libera:** TTS real, geração de imagens, renderização, publicação ou ativação dos perfis History/Science. Esses são marcos posteriores, com homologação e autorização próprias.


## 9. Reconciliação documental — versão 2026-12-17

Antes da captura, consultar também:

- `SOURCE-RECONCILIATION-2026-12-17.md`: triagem das 18 URLs identificadas no roteiro/storyboard.
- `SOURCE-ID-CROSSWALK.md`: explicação editorial da relação entre inventários.
- `SOURCE-ID-CROSSWALK.v1.json`: crosswalk legível por máquina; registra três correspondências exatas, fontes candidatas não selecionadas, rota legada substituída e fontes do manifesto sem ID visual.
- `SOURCE-MANIFEST.json`: lista efetiva de oito URLs que o comando de ingestão utilizará.

O manifesto foi atualizado para usar a URL institucional atual da IAA em `DSS-SRC-007`; a rota antiga `iaa-dss.appspot.com` é mantida apenas como referência legada, não como uma nona fonte.

**Importante:** a captura das oito fontes não fecha automaticamente as 18 URLs narrativas nem todas as 27 cenas. Após a ingestão, usar os crosswalks para identificar quais claims ainda dependem de fontes adicionais (por exemplo, páginas específicas de objetos, manuscritos ou documentos). Não adicionar URLs ao manifesto sem justificar a lacuna e atualizar este runbook na mesma alteração.

A fonte técnica DSS-SRC-008 é candidata e sua captura deve ser tratada como qualquer outra: confirmar resposta, conteúdo útil, metadados e integridade. A licença do artigo não autoriza automaticamente a reutilização de imagens de manuscritos incluídas nele.
