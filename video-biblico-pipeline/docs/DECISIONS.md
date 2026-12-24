# Raciocínio documentado — Registro de Decisões (ADRs)

Formato MYK: **contexto → opções → decisão → justificativa → evidências → trade-offs → risco → aprovador**.
Isto é a "cadeia de pensamento" do projeto em forma auditável: o porquê de cada escolha, as alternativas descartadas
e o que mudaria a decisão. Status: `PROPOSTA` (aguarda owner), `ACEITA`, `SUBSTITUÍDA`.

---

## ADR-001 — Nicho: canal educativo de narrativas bíblicas em vídeo longo
- **Contexto:** owner quer renda com conteúdo automatizado; 5–15 h/semana; R$100–500/mês; programador; evangélico.
- **Opções:** (a) Shorts virais para AdSense; (b) devocional genérico ("mensagem do dia"); (c) filosofia/mente estilo estudo de caso; (d) educativo bíblico longo (contexto, personagens, geografia).
- **Decisão:** (d).
- **Justificativa:** (a) paga ~R$0,03/mil views (caso real: 30M views → R$885) e é o formato mais visado pela política de conteúdo inautêntico; (b) é o terreno mais saturado de isca emocional, que o YouTube desmonetiza; (c) não usa a vantagem do owner; (d) une público grande, pouca concorrência de qualidade, vídeo longo (RPM maior) e a capacidade do owner de validar a teologia.
- **Evidências:** `docs/RESEARCH.md` (política jul/2026, encerramentos jan/2026, Censo 2022).
- **Trade-offs:** produção mais trabalhosa que Shorts; RPM em português menor que em inglês.
- **Risco:** depender de AdSense; mitigado pela ADR-002.
- **Aprovador:** owner — `PROPOSTA` (escolha feita na conversa; formalizar).

## ADR-002 — Modelo de negócio híbrido: canal = funil; coprodução = receita principal
- **Contexto:** "conteúdo bom só monetiza por conexão ou por nicho de ticket alto".
- **Opções:** AdSense puro; afiliados; serviço de automação para igrejas; coprodução de formação (pastores/líderes).
- **Decisão:** canal e bot como topo de funil; validar coprodução (formação prática para pastores/líderes) e serviço para igrejas; AdSense/afiliados como bônus.
- **Justificativa:** uma venda de ticket alto equivale a dezenas de milhões de views em Shorts; coprodução resolve a **Autoridade** (tríade A.E.I.) com um especialista real; o owner entra com o que sabe (automação, funil, conteúdo em escala).
- **Trade-offs:** depende de encontrar coprodutor confiável; exige validação com pastores antes de construir.
- **Risco:** produto doutrinariamente divisivo → focar em habilidades práticas ou numa tradição específica.
- **Aprovador:** owner — `PROPOSTA` (pendente de entrevistas de validação).

## ADR-003 — Local-first e model-portable
- **Opções:** SDK de um fornecedor; API compatível com OpenAI + adaptadores.
- **Decisão:** `openai_compat` (Ollama, LM Studio, Groq, OpenRouter) + `gemini`, em cadeia de fallback configurável.
- **Justificativa:** custo perto de zero com modelo local; troca de fornecedor só no TOML; padrão já usado no Fitness-Manager e no jobs-engine.
- **Trade-offs:** modelo local menor escreve pior → compensado por validação + revisão humana.
- **Aprovador:** owner — `PROPOSTA`.

## ADR-004 — Storyboard por regras determinísticas; LLM só descreve
- **Opções:** LLM escolhe tudo; regras escolhem o plano e o LLM descreve; só regras.
- **Decisão:** regras (`SHOT_RULES`) escolhem o plano com restrição de variedade; LLM opcional descreve a composição e **não pode** trocar o plano.
- **Justificativa:** custo zero, previsível, explicável (cada cena registra regra + palavra-gatilho), testável; o material de storyboard do owner vira código.
- **Trade-offs:** regras por palavra-chave erram nuances → ajuste fino no TOML/código e na revisão humana.
- **Evidências:** testes `test_regra_de_plano_e_explicacao`, `test_restricao_de_variedade`, `test_llm_nao_muda_plano`.
- **Aprovador:** owner — `PROPOSTA`.

## ADR-005 — Gate humano com aprovação selada por hash
- **Decisão:** nada de imagens/render/publicação sem aprovação; a aprovação grava SHA-256 de roteiro+storyboard; qualquer mudança invalida; publicação verifica de novo (defesa em profundidade).
- **Justificativa:** é o que diferencia de fábrica de slop (política do YouTube exige valor/criação humana) e protege contra erro teológico — o maior risco reputacional no nicho.
- **Evidências:** `test_alterar_conteudo_invalida_aprovacao`, `test_publicacao_live_nunca_sem_aprovacao`.
- **Trade-offs:** exige tempo do owner por episódio (mitigado por `REVISAO.txt`, checklist e Telegram).
- **Aprovador:** owner — `PROPOSTA`.

## ADR-006 — Agendar com o próprio YouTube (publishAt), sem servidor
- **Opções:** cron no GitHub Actions (como o jobs-engine); servidor; agendamento nativo do YouTube.
- **Decisão:** render e upload rodam na máquina do owner; o vídeo sobe privado com `publishAt`.
- **Justificativa:** runners padrão do Actions não têm GPU (geração de imagem local) e vídeos são grandes para o Git; o YouTube já agenda de graça. Actions fica com CI.
- **Trade-offs:** a máquina precisa estar ligada no momento do upload (não da publicação).
- **Aprovador:** owner — `PROPOSTA`.

## ADR-007 — SQLite com eventos append-only, idempotência por hash e cache de LLM
- **Decisão:** estado em SQLite; `events` protegido por triggers; cada etapa guarda o hash das entradas e é pulada se nada mudou; respostas de LLM em cache por hash do prompt.
- **Justificativa:** retomar de onde parou, auditar tudo, nunca pagar duas vezes pelo mesmo prompt (2ª execução da demo: 0 chamadas de LLM — medido nos testes).
- **Aprovador:** owner — `PROPOSTA`.

## ADR-008 — Referências bíblicas fora da fala e da legenda
- **Decisão:** o roteiro exige "(Livro cap:vers)" para validação; a narração/legenda remove os parênteses; as referências ficam na descrição e no storyboard.
- **Justificativa:** ler "primeiro Samuel dezessete quarenta e cinco" quebra o ritmo; a fidelidade continua rastreável.
- **Alternativa futura:** citar oralmente só as referências-chave ("como está em 1 Samuel 17").
- **Aprovador:** owner — `PROPOSTA`.

## ADR-009 — Narração por cena; legendas determinísticas
- **Decisão:** um áudio por cena; a duração do clipe = duração do áudio; SRT gerado proporcionalmente às palavras.
- **Justificativa:** sincronia por construção, sem Whisper/alinhamento forçado; reprocessa só a cena alterada.
- **Trade-offs:** micro-desalinhamento dentro da cena (aceitável); Whisper fica como melhoria opcional.
- **Aprovador:** owner — `PROPOSTA`.

## ADR-010 — Orçamento explícito por execução (bounded efficiency)
- **Decisão:** limites de chamadas, tokens estimados, custo, tentativas (2), cenas e tempo; estourou → `BLOCKED` + `diagnostico_<etapa>.json`.
- **Justificativa:** evitar loops caros e silenciosos; "após repetição, diagnostique" (padrão MYK).
- **Aprovador:** owner — `PROPOSTA`.

## ADR-011 — O que NÃO copiar do estudo de caso "0 aos 5 dígitos"
- **Contexto:** o material recomenda copiar um canal que atribui a autoridades frases provavelmente inventadas, usa prompt de canal de fofoca ("rumores, controvérsias, especulações") e ensina a "censurar" palavras para driblar diretrizes.
- **Decisão:** manter formato (vídeo longo, imagem + narração, thumbnail com 2–3 palavras, estrutura de retenção); proibir atribuições sem fonte, isca emocional e drible de filtros (validador `BANNED` + `prompts/editorial.md`).
- **Justificativa:** no nicho evangélico, palavra inventada na boca de personagem bíblico é falso testemunho e destrói a confiança; drible de diretriz pesa quando o YouTube revisa o canal inteiro.
- **Aprovador:** owner — `PROPOSTA`.

## ADR-012 — Transparência sobre IA e privacidade padrão
- **Decisão:** upload sempre `private` (ou agendado) e `containsSyntheticMedia=true`.
- **Justificativa:** honestidade com o público e conformidade com regras de divulgação de mídia sintética. (Confirmar o campo na API — NOT_RUN.)
- **Aprovador:** owner — `PROPOSTA`.

## ADR-013 — Python stdlib-first, sem orquestradores pesados
- **Decisão:** núcleo sem dependências; Pillow e Google API opcionais; nada de Airflow/Kafka/runtime de agentes.
- **Justificativa:** roda em qualquer máquina, fácil de manter sozinho, fácil de outra IA entender.
- **Aprovador:** owner — `PROPOSTA`.

## ADR-014 — Cache de mídia por conteúdo, sem apagar arquivos
- **Decisão:** `manifesto.json` guarda hash da entrada e do arquivo; mídia velha vai para `_antigos/`; envio ao YouTube é registrado e não se repete.
- **Justificativa:** o nome `cena_NNN` não identifica o texto; áudio antigo podia narrar um roteiro novo.
- **Trade-offs:** arquivos de workspaces anteriores são tratados como externos (pedem licença antes de `--live`). Reenviar um episódio de propósito exige um novo ID.
- **Aprovador:** owner — `PROPOSTA`.

## ADR-015 — Licença registrada para mídia externa
- **Decisão:** `licencas.csv` obrigatório no `--live` para arquivos não gerados pelo pipeline; NC e ND recusados.
- **Limitação:** o código não confere se a licença declarada é verdadeira.
- **Aprovador:** owner — `PROPOSTA`.

## ADR-016 — Voz `edge` opcional, desligada por padrão
- **Opções:** só `piper` (local); `edge-tts` (online); serviço pago.
- **Decisão:** oferecer `edge` como opção; o padrão continua `silencio`.
- **Risco:** o texto sai da máquina e o `edge-tts` não é, até onde se sabe, um canal oficial da Microsoft; verificar termos antes de uso comercial.
- **Aprovador:** owner — `PROPOSTA`.



## ADR-017 — Engine Registry com plugins explícitos

- **Contexto:** o pipeline precisava permitir engines alternativas sem modificar o núcleo nem perder o renderer FFmpeg estável.
- **Opções:** trocar FFmpeg por uma engine única; adicionar ramos condicionais ao pipeline; definir contrato de renderer e registry de plugins.
- **Decisão:** manter FFmpeg como renderer builtin padrão e permitir engines externas via entry points Python no grupo `vbp.renderers`, contrato API 1 e allowlist explícita em `render.allowed_plugins`.
- **Verificação:** preflight do plugin, caminho de saída restrito à pasta do episódio, probe do plugin e `ffprobe` independente; metadados da engine no evento `render_completed` e no explain do vídeo.
- **Segurança:** entry points Python não são sandbox; somente instalar plugins revisados. Isolamento em subprocesso/contêiner é requisito recomendado para engines de terceiros.
- **Trade-offs:** a API permite extensão, mas cada engine ainda exige adaptador próprio e testes de compatibilidade. Three.js, HyperFrames e Blender não são instalados por esta decisão.
- **Aprovador:** owner — `PROPOSTA`.


## ADR-018 — Biblr Perennial Adaptive Enterprise

- **Status:** `ACEITA` — diretriz empresarial aprovada pelo owner em 2026-12-03.
- **Contexto:** o Biblr não deve depender permanentemente de produto, mercado, linguagem, fornecedor, infraestrutura, plataforma de armazenamento ou modelo de IA. A empresa precisa aprender com a operação, reconhecer mudanças e preparar adaptações sem reconstruções constantes.
- **Opções:** (a) manter pipeline e stack rígidos; (b) adotar infraestrutura distribuída e autonomia ampla desde o início; (c) estabelecer princípios de perenidade e evoluir incrementalmente sobre contratos, observabilidade, memória institucional, portabilidade e governança existentes.
- **Decisão:** adotar a opção (c). `docs/BIBLR-PERENNIAL-ADAPTIVE-ENTERPRISE.md` passa a ser princípio obrigatório para decisões empresariais e arquiteturais.
- **Justificativa:** preservar capacidade de evolução e continuidade sem antecipar complexidade, lock-in ou custos desnecessários. Tecnologia é substituível; conhecimento institucional é acumulativo; adaptação é permanente.
- **Requisitos:** independência tecnológica por contratos e adaptadores; memória institucional versionada; aprendizado operacional mensurável; portabilidade de dados; experimentos isolados; mudanças reversíveis; avaliação explícita de dependências, custos, riscos e custo de saída.
- **Governança:** autonomia limitada por níveis. Agentes podem observar, analisar e recomendar dentro das permissões existentes. Experimentos, mudanças operacionais e pivôs dependem de políticas e aprovações específicas. Nenhum agente pode elevar a própria autonomia.
- **Invariantes preservados:** gate humano obrigatório; DRY_RUN por padrão; determinismo primeiro; Budget explícito; Observer existente; eventos append-only; aprovação selada por hash; fidelidade bíblica; segurança e revisão de plugins.
- **Não decisões:** esta ADR não aprova migração para nuvem, multi-cloud, Kubernetes, Kafka, Airflow, banco vetorial remoto, treinamento de modelos próprios, agentes auto-modificáveis ou pivôs automáticos. Essas alternativas exigem necessidade comprovada e ADR específica quando aplicável.
- **Plano:** seguir PEA-01 a PEA-08 da diretriz. PEA-01 é documental; as demais exigem auditoria, implementação, testes e aprovação por etapa.
- **Evidências:** decisão explícita do owner e documento de constituição empresarial.
- **Trade-offs:** maior disciplina documental e custo inicial de definir contratos; em contrapartida, menor custo de substituição e melhor continuidade.
- **Riscos:** abstrações prematuras e complexidade excessiva. Mitigação: implementar somente após evidência, reutilizar módulos existentes e manter o MVP como prioridade.
- **Aprovador:** owner — `ACEITA`.

## ADR-019 — Benchmark de modelos antes de adoção
- **Status:** `PROPOSTA` — aguarda revisão/aprovação do owner.
- **Decisão proposta:** novos provedores/modelos só são promovidos após benchmark versionado e representativo do Biblr, incluindo qualidade por tarefa, custo medido/estimado, latência, falhas, privacidade, licença e limites.
- **Candidato Ergo:** identidade, disponibilidade, API, preços e termos permanecem `NOT_VERIFIED`; nenhuma integração está aprovada.
- **Documento:** `docs/ADR-019-MODEL-BENCHMARK.md`.

## ADR-020 — Editorial Intelligence explicável
- **Status:** `PROPOSTA` — aguarda revisão/aprovação do owner.
- **Decisão proposta:** avaliações editoriais por dimensão, com trecho, critério, status, justificativa observável e revisão humana. Não usar nota opaca nem aprovação autônoma.
- **Documento:** `docs/ADR-020-EDITORIAL-INTELLIGENCE.md`.

## ADR-021 — Visual Intelligence e continuidade cinematográfica
- **Status:** `PROPOSTA` — aguarda revisão/aprovação do owner.
- **Decisão proposta:** operacionalizar os padrões visuais existentes por meio de Bíblia Visual versionada e avaliação por cena, sem criar sistema paralelo ou regenerar assets sem autorização.
- **Documento:** `docs/ADR-021-VISUAL-INTELLIGENCE.md`.

## ADR-022 — Limites de segurança para agentes e ferramentas
- **Status:** `PROPOSTA` — aguarda revisão/aprovação do owner.
- **Decisão proposta:** capabilities mínimas, allowlist, workspace confinado, limites, DRY_RUN, logs redigidos e aprovação proporcional ao risco. Materiais de pentest não são dependências do Biblr.
- **Documento:** `docs/ADR-022-AGENT-TOOL-SECURITY.md`.


## ADR-023 — Autoridade de procedência e direitos independente dos backups

- **Status:** `PROPOSTA` para provisionamento operacional. O padrão bloqueia operações que exigem essa autoridade.
- **Contexto:** restaurar SQLite e marcador conjuntamente pode reverter identidades de captura. Restaurar TOML pode reativar uma autorização vocal.
- **Contrato:** head autenticado atual, sequência monotônica, cadeia verificável e compare-e-troque. Um backend aprovado deve operar fora do domínio de restauração local, aplicar credenciais por tipo de evento e preservar revogações.
- **Alternativas:** serviço append-only ou storage imutável com CAS. Contador de hardware só se acompanhado por registro autenticado. Nenhuma alternativa real foi instalada.
- **Verificação:** simulações de rollback, corrida CAS, interrupção entre gravações, revogação e recuperação. O adapter e as políticas reais são gates de homologação separados.
- **Referência:** [Quinta e sexta rodadas do PR #79](PR-79-SIXTH-ROUND-FIXES.md).


**Refinamento de despacho Charon:** emissão de ticket pendente e consumo atômico com o início do envio, ordenados com a revogação. O gateway detém o transporte e persiste a identidade da operação para impedir reenvio. Revogação posterior ao início não retroage. O adapter real permanece pendente. [Contrato de despacho e recuperação](PR-79-SEVENTH-ROUND-FIXES.md)


## ADR-026 — Núcleo compartilhado e perfis editoriais isolados
- **Status:** ACEITA para a direção arquitetural; History e Science permanecem draft.
- **Decisão:** um Biblr Core compartilhado, com perfis editoriais versionados e namespace persistente por fonte. A busca e o Knowledge Builder devem respeitar o perfil; lotes de evidências de domínios distintos são recusados.
- **Justificativa:** expandir para História, Ciência e outros domínios sem duplicar o pipeline e sem permitir contaminação de conhecimento.
- **Implementação inicial:** perfil biblr-biblical ativo; biblr-history e biblr-science como modelos draft; fonte web fica UNVERIFIED até revisão humana; roteiro fundamentado exige claims DIRECT, referências por seção e manifesto de rastreabilidade.
- **Limite:** esta decisão não ativa novos domínios, não remove revisão humana e não declara o DSS001 homologado. O comando research run orquestra planejamento, descoberta, ingestão, extração e avaliação. O estágio ROTEIRO também pode disparar esse fluxo quando research.auto_run, research.allow_network e research.allow_llm estiverem explicitamente ativos; todos permanecem false por padrão.
- **Evidências:** docs/ADR-026-EDITORIAL-PROFILE-ISOLATION.md, docs/RESEARCH-INTELLIGENCE-V1.md e PR #93.
- **Aprovador:** owner — autorização explícita em 2026-12-16.


## ADR-027 — Charon external authority backend

- **Status:** implementação de referência em integração; provisionamento operacional pendente.
- **Decisão:** usar Cloudflare Worker + SQLite-backed Durable Object como autoridade externa de aprovação e despacho, com adapter Python exclusivamente HTTPS e fail-closed.
- **Controles:** aprovação/evidência exatas por hash, autenticação de revisor separada, ticket de uso único, estados duráveis STARTED/UNCERTAIN/COMPLETED e consulta de status sem reenvio.
- **Limites:** TTS permanece desabilitado por padrão. Deploy, secrets, OAuth Google, faturamento, áudio real, direitos de voz e anchor anti-rollback em trust domain separado não estão homologados.


## ADR — P0 intelligence registry contracts (2026-12-19)

- Contexto: necessidade de identidade multilíngue e governança de fontes antes de ranking global.
- Decisão: contratos imutáveis em Python padrão, sem criar novo serviço ou banco; matching exato curado por locale, colisões explícitas, séries comparáveis identificadas e fontes sem revisão inelegíveis. Ver [P0](INTELLIGENCE-REGISTRY-P0.md).
- Alternativas rejeitadas nesta etapa: tradução/fuzzy matching automático (risco de confundir entidades), dependência SaaS (custo/termos), duplicar Research/Trend Store (acoplamento).
- Rollback: reverter PR isolada; nenhuma migração ou efeito externo. Revisar antes do ranking operacional. Owner autorizou a sequência de desenvolvimento; CI e homologação ainda pendentes.


## ADR — M2-01 registry manifest preflight (2026-12-19)

- Contexto: relatórios legados não comprovam vínculo de identidade, fonte e observação. Decisão: manifestos locais versionados e validados com biblioteca padrão; relatório opt-in separa metadados de triagem antiga e nunca libera score. Sem nova base, serviço, dependência ou provedor. Rejeitada promoção direta de score legado; integração real depende de proveniência/adaptadores. Rollback por revert sem migração. Ver [implementação e auditoria](INTELLIGENCE-REGISTRY-MANIFEST-V1.md).


## ADR — Offline Trends provenance bridge (2026-12-19)

- Decision: reuse parsers offline, keep raw export identity per digest, treat RSS membership only and censored values as null in governed path; no guessing coverage or normalization. Legacy import stays backwards compatible. No provider/network, schema migration or dependency. Rejected direct legacy aggregate promotion and automatic cross-export comparison; rollback via revert. See [bridge](TREND-OBSERVATION-BRIDGE.md).


## ADR — Offline Alerts observation bridge (2026-12-19)

- Reuse existing RSS/Atom parsing in a dependency-free module and block DTD via parser callback; refuse >500 entries instead of truncating. No account access, URL dereferencing, SQLite change, new provider or dependency. Snapshot title presence with feed/payload-scoped series is not demand, article count or factual evidence. Keep raw local data private; no credentials or base URL required. Rollback by revert. See [bridge](ALERT-OBSERVATION-BRIDGE.md).


## ADR — Multi-source catalog and global non-market observations (2026-12-19)

- Decision: retain a single registry and independent source adapters. Wikimedia per-article pageviews identify project/edition, not viewer country; use reserved Biblr non-market sentinel ZZ and refuse metadata scoring eligibility for ZZ. Never map wiki language to geography or count views as search demand. Future non-market qualitative review requires explicit contract. All new source rows UNVERIFIED; YouTube isolated, Naver parked pending Korean locale. No live integration or approval. Rollback by revert. See [catalog and bridge](MULTI-SOURCE-CATALOG-WIKIMEDIA.md).


## ADR — GDELT media coverage, not demand (2026-12-19)

- Decision: use documented DOC TimelineVolRaw rather than scrape or count capped article-list results. Preserve matched/monitored raw counts separately with request and payload identity, no normalization or score. Require explicit unsmoothed daily UTC window, unknown coverage, ZZ non-market; retain attribution and source review. No external activation or dependency. Strict candidate wire shape based on docs/client reference, real validation pending. Rollback by revert. See [bridge](GDELT-OBSERVATION-BRIDGE.md).

## ADR — preserve actual public source evidence (2026-12-19)

- Decision: retain exact public Wikimedia aggregate CC0 response bytes plus capture metadata and deterministic offline replay; do not promote source, geography, canonical identity or ranking from one sample. Reuse existing contracts, no new dependency. Private Alerts exports remain excluded from public Git. See [validation](WIKIMEDIA-REAL-SOURCE-VALIDATION-2026-12-19.md). Rollback by revert.


## ADR — BigQuery Sandbox read-only evaluation (2026-12-19)

- Decision: evaluate the public international Google Trends dataset only through the documented BigQuery Sandbox, using partition-filtered, country-scoped SELECT queries and local CSV export. Do not enable billing, store tables, add an API client or schedule collection.
- Rationale: the dataset offers a complementary multi-market discovery signal; the Sandbox is documented to work without a billing account/card. Preserve provider-native score/rank and geography; do not merge raw indices across countries/providers.
- Evidence: official dataset guide and Sandbox docs linked in [runbook](BIGQUERY-SANDBOX-READONLY-RUNBOOK.md). Live access, schema, coverage and export remain NOT_RUN; source stays UNVERIFIED/not_approved. No editorial ranking until real data, terms, coverage and canonical identity are reviewed.
- Rollback: remove the SQL/runbook files. No runtime or data migration.

## ADR — autopilot schedules the pipeline, never approves or publishes (2026-12-23)

Decision: add `vbp autopilot`, a loop that only chooses when to call the existing
`Pipeline.run(until="RENDER")`. State lives in the existing SQLite `kv` table.
Human approval, budgets, provider limits and LIVE flags are unchanged. After two
failures with the same inputs it stops and reports.

Decision: add Kokoro as the zero-cost local voice, with pinned SHA-256 files.
Charon remains the preferred final voice. Add an Azure Speech adapter behind the
existing remote-transport block and Voice Lab audit.

Rejected: an external scheduler or agent framework (new dependency), hand-made
media in the repository (the engine must produce it), and removing the remote TTS
block (owner decision). Rollback: revert the commit; defaults are unchanged.

## ADR — AI clips are an authorized overlay, not a storyboard edit (2026-12-23)

Decision: an optional VIDEO_IA stage runs between narration and render. It reuses
image_first, the router, route_binding and the authorization store. Clips never
change the approved files; they are overlaid at render time after the owner's OK
and re-verified by scene hash and SHA-256. A deadline falls back to pictures.

Decision: the exchange contract accepts a second model (Wan). LTX payloads keep
their exact hash. Wan stays disabled and requires a pinned cache manifest.

Rejected: automating Colab sessions (fragile, and against free-tier intent),
automatic retries, and accepting clips without a person. Rollback: `enabled = false`.

## ADR — bounded autonomy and a separate technical approval (2026-12-23)

Decision: the owner's "Prompt Master V2" asks for a persistent execution policy and
for automatic approval by technical criteria as a category distinct from human
approval. `vbp/autonomy.py` implements both. This amends the "human gate before
images and render" rule only for original fiction, only inside a valid policy, and
only for production to be reviewed. Publication still needs the human approval,
which the engine cannot create.

Decision: add the `ficcao` content type with its own prompts, so the engine can
tell original stories without Bible or documentary assumptions.

Decision: draw scenes in parallel on GitHub-hosted runners with pinned open
weights, and accept an image only when its bytes and prompt match the storyboard.

Rejected: a second autopilot, storing technical decisions in `approvals`, technical
approval for biblical or sourced content, and any spend above BRL 0. Rollback: set
`[autonomia] enabled = false` (the default) or revert.
