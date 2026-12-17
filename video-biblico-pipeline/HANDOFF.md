# HANDOFF — Video Bíblico Pipeline

> Documento de continuidade para qualquer pessoa ou IA (Claude, ChatGPT, Gemini, Codex, Cursor…) que assumir o projeto.
> **Leia este arquivo inteiro antes de propor qualquer mudança.** Depois leia `AGENTS.md` e `docs/DECISIONS.md`.

**Versão declarada do pacote:** `0.3.0` (sem novo release nesta atualização) · **Data do handoff:** 2026-12-16 · **Idioma:** português do Brasil
**Estado SDD:** PRD, TechSpec e plano em **rascunho — pendentes de aprovação do owner** (ver seção 9).

---

## 1. Resumo em 30 segundos

O owner (programador, faz automação com Python/APIs/GitHub Actions) quer gerar renda com conteúdo automatizado por IA.
Depois de analisar o mercado de "canais dark", a decisão foi **não** fazer uma fábrica de vídeos genéricos, e sim:

1. Um **canal educativo de narrativas bíblicas** (vídeos longos, imagem + narração, storyboard cinematográfico),
   produzido por este pipeline com **revisão teológica humana obrigatória**;
2. Usar o canal como **topo de funil** para um produto de **ticket alto em coprodução** (formação para pastores/líderes),
   onde um especialista entra com autoridade e o owner entra com conteúdo, funil e automação.

Este repositório é a **máquina de produção** (item 1). O item 2 ainda está em fase de validação (entrevistas).

## 2. Como a decisão foi tomada (contexto da conversa)

| Etapa | O que o owner trouxe | Conclusão |
|---|---|---|
| 1 | Post do LinkedIn: canal dark 100% IA com 30M de views no 1º mês | Nos comentários, o autor revelou **R$885** de receita no mês → ~R$0,03 por mil views (Shorts). Viralizar não paga sozinho; há viés de sobrevivência. |
| 2 | Comentários: canais banidos, canais que "morreram do nada" após R$40k | Audiência alugada do algoritmo some quando ele muda. Política do YouTube endureceu em 2026 (ver `docs/RESEARCH.md`). |
| 3 | Comentário de Rafael Targino: só 2 jeitos de monetizar conteúdo bom | (a) conexão + entretenimento com valor; (b) nicho de ticket alto com proposta de valor forte. Caminho (b) escolhido como principal. |
| 4 | Perfil do owner (perguntas objetivas) | Objetivo: **testar e aprender**. Tempo: **5–15 h/semana**. Orçamento: **R$100–500/mês**. Habilidade: **programação/automação**. |
| 5 | "Canal evangélico é o maior nicho" | Público enorme (Censo 2022: 26,9%), mas saturado de fábricas de isca emocional. Ângulo escolhido: **educativo** (contexto histórico, personagens, geografia), não devocional genérico. |
| 6 | Owner é do público-alvo (evangélico) | Vantagem: valida teologia, fala a língua, tem rede (igreja). Vira o **controle de qualidade teológico** do pipeline. |
| 7 | Aula "Tríade A.E.I." (Autoridade, Entretenimento, Informação) | IA automatiza bem o **I**, parcialmente o **E**, quase nada do **A**. Canal dark puro = só I → morre. Modelo híbrido: máquina faz o I; camada humana leve faz A e E (voz, nome, testemunhos, bastidores). |
| 8 | PDF "Estudo de caso do 0 aos 5 dígitos" (canal de filosofia, imagem + narração, 30 min/dia) | **Copiar:** formato longo, thumbnail imagem + 2–3 palavras, estrutura de roteiro com ganchos/transições, padrões de título. **Não copiar:** atribuições inventadas a autoridades, prompt de fofoca ("rumores/controvérsias"), "censura" para driblar diretrizes. Ver ADR-011. |
| 9 | Slide "Religião em coprodução" (formação para pastores circulada) | Ideia mais forte do conjunto: ticket alto + autoridade de terceiro + habilidades do owner. Cuidados: credibilidade do coprodutor, diferenças doutrinárias, não competir com seminários (focar no prático). |
| 10 | Material de storyboard (12 tipos de enquadramento) | Vira o "diretor automático": regras palavra-gatilho → plano (ângulo baixo = poder, alto = vulnerabilidade, close = detalhe…). Diferencia das fábricas de slideshow. |
| 11 | Repositórios do owner (Fitness-Manager, digisystem-jobs-engine, Spec) | Padrões reaproveitados: pipeline coletar→planejar→redigir→validar→publicar, DRY_RUN padrão, fallback com circuit breaker, Telegram com allowlist e confirmação, LLM local, SQLite append-only, método SDD. Ver `docs/REUSE.md`. |

## 3. O que o produto é (e não é)

**É:** pipeline local-first que transforma uma pauta (título, tema, referências bíblicas) em vídeo pronto:
roteiro validado → storyboard com enquadramentos → **aprovação humana** → imagens → narração → render com
movimento de câmera, legendas e thumbnail → publicação no YouTube (privado/agendado).

**Não é:** gerador de "slop", bot de isca emocional, nem sistema que publica sem uma pessoa revisar.

## 4. Estado do desenvolvimento (honesto)

### Continuidade técnica — ingestão curada de fontes DSS001 (2026-12-16)

- PR #93 permanece Draft e sem merge. Branch `feat/research-to-script-editorial-profiles`; HEAD documental mais recente consultado: `e0fda18fc50bc32b597c45804651bbd426b8a4ef`.
- Implementado `python scripts/vbp.py research ingest-url`: captura uma URL HTTP(S) pública explicitamente indicada, usa o mesmo fetcher com validação de endereços públicos/SSRF, limite de redirecionamentos, timeout e 5 MiB; extrai texto/PDF, gera chunks e persiste URL canônica, SHA-256 e evidências no SQLite existente.
- A captura exige `--confirm-network`, não chama LLM e mantém a fonte como `UNVERIFIED`. IDs são determinísticos; reexecução com URL e conteúdo iguais é idempotente. Testes verificam captura, hash, isolamento por perfil, idempotência e bloqueio sem confirmação de rede.
- Criado `docs/episodes/DSS001/research/SEED-SOURCE-REGISTER.md` com seis fontes identificadas e `INGESTION-RUNBOOK.md` com sequência CMD, backup, captura, revisão e gates. **As fontes ainda não foram capturadas no workspace local do owner**; documentação e URLs verificadas não equivalem a ingestão operacional.
- A CI do commit de código `a0ff048ac22ead6f9f8d37c8d04f88b8cf8ff528` concluiu SUCCESS: **667 testes PASS em 26,13 s** (inclui duas demos sintéticas). Os commits de documentação posteriores culminaram no HEAD `e0fda18`; a CI desse HEAD ainda deve ser conferida.
- A CI de `a3b21cb` havia falhado apenas por trailing whitespace no registro de fontes; corrigido em `95bc1d1e14e38cf1dc46837151b8b00b3d789416`, com push e pull-request SUCCESS.
- Main preservada em `6aa547db4107da3ed92d1ce5971593d24c028212`. Comparação atual: 223 commits à frente, 0 atrás; 42 arquivos alterados. Não fazer merge enquanto a CI do HEAD exato não estiver verde e a integração não for deliberada.
- Próximo passo operacional: executar o runbook no ambiente local com backup e somente captura de URLs curadas. Antes de Knowledge Builder, confirmar que a cadeia LLM não contém fallback remoto, mantendo orçamento incremental de R$ 0. TTS, imagens, render, publicação e ativação de History/Science continuam fora desta etapa.

### Atualização de continuidade — 2026-12-16
### Continuidade técnica — evolução PDF Research Intelligence

- HEAD da PR #93 atualizado para `b4f78f51e55bcc714709db5309ae4cd340777d31`.
- Adicionada ingestão de PDF local e web por dependência opcional `pypdf` (`pip install -e .[pdf]`); a instalação base continua sem dependência obrigatória de PDF.
- Segurança/limites: assinatura `%PDF-`, PDFs criptografados recusados, máximo 500 páginas e 2 milhões de caracteres extraídos; arquivo continua sujeito ao limite padrão de 5 MiB.
- Cada página com texto recebe marcador interno `[[BIBLR_PAGE:N]]`; o chunker gera locator `PAGE` e preserva a página ativa mesmo quando o chunk começa depois do marcador.
- PDFs sem camada textual são recusados com mensagem explícita; OCR não foi implementado. Tabelas, notas e layout acadêmico ainda precisam de validação em documentos reais.
- Testes adicionados com leitor PDF simulado para extração, PDF web, recusa de PDF sem texto, locadores por página e captura HTTP PDF com limite de bytes.
- CI run #885 encontrou 611 PASS / 1 FAIL: o teste antigo `test_rejects_unsupported_extension` ainda tratava `.pdf` como extensão proibida. A expectativa foi corrigida para `.docx` e foi adicionado teste separado para assinatura PDF inválida.
- Novo HEAD: `20b42a7d2ba6ae627b540d88d17d1d335ed9b263`. CI push #888 e pull-request #889 estão QUEUED; ainda sem resultado. Não declarar a expansão PDF aprovada.
- A CI conhecida de 608 testes permanece vinculada ao SHA anterior `1a4cca5c0628118ca65343c8cc8158700464de6d`; não usar esse resultado como prova da expansão PDF.
- Próxima etapa técnica: obter CI verde no HEAD atual, depois validar PDFs acadêmicos reais e executar pesquisa DSS001 com revisão humana das fontes/claims.
- PR #92 segue Draft: CVI-19 V2 aguarda aprovação humana; não iniciar geração de imagens/voz/render final como se o gate estivesse liberado.
- `main` preservada em `6aa547db4107da3ed92d1ce5971593d24c028212`; sem merge automático.


- PR #92 (docs/dss001-editorial-reconciliation-2026-12-16) permanece Draft. A reconciliação editorial do DSS001 não equivale à homologação audiovisual. A auditoria documental do storyboard de 27 cenas está registrada; CVI-19 V2 ainda requer aprovação humana.
- A falha de CI da PR #92 por trailing whitespace foi corrigida em quatro documentos; revalidar o novo HEAD antes de qualquer decisão de merge.
- PR #93 (feat/research-to-script-editorial-profiles) foi aberta em Draft, sem merge. Implementa perfis editoriais, namespace de fontes no Research Store, descoberta web limitada e integração opcional de claims/evidências ao roteiro segmentado.
- Perfil biblr-biblical ativo. biblr-history e biblr-science são templates draft; não ativar.
- O roteiro só usa claims com suporte DIRECT no perfil selecionado, exige referências/claim IDs por seção e grava research_manifest. As avaliações e fontes permanecem pendentes de revisão humana.
- research.require_evidence=false por padrão para preservar compatibilidade. A ativação local do DSS001 exige corpus real, Knowledge Builder concluído e pelo menos seis claims DIRECT.
- CI da PR #93: PASS no HEAD 7252644b488dc30dc6959a82b52fe8a6a2ba28c8 — 608 testes aprovados em 14,56s; dois workflows no mesmo SHA concluíram SUCCESS.
- Não declarar o DSS001 produzido: imagens reais, TTS real, render final, Shorts e pacote de distribuição continuam sem homologação operacional nesta branch.


### Implementado e testado (baseline do ZIP recebido em 2026-12-02: `python -m pytest -q` = 85 testes PASS; `python scripts/vbp.py demo` = PASS após gate humano simulado no fluxo isolado da demo)
- Estado em SQLite: episódios, eventos **append-only** (triggers impedem UPDATE/DELETE), artefatos com hash de entrada, aprovações, cache de LLM.
- Camada de LLM portátil: `openai_compat` (Ollama/LM Studio/Groq/OpenRouter), `gemini`, `fake`; fallback com circuit breaker; cache por hash; extração robusta de JSON.
- Roteiro: prompt com guia editorial, validação determinística (campos, 6–8 seções, referência por seção, livro/capítulo válidos, frases de isca proibidas, duração estimada), regeneração com feedback limitada a 2 tentativas, diagnóstico ao bloquear.
- Storyboard: divisão em cenas, regras de enquadramento com explicação (regra + palavra-gatilho), restrição de variedade, ficha de personagens com seed fixa, LLM só descreve composição (não pode trocar plano), degradação graciosa se o LLM falhar.
- Gate humano: aprovação selada por SHA-256 de roteiro+storyboard; mudou o conteúdo → aprovação perde validade; pedido de ajuste volta como feedback para o LLM.
- Mídia: imagens placeholder/externo, narração silêncio/externo, render ffmpeg por cena com Ken Burns por plano (H.264 veryfast), concat, legenda SRT embutida, thumbnail com texto.
- Publicação em **DRY_RUN** (gera `publish_plan.json`); envio sempre `private` + `containsSyntheticMedia`.
- Observabilidade: run_id, eventos JSONL + SQLite, `run_summary.json`, `*.explain.json`, `vbp report`, `vbp explain --timeline`, `vbp doctor`, redação de segredos.
- Orçamento por execução (chamadas, tokens estimados, custo, tentativas, cenas, tempo) → BLOCKED com diagnóstico.
- CI no GitHub Actions (`.github/workflows/ci.yml` na raiz). A execução mais recente consultada para a main (commit `9f197fb68e465f03921babe4f504c370ea7d0a74`, run 101) concluiu `success`, incluindo instalação, suíte de testes e duas execuções da demo. A contagem exata de testes não foi recuperada do log nesta auditoria; não inferir que permanece em 85.
- 0.2.0 (2026-11-27; baseline histórico de 50 testes; `demo` duas vezes seguidas; `independent: false`): cache de mídia por
  conteúdo, proteção contra reenvio, `pronuncia`, `licencas.csv`, referências/créditos na descrição, validação do
  agendamento e trava de tema repetido. Detalhes no CHANGELOG.

### Implementado, mas NOT_RUN (sem ambiente para testar aqui)
- Chamada real a Ollama/LM Studio/Groq/Gemini (código pronto; testado só com provedor fake).
- Provedor de imagens `a1111` (API Automatic1111/Forge) — confirmar payload com a sua versão.
- Narração `piper` (TTS local) e `edge` (serviço online via `edge-tts`).
- Upload real no YouTube (`--live`), thumbnail e legenda via API — exige OAuth do Google. Confirmar que o campo `status.containsSyntheticMedia` é aceito pela versão atual da API.
- Telegram (`telegram-review` / `telegram-poll`).

### Não implementado (próximos passos sugeridos)
- Provedor de imagem ComfyUI e LoRA de personagem para consistência forte.
- TTS de melhor qualidade (avaliar opções locais/pagas e licença comercial da voz).
- Bot de devocional diário (WhatsApp/Telegram) — esqueleto existe no Fitness-Manager.
- Métricas pós-publicação (YouTube Analytics: retenção, CTR) para fechar o ciclo de aprendizado.
- Página de captura / lista própria (audiência que não depende do algoritmo).

### Verificação adicional do ZIP recebido (2026-12-02)

- `python -m pytest -q`: **85 passed**.
- `python scripts/vbp.py doctor`: Python, FFmpeg, FFprobe, Pillow, workspace e renderer builtin PASS; configuração local NOT_RUN (usado `pipeline.example.toml`); endpoint LLM local NOT_RUN; `GEMINI_API_KEY` ausente (FAIL apenas para a verificação de credencial Gemini).
- `python scripts/vbp.py demo`: primeira execução bloqueada no gate humano, conforme esperado; segunda execução da demo passou pela aprovação simulada, gerou MP4 e concluiu o fluxo DRY_RUN.
- Integrações pagas/reais, OAuth e publicação externa: **NOT_RUN**. Nenhuma chamada paga foi executada.
- Revisão/implementação independente: **independent: false**.

## 4.1 Extensão arquitetural proposta para 0.4.0

Documento de referência: `docs/ARCHITECTURE-EXTENSION-0.4.0.md`. A proposta combina RAG com fontes/citações rastreáveis, métricas adicionais, Content Quality Gate (qualidade, credibilidade e ética) e sandbox de arquivos.

Auditoria da cópia atual: `vbp/obs.py`, `vbp/budget.py`, `vbp/asset_registry.py`, `vbp/assets.py`, `vbp/compliance.py`, `vbp/approval.py` e `vbp/evidence.py` já cobrem partes importantes. Reutilizar esses módulos; não criar observabilidade, orçamento, procedência de mídia ou aprovação paralelos. O registro de fontes editoriais deverá ser distinto do registro de licenças de assets.

A proposta é documental e ainda não implementada em código. Não importar o stack Django/EpochDB/infraestrutura multi-tenant do Batente-Harness; aproveitar apenas padrões conceituais, sujeito à análise de licença antes de qualquer cópia literal. A `main` não deve ser alterada diretamente: implementar em branch e PR após aprovação do owner.

### Correções HIGH do PR #79 — 2026-12-11

- Branch local `codex/pr79-high-fixes` baseada em `31512af`. Tarifa Fish por modelo, procedência Fish/Chirp, nova revisão do perfil documental legado e reconciliação local de pagamentos registrados.
- Os três defeitos foram reproduzidos na base, em isolamento de rede. Use `docs/PR-79-HIGH-FIXES.md` para comandos e resultados.
- Próxima etapa: revisar as correções em segunda auditoria independente. Validação Windows nativa, documentação comercial de voz, captura e faturamento reais continuam NOT_RUN. Transporte remoto bloqueado.

### Segunda rodada do PR #79 — 2026-12-11

- A cotação Fish usa uma referência de preços versionada e um piso conservador. O contexto de narração é revalidado sob o lock da ficha antes do despacho.
- Fish e Chirp exigem evidência externa aprovada pelo responsável. A recuperação de reservas interrompidas é manual e preserva cobranças incertas.
- A segunda rodada está na branch local `codex/pr79-high-fixes`. Comandos, evidências e condições operacionais estão em [PR-79-SECOND-ROUND-FIXES](docs/PR-79-SECOND-ROUND-FIXES.md). Próxima etapa: revisão independente.

### Quarta rodada do PR #79 — 2026-12-11

- A recuperação de fichas preserva os arquivos canônicos Charon e mantém journals incompatíveis para inspeção.
- O SQLite bloqueia reenvio de cenas já comprometidas em execuções interrompidas. O benchmark registra falhas do ledger por captura.
- A branch local `codex/pr79-high-fixes` segue para nova revisão independente. Evidências, testes e pendências estão no [relatório da quarta rodada](docs/PR-79-FOURTH-ROUND-FIXES.md).

### Quinta rodada do PR #79 — 2026-12-11

- O ledger Fish/Chirp passa a exigir provisionamento explícito e conferência do histórico quando restaurado.
- Charon exige aprovação humana vinculada ao texto, à referência, à voz e ao modelo. Journals não podem promover direitos.
- Procedimentos, testes offline e pendências no [relatório da quinta rodada](docs/PR-79-FIFTH-ROUND-FIXES.md). Próxima etapa: revisão independente por terceiro.

### Sexta rodada do PR #79 — 2026-12-11

- Capturas e autorizações Charon exigem autoridade externa com sequência monotônica e CAS. O pacote não inclui backend local de contingência.
- O contrato e os ensaios sintéticos estão prontos para revisão por terceiro. O adapter e o provisionamento real continuam NOT_RUN.
- Consulte o [relatório da sexta rodada](docs/PR-79-SIXTH-ROUND-FIXES.md) para recuperação e revogação.

### Sétima rodada do PR #79 — 2026-12-11

- A última decisão de envio do Charon passa pelo gateway atômico da autoridade, com transporte local vedado e sem backend provisionado.
- Revogação anterior ao início bloqueia. Resultado incerto mantém a reserva para reconciliação. Veja [o relatório da sétima rodada](docs/PR-79-SEVENTH-ROUND-FIXES.md).
- Próxima etapa: revisão por terceiro e validação do backend quando houver provisionamento autorizado.

### Oitava rodada do PR #79 — 2026-12-11

- O contrato do gateway verifica o escopo aprovado antes de emitir tickets e limita o áudio por bytes recebidos.
- Um ensaio com subprocessos validou tickets, revogação e idempotência depois de encerrar o gateway sintético abruptamente.
- Evidências e pendências estão no [relatório da oitava rodada](docs/PR-79-EIGHTH-ROUND-FIXES.md). O backend real permanece indisponível.

### Nona rodada do PR #79 — 2026-12-11

- Instâncias sintéticas do gateway usam transações SQLite compartilhadas. O pipeline valida RIFF/WAV antes de publicar áudio Charon.
- Veja [o relatório da nona rodada](docs/PR-79-NINTH-ROUND-FIXES.md) para testes e pendências. A revisão independente e a homologação do backend real seguem pendentes.

## 5. Estrutura do repositório

```
vbp/            código (config, obs, budget, state, llm, bible_refs, script, storyboard, media, approval, publish, pipeline, cli, demo)
prompts/        editorial.md (regras do canal), roteiro.md, storyboard.md, revisao.md (checklist humano)
config/         pipeline.example.toml (copie para pipeline.toml)
data/           pauta.example.csv (5 episódios de exemplo)
tests/          85 testes offline verificados no ZIP recebido (unidade, integração, E2E com ffmpeg real)
docs/           DECISIONS (ADRs), ARCHITECTURE, OBSERVABILITY, EFFICIENCY, RESEARCH, STRATEGY, REUSE, RUNBOOK
tasks/prd-pipeline-video-v1/   prd.md, techspec.md, tasks.md (padrão SDD do owner)
```

## 6. Como rodar

```bash
python scripts/vbp.py doctor          # health check
python scripts/vbp.py demo            # ponta a ponta, sem internet, sem custo (vídeo em workspace-demo/)
python scripts/vbp.py init            # cria config/pipeline.toml e .env
python scripts/vbp.py import-pauta data/pauta.example.csv
python scripts/vbp.py run -e EP001    # para no gate humano
# leia workspace/episodios/EP001/roteiro.md com prompts/revisao.md
python scripts/vbp.py approve EP001 --por "Seu Nome"     # ou: reject EP001 --motivo "..."
python scripts/vbp.py run -e EP001    # imagens → narração → render → publish_plan (DRY_RUN)
python scripts/vbp.py explain EP001 --timeline
python scripts/vbp.py report
```

## 7. Plano de 90 dias (acordado na conversa)

- **Mês 1:** pipeline mínimo rodando com LLM local + imagens reais; protótipo do bot devocional testado com 10–20 pessoas da igreja.
- **Mês 2:** 3–4 vídeos/semana; making-of semanal no LinkedIn; GitHub como vitrine.
- **Mês 3:** decidir com dados (retenção, não views): canal (vídeo longo, talvez versão em inglês), bot (audiência própria) ou serviço/coprodução.
- **Em paralelo (validação do negócio):** conversar com 5–10 pastores ("qual a maior dificuldade do ministério que ninguém te ensinou?"); mapear 1–2 possíveis coprodutores; aula ao vivo gratuita como teste.

## 8. Perguntas em aberto (decisões do owner)

1. Qual tradução bíblica usar e qual licença permite uso em vídeo? (Hoje: parafrasear + citar referência; citação ≤ 25 palavras.)
2. Voz: TTS (qual, licença comercial?) ou a voz do próprio owner (mais autoridade — tríade A.E.I.)?
3. Nome, identidade visual e estilo de imagem do canal.
4. Começar só em português (revisão teológica mais segura) e avaliar inglês depois? (Recomendação: sim.)
5. Quanto de "camada humana" (voz, nome, bastidores) o owner topa expor?
6. Coprodução: quem é o especialista? Qual o recorte (pregação, liderança, aconselhamento, gestão, comunicação/mídia para igrejas)?

> Privacidade: este handoff menciona contexto pessoal do owner (fé, orçamento). Se o repositório for público, avalie deixar este arquivo genérico ou o repositório privado.

## 9. Gates SDD (padrão MYK do owner)

| Gate | Status | Observação |
|---|---|---|
| PRD | `DRAFT` | `tasks/prd-pipeline-video-v1/prd.md` — aguardando aprovação do owner |
| TechSpec | `DRAFT` | reflete o protótipo 0.1.0 |
| Plano de tarefas | `DRAFT` | tasks 1–8 implementadas como protótipo; 9+ pendentes |
| QA | `PARTIAL` | testes automatizados PASS; itens NOT_RUN listados na seção 4 |
| Review independente | `NOT_RUN` | `independent: false` — mesmo agente implementou e revisou |
| Release/produção | `BLOCKED` | exige aprovação do owner, OAuth do YouTube e QA dos itens NOT_RUN |

**Desvio de processo declarado:** o código 0.1.0 foi escrito antes da aprovação formal do PRD, como **spike/protótipo**
para validar a viabilidade técnica. Nenhuma aprovação retroativa foi inventada.

## 10. Prompt de continuidade (cole em qualquer IA)

```
Você vai continuar o projeto "Video Bíblico Pipeline". Antes de qualquer coisa, leia nesta ordem:
HANDOFF.md, AGENTS.md, docs/DECISIONS.md, tasks/prd-pipeline-video-v1/prd.md e techspec.md.
Regras: siga as ADRs aprovadas; não remova o gate humano nem o DRY_RUN padrão; não exponha segredos;
toda mudança de comportamento precisa de teste (python -m pytest) e de atualização do HANDOFF (seção 4) e do CHANGELOG.
Relate resultados como PASS/FAIL/BLOCKED/NOT_RUN, separando o que foi medido do que foi estimado.
Minha tarefa agora é: <descreva aqui>
```


## 11. Atualização 0.2.1 — 2026-12-02

- **Mudança:** o orçamento de tempo é conferido antes e depois de cada etapa, incluindo renderização e mídia local; os limites rejeitam valores inválidos; respostas HTTP de LLM são limitadas a 2 MB.
- **Explicabilidade:** `docs/OBSERVABILITY.md` esclarece que a trilha registra regras, proveniência, checks e evidências, sem armazenar cadeia de pensamento privada.
- **Verificação:** `python -m pytest -q` — 54 testes PASS; `python scripts/vbp.py demo` — primeira execução bloqueada corretamente no gate humano e segunda execução PASS, com etapas idempotentes puladas.
- **Revisão independente:** pendente; a implementação e a revisão foram feitas na mesma sessão.
- **Próxima ação:** validar provedores reais e renderizações longas com limites de tempo e resposta configurados; manter `DRY_RUN` como padrão.


## 12. Estado atual — 2026-12-02 (substitui contagens antigas acima)

- **Versão atual:** `0.3.0`. O projeto principal está em `video-biblico-pipeline/`; a pasta `Biblr-Piloto-Render-Rute/` é um piloto arquivado.
- **Voice Lab:** dez perfis PT-BR, adaptadores Gemini TTS, Fish Audio e ElevenLabs, catálogo, fichas, auditoria e seleção condicionada a direitos. `voice generate` é DRY_RUN por padrão.
- **Renderers:** API 1, registry de plugins por entry points, allowlist explícita; FFmpeg builtin permanece padrão. Three.js, HyperFrames e Blender ainda não estão instalados.
- **Compliance:** preflight editorial, direitos, procedência, divulgação de IA e revisão integral; aprovação vinculada ao hash e gate humano para LIVE.
- **Roteiro:** prompt anti-slop, POV integrado ao texto falado e CTA contextual integrado à conclusão.
- **Correção desta revisão:** a demo estava bloqueada por excesso de palavras no roteiro de um minuto; o gerador fake foi ajustado e recebeu teste de regressão.
- **Verificações nesta revisão:** `python -m pytest -q -ra` — 69 testes PASS; `python -m compileall -q vbp scripts` — PASS; `python scripts/vbp.py demo` — primeira execução bloqueada corretamente no gate humano e segunda execução PASS; Voice Lab DRY_RUN — 30 chamadas planejadas, estimativa US$ 0,246084 com tarifas configuradas consultadas em 02/12/2026; nenhuma chamada externa.
- **Fitness Manager relacionado:** 80 testes PASS e 21 subtests PASS; smoke tests de iniciante, retorno após pausa e bloqueio por dor executados em banco temporário.
- **Limitações:** TTS real, seleção auditiva de vozes, Telegram, OAuth/YouTube e upload real permanecem NOT_RUN até configuração de credenciais e revisão humana.
- **Revisão independente:** pendente.
- **Próxima ação:** configurar as chaves TTS, gerar uma amostra real de cada provedor com teto conservador, reconciliar a cobrança nos painéis e só então autorizar o lote de 30.


## Anexos externos avaliados
- `docs/HYPERFRAMES-ADOPTION-REVIEW.md`: material Meu Estilo/HyperFrames avaliado como renderer alternativo; não instalado.
- `docs/VOICE-LAB.md` continua sendo o ponto de entrada da biblioteca de vozes.


## 13. Atualização 0.3.0 — Engine Registry (2026-12-02)

- **Mudança:** criado contrato `vbp.renderers` API 1, registry de plugins por entry points, allowlist explícita, renderer FFmpeg nativo e comando `vbp renderers`. O FFmpeg continua padrão. Three.js, HyperFrames e Blender estão documentados como alvos, sem afirmar que os adaptadores estejam instalados.
- **Preflight e verificação:** renderer valida assets antes da execução; o resultado precisa ficar dentro da pasta do episódio; `probe` do plugin e `ffprobe` independente verificam o artefato final. Engine, versão, estimativa e dados medidos são gravados no evento `render_completed` e em `video.mp4.explain.json`.
- **Verificação:** `python -m pytest -o addopts='' -q -ra` — 75 passed; `python scripts/vbp.py demo` — primeira execução BLOCKED no gate humano, segunda PASS após aprovação exclusiva da demo; `python scripts/vbp.py renderers` — FFmpeg builtin disponível; `python scripts/vbp.py doctor` — Python, FFmpeg, FFprobe, Pillow, workspace e renderer PASS. A chave Gemini está ausente, portanto a integração externa permanece NOT_RUN.
- **Revisão independente:** pendente; implementação e verificação foram executadas na mesma sessão.
- **Segurança:** plugins Python executam no processo do Biblr; allowlist é controle de carregamento, não sandbox. Somente instalar plugins revisados.
- **Próxima ação:** implementar primeiro um plugin Three.js em pacote separado, com render em subprocesso isolado e testes de compatibilidade; não alterar o renderer padrão até comparar qualidade, duração, RAM e confiabilidade.


## 14. Baseline técnico e primeiro ciclo de correção — 2026-12-02

- **Snapshot auditado:** ZIP `Biblr-baseline-audit.zip`, gerado pelo owner após sincronizar `main`; o ZIP não contém metadados Git, portanto o hash do commit não é verificável dentro do arquivo. O terminal informado pelo owner indicava `main` em `4581201`.
- **Testes antes da correção:** 75/75 PASS em ambiente Linux, Python 3.13.5, FFmpeg e FFprobe disponíveis.
- **Compilação:** `python -m compileall -q vbp scripts` — PASS.
- **Doctor:** Python, FFmpeg, FFprobe, Pillow, workspace e renderer FFmpeg — PASS; endpoint LLM local — NOT_RUN; chave Gemini ausente — FAIL/integração externa NOT_RUN.
- **Renderers:** `vbp renderers` — FFmpeg builtin selecionado e disponível.
- **Demo:** `vbp demo` — primeira execução BLOCKED corretamente no gate humano; segunda execução PASS após aprovação isolada da demo. O MP4 de demonstração foi 640×360, aproximadamente 47,18 s, com imagens placeholder e faixa de áudio silenciosa. Isso valida o fluxo técnico de demonstração, não a qualidade de um episódio real.
- **Padrão do MVP:** duração-alvo de 12 minutos (configurável; dentro da faixa aprovada de 8–15 minutos).\n- **Achado corrigido neste ciclo:** o template colocava `duracao_alvo_min`, `palavras_por_minuto` e `palavras_por_cena` em `[render]`, mas roteiro, storyboard, narração e hashes de configuração liam esses valores de `[video]`. Os valores customizados podiam ser ignorados. O template agora usa `[video]`; configurações locais antigas em `[render]` são migradas, com precedência para valores explícitos em `[video]`.
- **Testes após a correção:** 78/78 PASS; demo novamente PASS.
- **Não executado:** LLM externo, TTS real, geração real de imagens, OAuth/YouTube LIVE, Telegram, publicação em outras plataformas, piloto Rute 1, produção longa e revisão humana audiovisual de um episódio real.
- **Próxima ação prioritária:** produzir e revisar um episódio real em PT-BR com mídia e voz reais; só depois implementar derivados verticais independentes (Shorts/Reels/TikTok). Não iniciar ainda dashboard avançado, ML, DevOps Agent, Cybersecurity Agent ou migração cloud.
- **Prioridade do MVP:** este registro substitui a recomendação anterior de priorizar um plugin Three.js como próxima ação imediata. O FFmpeg continua sendo o renderer padrão até haver comparação controlada de qualidade, custo, RAM e confiabilidade.


## Próximo ciclo — integração Voice Lab ao pipeline

- ElevenLabs está ligado ao estágio `NARRACAO` por perfil Voice Lab selecionado e auditado.
- `--tts-live` autoriza TTS pago separadamente de `--live` (publicação).
- Antes de chamadas, o pipeline verifica direitos/evidência, auditoria, voice ID, preço estimado, teto por episódio e limite de chamadas.
- Áudios MP3 por cena são cacheados por hash; sidecars guardam perfil, voz, modelo, texto/áudio hash e custo estimado.
- A primeira execução de produção ainda deve ser homologada pelo owner; não há chamada paga nem teste de áudio real nesta entrega.
- Gemini e Fish Audio permanecem no Voice Lab de amostras, sem integração no estágio de produção nesta fase.

## Extensão planejada — Audio Post-Production Engine

**Status:** especificação arquitetural documentada; implementação não iniciada.

O Biblr terá um módulo especializado de pós-produção vocal, complementar ao Voice Lab existente.

### Separação de responsabilidades

- **Voice Lab:** seleção de perfis, auditoria de vozes, direitos e geração TTS.
- **Audio Post-Production Engine:** análise, limpeza, equalização, compressão, de-essing, saturação opcional e controle de loudness.
- **Audio Quality Gate:** validação técnica e avaliação perceptiva.
- **Observer/Budget:** registro de execução, métricas, recursos e custos.

### Diretrizes

- Preservação do áudio original.
- Processamento adaptativo.
- Comparação A/B.
- Perfis configuráveis por tipo de narração.
- Métricas antes e depois do processamento.
- Reutilização da observabilidade existente.
- Ausência de dependências comerciais obrigatórias.
- Homologação humana da qualidade perceptiva.

Documento arquitetural: `docs/AUDIO-POST-PRODUCTION-ENGINE.md`.

Implementação planejada para o Marco 2, sem interromper as entregas prioritárias do Biblr 0.4.0.

Nenhuma funcionalidade deste módulo deve ser considerada implementada até sua efetiva homologação.

## BIBLR ENTERPRISE ARCHITECTURE

Arquitetura empresarial documentada em docs/enterprise/.
Consultar docs/enterprise/README.md.
Roadmap: docs/enterprise/ROADMAP-ENTERPRISE.md.
Autonomia supervisionada, infraestrutura hibrida e prioridade em confiabilidade.
As funcionalidades descritas como arquitetura-alvo dependem de implementacao.


## 15. Diretriz empresarial — Perennial Adaptive Enterprise (2026-12-03)

- **Decisão:** o owner aprovou `docs/BIBLR-PERENNIAL-ADAPTIVE-ENTERPRISE.md` como princípio empresarial e arquitetural obrigatório.
- **ADR:** registrada como ADR-018 em `docs/DECISIONS.md`, status `ACEITA`.
- **Princípio central:** tecnologia é substituível; conhecimento institucional é acumulativo; capacidade de adaptação é permanente.
- **Escopo:** independência tecnológica, contratos e adaptadores, memória institucional, aprendizado operacional mensurável, portabilidade de dados/infraestrutura, experimentação isolada, reversibilidade e governança de autonomia.
- **Limites:** não aprova migração cloud/multi-cloud, infraestrutura distribuída, novos custos, treinamento de modelos, agentes auto-modificáveis ou pivôs automáticos. Decisões materiais continuam sujeitas a aprovação explícita.
- **Invariantes preservados:** gate humano, DRY_RUN, determinismo primeiro, Budget, Observer, eventos append-only, aprovação selada por hash, segurança e fidelidade bíblica.
- **Estado desta entrega:** documentação proposta para integração; nenhuma funcionalidade operacional nova foi implementada ou homologada nesta etapa.
- **Próxima ação:** revisar os documentos na branch `docs/biblr-perennial-adaptive-enterprise`, executar `git diff --check`, confirmar que apenas os arquivos documentais esperados foram alterados, fazer commit e push e abrir PR para `main`.
- **Próximas fases:** PEA-02 inventário de dependências/contratos; PEA-03 memória institucional mínima; PEA-04 observabilidade de aprendizado; PEA-05 laboratório de experimentos; PEA-06 portabilidade validada; PEA-07 recomendações adaptativas; PEA-08 revisão estratégica recorrente. Cada fase exige auditoria e critérios de aceite próprios.


## 16. Estado de continuidade e governança — 2026-12-07

- **Main auditada:** `9f197fb68e465f03921babe4f504c370ea7d0a74` (merge do PR #23).
- **PRs recentes:** #22 (integração OpenRouter e tratamento de retries) e #23 (roadmap/ADRs de inteligência) estão incorporados à main. O PR #23 foi documental; suas ADRs 019–022 continuam propostas, pendentes de aprovação do owner.
- **CI:** run 101 da main concluiu SUCCESS. Os passos de instalação, testes e demo E2E foram concluídos. A contagem exata de testes não foi recuperada nesta consulta; consultar o log antes de registrar número.
- **Versão:** versão do pacote permanece 0.3.0. Não foi criada tag ou release. Identificadores v0.15 e 0.4.0 em branches/documentos não alteram a versão do pacote.
- **Releases:** nenhuma GitHub Release publicada na consulta de 2026-12-07.
- **Backlog:** consultar `docs/ROADMAP.md`; `tasks/prd-pipeline-video-v1/tasks.md` permanece o plano histórico do MVP, em DRAFT, e não é o backlog geral.
- **Branches:** consultar `docs/BRANCH-AUDIT.md`. Vinte e seis branches antigas foram comparadas com a main; vinte e cinco não têm commits exclusivos e uma branch divergente contém somente dois documentos de roadmap. Nenhuma branch foi excluída nesta auditoria.
- **Proteção da main:** GitHub retornou `protected: false`. A política desejada está em `docs/REPOSITORY-GOVERNANCE.md`, mas a alteração remota não foi aplicada pela conexão disponível.
- **Labels:** somente labels padrão do GitHub foram encontradas. Labels customizadas e milestones não foram criadas.
- **Trabalho desta fase:** documentação de governança em branch própria e PR; nenhum código de runtime, dependência ou versão do pacote alterado.
- **Próximos bloqueios:** aplicar proteção da main por configuração administrativa; revisar os dois documentos exclusivos da branch divergente; confirmar uso/PRs/automations antes de excluir branches antigas; executar baseline de testes em ambiente de desenvolvimento e registrar contagem; criar labels e milestones quando houver operação administrativa disponível.
- **Documentos novos:** `docs/VERSIONING.md`, `docs/ROADMAP.md`, `docs/BRANCH-AUDIT.md`, `docs/REPOSITORY-GOVERNANCE.md`.

> Regra de continuidade: nunca afirmar que testes foram executados localmente com base apenas no CI; nunca transformar proposta/roadmap em funcionalidade entregue; nunca excluir branches divergentes sem preservar seus commits exclusivos.

## 4.2 Consolidação documental do episódio DSS001 (2026-12-10)

- **Escopo:** consolidação exclusivamente documental dos artefatos de `docs/episodes/DSS001/`; nenhum código de runtime, configuração de provedor ou dependência foi alterado.
- **Referências:** `roteiro.json` agora associa referências específicas do storyboard ao gancho, às seis seções e à conclusão. `roteiro.md` apresenta as mesmas fontes organizadas por seção.
- **Auditoria:** `AUDITORIA-STORYBOARD.txt` foi regenerada a partir de `storyboard.json`; os 27 registros refletem os IDs, textos, enquadramentos, movimentos, referências, descrições e prompts atualmente versionados.
- **Verificações estáticas:** JSON parseado; 27 IDs únicos; 27 prompts presentes; 27 cenas com referências; referências genéricas removidas dos campos editoriais do roteiro e da auditoria.
- **Testes automatizados:** `NOT_RUN` nesta etapa de edição via GitHub; a validação CI do PR deve ser observada antes do merge. Nenhuma geração de imagem paga foi executada.
- **Gate humano:** DSS001 permanece `AGUARDANDO_APROVACAO`; esta consolidação não aprova o episódio nem autoriza geração paga/publicação.
- **Próxima ação:** revisar e aprovar o PR documental; após merge, retomar o primeiro lote controlado de imagens (cenas 1, 8 e 10), mantendo o gate humano e o Budget.


## 4.3 Estado local de CVI Híbrido V1.2 e storyboard DSS001 — 2026-12-10

> **Escopo e proveniência:** este registro documenta resultados observados no worktree Windows do owner. Na coleta, a branch local era `feat/biblr-mvp-cvi-integration`, com HEAD `d876639` (mesmo commit-base informado para `main`). As alterações CVI estavam no worktree, ainda sem commit/push; portanto não são declaradas como incorporadas à `main` nem como entregues por este repositório remoto.

- **Implementação local:** patch CVI Híbrido V1.2 aplicado em `vbp/storyboard.py`, `vbp/cvi.py`, `vbp/pipeline.py`, `prompts/storyboard.md` e testes/fixtures associados.
- **Versionamento de cache:** `STORYBOARD_RULES_VERSION = "7"`; resolver identificado como `cvi-v1.1` nos metadados observados.
- **Testes locais:** `uv run pytest -q` — PASS, suíte completa sem falhas, conforme saída apresentada pelo owner em 2026-12-10. A contagem exata não foi registrada; não inferir número.
- **Diff:** `git diff --check` não apresentou erro de whitespace; exibiu avisos de conversão LF/CRLF do Git para arquivos modificados.
- **Reconstrução DSS001:** `uv run python -m vbp.cli run --episode DSS001 --until STORYBOARD --rebuild-storyboard` — PASS (run `20261210-132754-c6227e`).
- **Integridade do roteiro:** SHA-256 de `workspace/episodios/DSS001/roteiro.json` permaneceu `a96637d4afb7582b9ac5fe81848e0fc5a346e719cd86d665bf3721711af3a608` antes e depois da reconstrução; o roteiro não foi alterado.
- **Storyboard resultante:** 19 cenas. No relatório apresentado, 14 descrições foram aceitas e 5 rejeitadas pelo validador. Permanecem problemas de composição repetitiva/genérica em cenas rejeitadas (1, 8, 10, 11 e 19); a qualidade visual do episódio ainda requer revisão e correção antes de aprovação.
- **Gate:** DSS001 continua sem aprovação humana registrada. Não executar imagens pagas, TTS LIVE, render final ou publicação antes da revisão/aprovação exigida.
- **Próxima ação técnica:** auditoria independente do CVI V1.2; corrigir composições rejeitadas; atualizar testes e documentação; só então preparar branch/PR de implementação. Não misturar esse código local não publicado com este registro documental.

## 4.4 Perfil de voz documental Charon — 2026-12-10

- **Perfil selecionado no Voice Lab:** `m-documentario-charon`; provedor `gemini`; voz `Charon`; preset de pós-processamento `charon-documentary-v1`.
- **Ficha local:** `workspace/voices/m-documentario-charon/ficha.json`. O perfil identifica `referencia.wav` como referência aprovada. O arquivo de áudio e a ficha local permanecem no workspace e não são copiados para o Git por esta atualização.
- **Caracterização aprovada pelo owner:** voz masculina adulta madura, grave moderada, com pausas deliberadas. Auditoria registrada: 4,0/5.
- **Referência master:** `A-documentary-48k.wav`, WAV mono, PCM 24-bit, 48 kHz; SHA-256 `b7771ef820fade744e74238a0281b24cc4c5ddbc39919569750821abfd109c3d`.
- **Masterização documental:** high-pass em 70 Hz; EQ em 140 Hz (+1,5 dB), 300 Hz (-1,5 dB) e 3.000 Hz (+1,5 dB); compressor (threshold 0,125; ratio 2,5; attack 15 ms; release 100 ms); loudness `I=-16 LUFS`, `TP=-1,5 dBTP`, `LRA=11`. Saída WAV mono, 48 kHz, PCM s24le. O original deve ser preservado.
- **Aceite de dados Gemini:** o owner aceitou em 2026-12-10 as condições aplicáveis ao Gemini API Free Tier. Esse aceite é separado da licença/direitos de uso da voz e não os comprova.
- **Direitos:** `confirmed=false`, status `pending_verification`. Não declarar licença comercial confirmada nem liberar produção com base apenas no aceite de dados.
- **DSS001:** a configuração local informada aponta `narracao.provedor = "gemini"` e `voice_profile = "m-documentario-charon"`. Na verificação registrada, não havia WAVs em `workspace/episodios/DSS001` nem em `workspace/runs`; nenhuma narração real de DSS001 foi gerada nesta etapa.
- **Controle de custo:** não foi executada chamada TTS nesta atualização. Manter DRY_RUN como padrão; qualquer chamada real depende de autorização explícita, orçamento e gates existentes.
- **Documento de referência versionado:** `docs/VOICE-PROFILE-CHARON.md` contém o resumo não binário do perfil. A ficha JSON integral, referências WAV e amostras continuam locais, fora do commit.

## 4.5 Estado desta atualização documental — 2026-12-10

- Esta branch registra HANDOFF, CHANGELOG e resumo documental do perfil Charon; não incorpora alterações de runtime CVI que ainda existem somente no worktree local do owner.
- A versão do pacote permanece `0.3.0`; não foi criada tag ou release.
- PR/CI devem ser revisados antes do merge. Revisão independente do CVI permanece `NOT_RUN`.

## 4.6 Verificação de continuidade em ambiente Cloud — 2026-12-10

- O PR #71 foi incorporado em `7b8985d`, com checks do PR e da main em PASS.
- O CVI V1.2 do Windows continua pendente de recuperação. A baseline Cloud
  paralela usa regras v5. Nela, a reconstrução determinística do roteiro
  versionado produziu 19 cenas e preservou seu hash. Esse roteiro difere do
  arquivo cujo hash foi registrado em 4.3. As decisões 14/5 e os cinco defeitos
  visuais do Windows permanecem NOT_RUN nesta instância.
- A pasta de Charon é o limite para o áudio de referência. A preparação de voz
  rejeita caminhos absolutos e referências que escapam dessa pasta, inclusive
  via symlink. O guia Voice Lab documenta a integração Gemini já disponível.
- PASS: `python -m pytest -o addopts='' -q` executou 315 testes nesta branch
  baseada em `7b8985d`. `git diff --check` passou. TTS real, imagens pagas,
  render final do DSS001 e publicação permanecem NOT_RUN. `independent: false`.
- Próxima ação: recuperar o diff v7 e o relatório de reconstrução do worktree
  Windows. Usar os textos e IDs dessa execução para revisar as cenas 1, 8, 10,
  11 e 19. Direitos da voz e aprovação do episódio continuam pendentes.

## 4.7 Recuperação CVI V1.2 a partir dos anexos Windows

- Branch de integração baseada em `dea9f0e`; PRs #71 e #72 incorporados e
  CI da base em PASS. O CVI recuperado usa regras 8 e resolver `cvi-v1.2`.
- O patch e o payload comum foram reconciliados; somente código, testes,
  fixture e prompt entraram. A implementação v5 Cloud continua separada.
  A referência documentada da v7/v1.1 é histórica. O ZIP-base do manifesto
  permanece indisponível.
- Os guards de reconstrução exigem um episódio e roteiro existente,
  bloqueiam aprovações registradas e impedem mídia e publicação na execução.
  O pacote de estabilidade cobre CANCELLED/130 e reinicialização de compliance.
- PASS: reconstrução determinística de 19 cenas do roteiro recuperado,
  categorias e evidências conferidas, cinco fallbacks distintos e SHA-256
  preservado. PASS: duas demos offline com FFmpeg e DRY_RUN.
- PASS: suíte completa, 347 testes; `git diff --check` sem erros no diff da branch.
- NOT_RUN: revisão editorial humana e homologação visual final do DSS001,
  chamadas LIVE e produção de mídia do DSS001. `independent: false`.
- Próxima ação: revisar os cinco fallbacks e a integração pela interface do PR.
  O contrato e a procedência estão em [CVI híbrido](docs/CVI-HIBRIDO.md).

## 4.8 Triagem do Diretor de Arte e propostas DSS001

- A branch de triagem parte do PR #73 e oferece `review-art` para ler
  um storyboard explícito e emitir indícios determinísticos em JSON.
  O comando não carrega configurações nem instancia o pipeline.
- PASS: 41 testes focados em triagem do Diretor de Arte, CVI e fontes;
  `git diff --check` limpo. A inspeção do storyboard recuperado sinalizou
  câmera repetida entre as cenas 9 e 10. A repetição temática entre as
  cenas 18 e 19 continua como observação editorial.
- NOT_RUN: suíte completa com fluxos de render, renderização, geração
  de mídias e publicação. `independent: false`.
- As propostas das cenas 1, 8, 10, 11 e 19 permanecem pendentes para
  revisão humana no recorte CVI de 19 cenas. Próxima ação: confirmar a
  direção de cada cena antes de editar o storyboard.

## 4.9 Auditoria do preflight do Diretor de Arte

- Base auditada: `1bac602`. A triagem agora distingue repetição adjacente
  de motivo recorrente, sinaliza campos incompletos e identifica o modo
  DRY_RUN. Câmera igual com assuntos diferentes recebe apenas o indício
  de câmera. A decisão sobre continuidade continua humana.
- PASS: 24 testes do comando e 371 testes na suíte completa. Duas demos
  isoladas produziram vídeo, áudio e legendas em DRY_RUN após o gate
  simulado. `git diff --check` passou. `independent: false`.
- PASS: triagem do DSS001 recuperado de 19 cenas. Foram emitidos seis
  indícios de câmera repetida, um de composição adjacente (10–11) e
  dois de motivo recorrente (1–10 e 11–19). Hash inalterado; o storyboard
  editorial de 27 cenas ficou fora da triagem.
- Próxima ação: revisar o PR separado. Sua base é a branch do PR #73,
  ainda aberto na verificação. Validade histórica, direitos visuais e
  aprovação do DSS001 continuam sujeitos à decisão humana.

## 4.10 CI sintético para o gate do PR #74

- A branch do Diretor de Arte incorpora a main `7a1d2a0` por merge local
  sem conflito. Os commits `1bac602` e `e843f8a` continuam no histórico.
- O check obrigatório `testes` usa namespace de rede próprio e ambiente
  limpo após instalar as dependências. A suíte continua integral. O script
  confere o gate do DEMO01, LLM fake, placeholders, silêncio, trilhas do
  MP4, publicação DRY_RUN e integridade dos arquivos de trabalho.
- PASS local: suíte e duas demos sob filtro seccomp herdado que bloqueou
  sockets e conexões. O namespace do GitHub Actions é validado no runner.
- NOT_RUN: geração de mídia real, TTS, render final e publicação DSS001.
  Nenhum arquivo editorial ou fixture DSS001 foi alterado.

## 4.11 DSS001 — revisão humana do recorte de 19 cenas

- Em 10/12/2026, o proprietário autorizou registrar REQUER AJUSTE para as
  cenas 1, 8, 10, 11 e 19. O registro preserva a transição do estado
  PENDENTE e distingue o parecer humano do histórico CVI.
- A cópia versionada altera apenas `descricao` e `prompt_imagem` dessas
  cenas. O roteiro oficial, o storyboard editorial de 27 cenas, o fixture
  CVI de 19 cenas e as demais 14 cenas do recorte permanecem intactos.
- PASS: 54 testes direcionados, comparação de estrutura e hashes, e
  `review-art` em DRY_RUN. A triagem passou de nove para seis indícios,
  todos de repetição de câmera já presente. `independent: false`.
- NOT_RUN: suíte com geração de mídia, demos, CI de mídia, chamadas a
  provedores, publicação e aprovação editorial. O workflow padrão de
  testes foi suprimido para este commit por incluir geração de mídia sintética.
- Próxima ação: revisar as cinco versões e registrar a decisão humana.
  [Registro](docs/episodes/DSS001/cvi-19/REVISAO-HUMANA.md) ·
  [Relatório e prompts](docs/episodes/DSS001/cvi-19/RELATORIO-CENAS.md).


## 4.12 Decisão editorial posterior do DSS001 — 2026-12-10

- O proprietário aprovou editorialmente as composições revisadas das cenas 1, 10, 11 e 19 do recorte CVI de 19 cenas.
- A cena 8 permanece genérica; não representar um fac-símile identificável de `1QIsaᵃ` sem referência visual autorizada e nova revisão.
- A decisão posterior foi registrada como DEC-002 em `docs/episodes/DSS001/cvi-19/REVISAO-HUMANA.md`, preservando DEC-001 (REQUER AJUSTE) como histórico.
- A aprovação é estritamente editorial. Geração de imagens, TTS/narração real, render, publicação e chamadas pagas continuam NÃO AUTORIZADOS, dependendo de autorização operacional separada do proprietário.
- Integridade vinculada: storyboard revisado SHA-256 `c2b2376e8e809ff964e895e4ea9ff833e36359ef3bd17da9fe31ab0fa2b958fa`. O hash do storyboard não substitui a aprovação operacional selada pelo pipeline.
- Verificação nesta atualização documental: registro humano versionado; nenhuma mídia ou chamada externa foi executada. A CI será observada no PR após este commit. Revisão independente: `NOT_RUN`.
- Próxima ação: concluir a revisão factual/documental do DSS001 e preparar um plano de validação sem mídia. Só solicitar autorização específica quando houver um lote de teste delimitado, estimativa de custo e direitos de voz/assets verificados.

## 4.13 Auditoria factual e documental preliminar do DSS001 — 2026-12-10

- Corrigida a referência do jarro de Qumran do Metropolitan Museum: o ID 324055 apontava para um recipiente mesopotâmico; o registro correto é 325659 (Qumran, Caverna 1Q).
- A URL foi corrigida em roteiro.json, roteiro.md, storyboard.json e AUDITORIA-STORYBOARD.txt. Somente a referência foi alterada nesses quatro arquivos.
- Adicionado AUDITORIA-FACTUAL-DOCUMENTAL.md com achados sobre a narrativa da pedra (qualificar como relato tradicional), materiais dos artefatos nos prompts CVI-19, rastreabilidade de fontes e detalhes de procedimentos de conservação.
- No recorte CVI-19, 16/19 cenas ainda usam placeholder de referências e 3/19 estão sem referências. A cópia aprovada não foi modificada para preservar a decisão humana e o hash vinculados; correções devem ocorrer em nova versão e passar por nova revisão humana.
- Os prompts CVI-19 das cenas 4, 5, 6, 7, 12, 13 e 15 identificam papiro sem evidência individual. A IAA informa aproximadamente 80% couro/pergaminho e 20% papiro.
- Nenhuma mídia, TTS, render, publicação ou chamada paga foi executada. Nenhuma alteração de runtime foi feita.
- Estado: correção documental versionada nesta branch; CI/PR ainda pendentes. Revisão acadêmica independente e revisão teológica: NOT_RUN.

## 4.14 Matriz provisória de rastreabilidade do CVI-19 — 2026-12-10

- Criada MATRIZ-RASTREABILIDADE-CVI19.md com mapeamento das 19 cenas para fontes institucionais candidatas, temas e ressalvas editoriais.
- A matriz é provisória e baseada na seção de origem de cada cena; ainda requer conferência frase a frase, trechos exatos e data de consulta.
- A matriz não altera os placeholders do storyboard revisado nem revalida a decisão humana DEC-002. Uma nova versão do CVI-19 exige novo hash e revisão humana.
- Gate de mídia permanece fechado.

## 4.15 Auditoria de integridade do Voice Lab

- A referência vocal é selada na seleção e verificada antes da consulta ao cache. A autorização de produção continua bloqueada no transporte remoto.
- Validação local com rede bloqueada: 50 testes focados, 386 testes na suíte completa e duas demos sintéticas, todos PASS. TTS real e validação do original Windows NOT_RUN.
- Antes de usar um perfil legado, revisar explicitamente o original e seus direitos. Consulte o [relatório de segurança](docs/VOICE-LAB-SEGURANCA.md).

### Configuração explícita e inspeção do Charon

- Base `6d37130`. Use `voice inspect-charon --library <biblioteca>` em modo somente leitura. A opção Charon fica em `config/pipeline.charon.example.toml`. O modelo efetivo e a voz são verificados na preparação. A síntese remota permanece bloqueada.
- Originais Windows indisponíveis no Cloud. Nenhum dos 221 WAVs correspondeu ao digest registrado. A homologação original continua NOT_RUN. Veja o [relatório e procedimento Windows](docs/VOICE-LAB-HOMOLOGACAO.md).
- O trabalho cumulativo `b86c54a` segue separado e preservado. Os originais e documentos editoriais DSS001 ficaram intactos.

### Auditoria final do Charon

- Evidência Windows recebida para referência PCM24 mono a 48 kHz, com 18,74 s e SHA-256 esperado. O selo segue NOT_RUN.
- A branch do PR #78 incorpora o orçamento cumulativo já implementado em `b86c54a`. O Charon agora exige auditoria atrelada ao digest e fonte canônica na seleção. O transporte remoto continua bloqueado.
- Submeter o [relatório de auditoria](docs/VOICE-LAB-AUDITORIA-FINAL.md) à revisão humana. Selo, procedência de mastering e direitos reais permanecem pendentes.

### PR #78 — Correção dos quatro achados P1/P2

- Destinos de fichas ancorados no diretório, commit por arquivo com registro de recuperação e serialização por perfil. Preservada a invalidação de direitos e selo.
- FFmpeg usa a cópia verificada do áudio identificado no manifesto. O pipeline protege o episódio entre cache e render, e o SQLite bloqueia PASS concorrente enquanto houver reserva ativa.
- Rede bloqueada: 60 testes focados e 419 na suíte passaram. Windows nativo NOT_RUN. PR aberto para revisão, sem merge. Veja [reproduções e recuperação](docs/VOICE-LAB-CORRECOES-P1-P2.md).

### Voice Lab multiprovedor

- Base do PR #78 em `6f1f99b`. Contrato compartilhado para Gemini, ElevenLabs, Fish e Google Cloud Chirp. O caminho de render, o ledger por episódio, o perfil Charon e os gates anteriores foram preservados.
- Fish S3 Pro tem estimativa por byte UTF-8 baseada na tabela publicada. Chirp usa caracteres e SDK opcional com ADC. Tarifas Chirp e Gemini de janeiro de 2027 precisam de verificação antes de qualquer autorização futura. Transporte remoto continua bloqueado.
- O benchmark aceita capturas locais e registra hashes, normalização e revisão humana. Consulte [arquitetura e homologação](docs/VOICE-LAB-MULTIPROVIDER.md) e [benchmark](docs/VOICE-LAB-BENCHMARK.md). Windows e provedores reais NOT_RUN.
- Evidência local offline: 80 testes focados e 430 na suíte final. Baseline: 419. Sem chamadas reais.

### PR #79 — Contagem de quadros WAV

- O validador PCM compara o chunk `fact` aos quadros do payload `data` e recusa contagens incompatíveis ou ambíguas. O fluxo existente valida antes de publicar áudio ou sidecar.
- Veja o [relatório técnico](docs/PR-79-WAV-FACT-FIX.md) para os testes offline e as reproduções. Nova auditoria independente e homologação do backend real continuam pendentes. Manter o PR bloqueado.


### Estado do PR #79 em 2026-12-16

- Candidato congelado integrado à branch: `8dfcdc164f8f3182334b209b6dcaedf2f49baca6`; avanço feito por fast-forward, sem reescrever histórico.
- CI GitHub no SHA exato: run `48879654331`, **586 testes aprovados em 15,49 s**, com rede bloqueada e transporte sintético.
- O contrato `VoiceAuthority` continua sem adapter de produção: `get_authority()` falha de forma fechada. O transporte remoto TTS permanece bloqueado no código.
- Backend real, duas instâncias, failover, homologação Windows e revisão por terceiro independente permanecem NOT_RUN. Não houve síntese real, consumo de créditos ou publicação.
- A autorização do proprietário em 2026-12-16 permite incorporar o código e os testes offline. Ela não libera o backend, o transporte TTS ou a produção audiovisual.

### Sincronização da PR #79 com main — 2026-12-16

- A branch foi sincronizada com `main` por merge commit `ce562c5378fa8cbaace9aca31ab42118aaaae58d`, preservando os dois pais: Voice Lab e `main` em `110c6b5babb87549daefe201dde5bdab2c08b100`.
- A comparação confirmou **14 commits à frente, 0 atrás** e 44 arquivos no escopo da PR. Os cinco caminhos exclusivos de `main` não se sobrepõem aos 44 caminhos da branch.
- A auditoria de CI identificou trailing whitespace em `docs/PR-79-THIRD-INDEPENDENT-AUDIT.md`; corrigido no commit `012b804fead380e969f1ae5726c3df7e72cf9c2b`.
- A validação do novo HEAD sincronizado deve concluir antes de qualquer merge da PR. O selo de backend real e Windows permanece NOT_RUN.

### Revalidação após sincronização — 2026-12-16

- HEAD final validado: `8bbae4ec1411c4f0fc84548ac7c878c853cb75c7`; `main`: `110c6b5babb87549daefe201dde5bdab2c08b100`.
- Comparação: 15 commits à frente, zero atrás; 44 arquivos alterados. O GitHub reportou `mergeable=true` e `mergeable_state=clean`.
- CI do HEAD final: run push `49902103845` e run pull request `49902115304`; ambos concluídos com sucesso. O job obrigatório `testes` aprovou **586 testes em 23,30 s**.
- Os três achados da terceira auditoria histórica (recuperação Charon, nova reserva para cena comprometida e isolamento do benchmark diante de ledger corrompido) foram reproduzidos e corrigidos na quarta rodada, commit `00200016769c346305b6add26970a2c2efde4ac4`. Regressões específicas estão em `tests/test_pr79_fourth_round.py`; a documentação da rodada registra 498 testes PASS.
- O relatório da terceira auditoria permanece preservado como registro histórico; não deve ser interpretado isoladamente como estado atual do código. A auditoria independente por terceiro continua pendente (`independent: false`).
- Bloqueios reais ainda abertos: adapter/backend externo de `VoiceAuthority`, autenticação e persistência distribuída, integração TTS real, homologação Windows nativa, evidências reais de captura/faturamento/licenciamento e revisão independente. `get_authority()` permanece fail-closed; nenhum TTS real foi habilitado.
- **Decisão:** PR pronta no nível de CI e regressão offline, mas não fazer merge até a revisão independente exigida. Não confundir CI verde com homologação operacional.


## 10. Continuidade Research Intelligence — 2026-12-16

### Objetivos autorizados
1. Concluir o primeiro documentário bíblico DSS001.
2. Integrar pesquisa real, evidências e roteiro.
3. Preparar núcleo multi-editorial sem misturar conhecimento entre domínios.

### PR #93 — Research Intelligence
- Branch: feat/research-to-script-editorial-profiles.
- PR: https://github.com/Mayerikson/Biblr/pull/93 (Draft; não fazer merge automático).
- Base: main preservada.
- Implementação: vbp/editorial_profiles.py, vbp/research_discovery.py, vbp/research_script.py, isolamento em research_store.py, knowledge_builder.py, research_cli.py, script.py e pipeline.py.
- Guia operacional: docs/RESEARCH-INTELLIGENCE-V1.md.
- ADR: docs/ADR-026-EDITORIAL-PROFILE-ISOLATION.md.

### Comandos previstos
- python scripts/vbp.py research profiles
- python scripts/vbp.py research run --topic "..." --profile biblr-biblical --episode DSS001 --confirm-llm --confirm-network
- python scripts/vbp.py research discover --topic "..." --profile biblr-biblical --episode DSS001 --confirm-llm --confirm-network
- python scripts/vbp.py research build --evidence EV_ID --episode DSS001 --profile biblr-biblical --confirm-llm
- Ativar research.require_evidence=true somente depois de revisar o corpus e gerar claims suficientes.
- Executar python scripts/vbp.py run --episode DSS001 --until ROTEIRO para validar o caminho fundamentado.

### Bloqueios e não inferir
- CI da PR #93: HEAD `96b119e4e2c49734365108a80003897ea2235054`; runs push #895 e pull-request #896 concluídos com sucesso. Job obrigatório `testes`: **616 testes PASS em 24,12 s**. A execução inclui `pypdf` real instalado via `requirements-dev.txt` e extra `dev`, além de testes para PDF sem camada textual e PDF criptografado. É validação automatizada offline/sintética, não homologação de fontes reais nem mídia DSS001.
- Pesquisa web é controlada e fontes permanecem UNVERIFIED.
- O comando research run orquestra planejamento, descoberta, ingestão, extração e avaliação. O estágio ROTEIRO também pode disparar esse fluxo quando research.auto_run, research.allow_network e research.allow_llm estiverem ativos; todos são false por padrão. A tentativa fica registrada em episodios/<id>/pesquisa.json para evitar repetição automática.
- Perfil History/Science não ativo.
- Mídia real, voz real, render integral, Shorts e distribuição do DSS001 continuam NOT_RUN até execução no ambiente com credenciais e assets reais.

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
