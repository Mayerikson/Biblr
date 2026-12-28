# M4-05 · Registro executável offline de prontidão de provedores

## 2026-12-27 — MVP4 M4-05 · R4 Cloudflare real e revisão offline de roteiro curto (em revisão)

FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE, PR isolada autorizada pelo Founder. [Evidência, código e limites](M4-05-SHORT-SCRIPT-R4-REVIEW.md). #400 integrada em b12873722a4bb62dd080cdcb6f7c0fa90526bded, CI main 52170982904 SUCCESS; AVP #120 integrada/main CI SUCCESS, canônicos ainda anteriores a R4. R1–R3 negativos preservados; R4 autorizada e consumida, geração real PASS (Cloudflare GPT-OSS-20B, HTTP PASS, 1.802 tokens, 6,36 s relatados, custo estimado R$0), validação FAIL apenas duração (132 palavras/56,6 s estimados; alvo 70, teto 94), storyboard/microdireção/render NOT_RUN. Gancho duplicado de 30 palavras; remoção literal isolada prevê 102, ainda BLOCKED. Novo helper de prompt curto, orçamento e revisão determinística em cópia, sem alteração de tolerância ou legado; storyboard offline apenas após PASS técnico, sem aprovação editorial. 14/14 novos + 25/25 regressão unittest PASS; pytest completo local NOT_RUN (módulo ausente), CI desta PR a verificar; independent: false. Sem novo gasto, chamada, GPU, render, mídia ou mudança MVP1–3. 5/12 por contagem, 0/4 integrais, M4-05 OPEN; saldo confirmado antes de R4, consumo acumulado e fatura efetiva UNKNOWN; WIP=1/R$0 e limite original intactos. Próxima ação única: Founder revisa PR/CI e decide merge, depois reconciliação AVP antes de nova execução. Histórico abaixo preservado.

27/12/2026 BRT · FD-017 · BIBLR-MVP4-GENERATIVE-001 ACTIVE/P0 · IN-SCOPE (implementação isolada autorizada pelo Founder). Baseline: Biblr [#399](https://github.com/Mayerikson/Biblr/pull/399) integrada em `48617003e45757220d094c2f8a4e50866247c7a9`; [main CI 52169314938](https://github.com/Mayerikson/Biblr/actions/runs/52169314938) SUCCESS. AVP #118 integrada, canônicos ainda anteriores a R3, divergência informada ao Founder antes da autorização desta PR. Não alterar a sequência de outros MVPs, o WIP, o teto original de cinco horas acumuladas ou 30/12/2026 (primeiro limite), nem o orçamento R$0. Última confirmação de saldo na sessão de preflight; Founder autorizou esta PR offline, sem quantificar consumo acumulado efetivo (UNKNOWN).

## Problema e evidências

R1/R2 OpenRouter e R3 Gemini consumiram as três autorizações individuais. Geração real de roteiro BLOCKED; validação e storyboard de roteiro real NOT_RUN. O Founder relatou GET Cloudflare Model Search HTTP 400 antes de qualquer inferência; causa específica UNKNOWN (formato da conta, autorização, parâmetros, serviço precisam de avaliação). Não é R4, não prova chave inválida, cota esgotada ou indisponibilidade de geração. Nenhum retry ou novo GET foi executado pelo agente. Preservar os resultados negativos. A prova #396 de planejamento offline continua válida; P2 artístico pendente; 5/12 marcos por contagem, 0/4 vídeos integrais, M4-05 ainda aberto.

## Implementação

`labs/mvp4/provider_readiness.py` acrescenta configuração em memória compatível com os contratos existentes `Config`, `registry_from_config`, `decide_route`, `build_provider` e `GovernedLLMClient`. Não é outro roteador, não passa a executar o pipeline anterior e não adiciona dependências. As oito declarações começam desativadas, sem preço verificado, sem aceite comercial, com cadeia LLM vazia. Modelos não escolhidos usam marcador UNSELECTED (não é ID executável). Gemini e Cloudflare preservam os candidatos dos preflights anteriores, sem declará-los elegíveis. Os transportes existentes só são construídos por testes com configurações e credenciais fictícias; o comando de prontidão nunca os constrói.

| Provedor | Categoria | Estado de configuração |
|---|---|---|
| Gemini | texto direto | adaptador Gemini existente, candidato anterior desativado |
| OpenRouter | gateway de texto | OpenAICompat oficial, modelo a verificar |
| Cloudflare Workers AI | texto direto | OpenAICompat; endpoint depende de conta local, validação de formato offline, candidato anterior desativado |
| Hugging Face | gateway de texto | OpenAICompat oficial, modelo/cota a verificar |
| OmniRouters | gateway a identificar | endpoint e produto exatos não verificados, não enviar credenciais |
| Groq | texto direto | OpenAICompat oficial, modelo/cota a verificar; credencial não localizada no relato anterior |
| OpenAI | reserva potencialmente paga | OpenAICompat oficial, desativada, nenhum limite financeiro pago aprovado |
| JSON2Video | composição audiovisual M4-06 | apenas metadados de composição, não pertence à cadeia de texto |

O CLI verifica presença por processo, variável User do Windows (leitura, sem alterar Registro) e arquivo dotenv explicitamente fornecido. Não mostra valor, nome local de alias, conta, endpoint derivado, caminho ou conteúdo do arquivo. Pode receber nomes de aliases locais para serviços não padronizados, sem publicá-los. As fontes são indicação de presença, não seleção de credencial para chamadas reais. O formato de ID Cloudflare é validado como 32 hexadecimais; formato correto não prova que é uma conta válida. O relatório retorna decisão vigente da política para roteiro/composição, ambas BLOCKED, preço UNKNOWN, inferência NOT_RUN e reserva paga desativada. Não faz GET/POST, não ativa fallback, não reserva créditos e não escreve configuração/credencial legada.

### Uso local, somente após revisão, integração e CI verde

Na pasta pipeline de um worktree isolado, usar Python 3.12+ existente (com dependências disponíveis):

```shell
python -B -m labs.mvp4.provider_readiness
python -B -m labs.mvp4.provider_readiness --env-file /caminho/local/arquivo.env --credential-env omnirouters=NOME_LOCAL_DA_VARIAVEL --credential-env json2video=OUTRO_NOME_LOCAL
```

O segundo comando é exemplo genérico; forneça **somente nomes de variáveis**, nunca os valores. O relatório não confirma chave, preço, direito de uso, backend independente ou disponibilidade de inferência. Não ativar cobrança, criar token ou alterar configurações anteriores.

## Aceite offline e evidência

- Baseline local: hashes Git dos nove módulos reutilizados (config, llm e sete multimodal) conferidos com blobs públicos do SHA integrado. Sem alterações nesses módulos.
- `python -B -m unittest discover -s tests -p 'test_mvp4_provider_readiness.py' -v`: 7/7 PASS (primeira execução 6 PASS/1 ERROR por nome incorreto de atributo no teste, corrigido; reexecução PASS).
- `python -B -m unittest discover -s tests -p 'test_mvp4_offline_briefing_plan.py' -v`: 18/18 PASS.
- `python -B -m labs.mvp4.provider_readiness`: 8 candidatos, 2 rotas BLOCKED, live=false, custo incremental 0, sem credenciais reais usadas para inferência. Saída de presença local não publicada.
- Testes exercitam registro, bloqueio anterior à construção/transporte, sanitização de presença/aliases, formato de conta, construção de seis adaptadores com fixtures, escolha de outra alternativa gratuita fictícia ao excluir a primeira e rejeição da reserva paga sem autorização de valor positivo. Não testam execução de failover automático nem capacidade/quota/JSON dos modelos reais. Não são geração de roteiro ou homologação de vídeo.
- Pytest não instalado nos dois interpretadores locais consultados: suíte pytest completa NOT_RUN localmente, CI do GitHub pendente de revisão do SHA da PR. Sem instalar pacotes. independent: false. R$0 incremental de chamadas, zero inferências, GPU ou render; fatura das contas e consumo acumulado de horas UNKNOWN.
- Rollback: remover apenas os novos arquivos de laboratório/teste e reverter os apontamentos sanitizados desta PR; nenhuma migração de estado, alteração de configuração ou runtime MVP1–3.

## Auditoria transversal e não adoção

Biblr `vbp/llm.py` (`cd0d8a2a1190fe228c7f7a9caa26bc4d6cae3efd`), `vbp/multimodal/catalog.py` (`9f61b7d1891df5d5fde513a7287b2f36fd01b7c4`), `router.py` (`af8142a1b3e8d6fb34a1a747aa320e23e368aec5`), `llm.py` (`4cb8215ca5c3ecb4cdd3a8cdc74667b82b06955c`): REUSE dos contratos e da política existentes, sem mover fontes privadas ou criar gateway. GovernedLLMClient é de uma chamada autorizada, sem retry/fallback; planejamento de contingência não autoriza novas chamadas. O relatório é ferramenta de configuração offline, não Observability/Budget/ledger alternativos. Conformidade com Perennial Adaptive Enterprise: portabilidade, isolamento, preços desconhecidos recusados, reversibilidade.

AVP #117/#118 e matriz [#398](M4-05-PROVIDER-RESILIENCE-AND-REUSE.md) preservam decisões CAPTURE-ONLY. ICS pausado, PIA congelado: auditorias transversais anteriores utilizadas como referência documental proporcional; não reabertas nesta PR, sem nova evidência de código ou licença nesses repos, sem implementar/copiar ativos. 9Router/local-first permanecem referências HOLD; OmniRouters não presumido independente de Compute; JSON2Video só composição posterior.

Fontes públicas de configuração consultadas em 27/12/2026: [Cloudflare Model Search](https://developers.cloudflare.com/api/ai/models/methods/list/), [OpenAI compatibility](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/), [Hugging Face routing](https://huggingface.co/docs/inference-providers/routing), [Hugging Face billing](https://huggingface.co/docs/inference-providers/pricing), [Groq OpenAI compatibility](https://console.groq.com/docs/openai), [OpenRouter API](https://openrouter.ai/docs), [Gemini API](https://aistudio.google.com/docs), [OpenAI API](https://platform.openai.com/docs). Endpoints públicos são referências, não garantia de preço, limite ou compatibilidade JSON; não foi feita auditoria de termos/comercial por conta/modelo. HOLD integração viva.

## Próxima ação única

Founder revisa esta PR de código e relatório da CI e decide merge; até lá não executar o CLI no ambiente do Founder nem fazer nova chamada. Após integração, reconciliar canônicos AVP com R3/Cloudflare/prontidão, verificar saldo/prazo antes de preflight delimitado. A próxima decisão sobre inferência exige elegibilidade/cota/direitos/custo R$0 e autorização específica; reserva paga só com teto financeiro novo expresso. Nenhuma mudança automática de WIP, prazo, limite, prioridade, faturamento ou aceite M4-05.
