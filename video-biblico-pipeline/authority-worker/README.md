## Biblr Charon External Authority

Backend de autoridade externa para o Voice Lab. A implantação usa Cloudflare Workers + SQLite-backed Durable Object, um único objeto nomeado para serializar decisões, CAS, tickets e início de despacho.

### Estado seguro inicial

- TTS_ENABLED = false.
- TTS_BILLING_ACKNOWLEDGED = false.
- Nenhuma chave Google é incluída no repositório.
- Sem uma rota explicitamente autorizada e suas credenciais correspondentes, o backend recusa a emissão de ticket antes de marcar uma operação como iniciada.
- O adapter Python não possui fallback local: sem URL e token HTTPS, a autoridade permanece indisponível.

### API

- GET /healthz — estado mínimo, sem dados de autoridade.
- GET /v1/streams/capture/snapshot
- POST /v1/streams/capture/events
- GET /v1/streams/charon/snapshot
- POST /v1/streams/charon/events
- PUT /v1/charon/approvals/{pin} — revisor autenticado registra bytes exatos da aprovação e evidência.
- POST /v1/charon/tickets — valida aprovação ativa e emite ticket curto, sem despachar.
- POST /v1/charon/dispatch — consumo único do ticket e transição durável para STARTED antes de chamar o provedor.
- GET /v1/charon/operations/{operation_id} — consulta STARTED, UNCERTAIN ou COMPLETED; nunca reenvia.

### Consulta operacional sem reenvio

No Biblr, consulte uma operação pelo identificador já utilizado no despacho:

```bash
python -m vbp.cli voice charon-status DSS001-scene-001
```

O comando faz somente uma leitura autenticada do estado remoto e informa `STARTED`, `UNCERTAIN`, `COMPLETED` ou `NOT_FOUND`. Ele não emite ticket, não chama o provedor e não autoriza repetição automática. Em `STARTED` ou `UNCERTAIN`, a operação deve ser reconciliada por evidência externa antes de qualquer decisão manual.


A identidade do ator é derivada do token autenticado no Worker. O cliente não pode escolher o ator. O token de aplicação pode gravar somente eventos de captura e eventos de auditoria denied; apenas o token de revisor pode registrar aprovações/revogações.

### Provisionamento

1. Crie/acesse uma conta Cloudflare e confirme o plano Workers Free com Durable Objects SQLite. No Free, há limites diários de requests/CPU e gravações SQLite; o armazenamento SQLite é limitado a 5 GB por conta. Consulte as quotas vigentes antes do deploy; exceder limites pode fazer operações falharem, sem conversão automática para o plano pago. Em Workers Paid, há cobrança por uso.
2. No diretório video-biblico-pipeline, execute python scripts/generate-charon-authority-secrets.py --reviewer-id <identificador-exato-do-revisor>. O script gera .env.authority.local e authority-worker/.authority-secrets.json, ambos ignorados pelo Git, sem imprimir tokens.
3. Adicione como GitHub Actions repository secrets: CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID, APP_TOKEN_SHA256, REVIEWER_TOKEN_SHA256 e REVIEWER_ID. O API token deve ter permissão para publicar Workers e administrar o binding Durable Objects. Os dois hashes devem vir do arquivo .authority-secrets.json; não use os tokens em texto puro como secrets de hash.
4. Depois que a PR for integrada à main, execute Actions → Deploy Charon Authority (TTS disabled) → Run workflow. O workflow só roda em main, publica o Worker e mantém TTS desabilitado.
5. Alternativa de deploy manual: na pasta authority-worker, execute npx wrangler@4.175.0 deploy --secrets-file .authority-secrets.json, com autenticação Cloudflare já configurada. Não execute o deploy antes de gerar e fornecer os secrets obrigatórios.
6. Preencha BIBLR_VOICE_AUTHORITY_URL em .env.authority.local com a URL workers.dev e copie as quatro linhas desse arquivo para o .env local do Biblr.
7. Não grave tokens, hashes, service account JSON ou .dev.vars no Git.


### Limite de rollback do provedor

O SQLite-backed Durable Object oferece Point-in-Time Recovery por até 30 dias. Isso protege contra erros operacionais, mas também significa que um administrador da conta Cloudflare pode restaurar o objeto para um estado anterior. Portanto, este backend está fora do domínio de restauração do SQLite local do Biblr, mas ainda não é imutável contra um administrador/restore da própria conta Cloudflare. Não execute PITR no namespace de produção sem reconciliar o head com evidência externa independente. Se o modelo de ameaça exigir resistência também a rollback administrativo do provedor, será necessário adicionar um segundo anchor imutável (por exemplo, R2 Bucket Lock em bucket separado ou outro trust domain) antes da homologação final.

### Charon / TTS

O gateway implementa Gemini 3.8 Flash TTS via Google Cloud Agent Platform API com service account OAuth, mas a integração é deliberadamente inoperante por padrão. O modelo usa Pay-as-you-go, sem franquia gratuita para essa versão. A tabela oficial informa US$ 0,50 por 1 milhão de contagem de texto e US$ 9 por 1 milhão de contagem de áudio até 31/12/2026; a partir de 01/01/2027, US$ 1 e US$ 18, respectivamente. Valores em USD, sujeitos à medição e às regras do Google Cloud. Para qualquer homologação tarifada, o owner deve primeiro revisar preço, projeto Google Cloud, permissões IAM e política de faturamento. Só então pode provisionar GOOGLE_SERVICE_ACCOUNT_JSON, GCP_PROJECT_ID, TTS_ENABLED=true e TTS_BILLING_ACKNOWLEDGED=I_ACKNOWLEDGE_BILLABLE_TTS. O projeto deve ser definido em GCP_PROJECT_ID no wrangler.toml.

O adapter solicita WAV PCM de 16 bits, mono, 48 kHz (`AUDIO_WAV`), formato documentado pelo Gemini 3.8 Flash TTS. A chamada ao provedor ocorre uma única vez depois do commit de STARTED. Qualquer timeout, erro de transporte ou resposta inválida passa a UNCERTAIN; não há retry automático. O áudio não é persistido pelo serviço de autoridade. Se a resposta HTTP se perder depois de COMPLETED, o status e o hash permanecem disponíveis, mas o áudio deverá ser reconciliado pela evidência do provedor; não reenvie a operação.

### Alternativa Gemini Developer API (Free)

A mesma voz nativa Charon e o modelo `gemini-3.8-flash-tts` podem ser solicitados pelo endpoint Interactions, sem service account. A [tabela do Gemini Developer API](https://ai.google.dev/gemini-api/docs/pricing) lista uma modalidade gratuita e uma tarifada distintas; uma chave não prova elegibilidade gratuita. A configuração permanece desabilitada por padrão.

Pré-condições antes de qualquer ativação: confirmar que a chave pertence ao projeto **sem faturamento habilitado**, confirmar quota disponível para o modelo e aceitar os termos aplicáveis (inclusive uso de dados no Free), provisionar a autoridade externa e registrar aprovação de voz com evidência e escopo. Não usar a chave de um projeto pago. A confirmação do owner é declaração operacional, não verificação automática da conta pelo Worker.

Configuração da rota, somente após esses gates:
- `TTS_ROUTE=developer-free`
- `TTS_BILLING_ACKNOWLEDGED=false`
- `TTS_FREE_PROJECT_ACKNOWLEDGED=I_VERIFIED_UNBILLED_GEMINI_PROJECT`
- Secret de deployment: `GEMINI_API_KEY` (secret, não TOML/Git).
- `TTS_ENABLED` deve permanecer `false` até autorização explícita de um teste delimitado; a produção integral depende da homologação dessa amostra.

A rota não tenta Agent Platform se houver falha, limite de quota ou resposta inválida. Solicita explicitamente WAV mono PCM de 16 bits a 24 kHz, taxa nativa documentada na [documentação de áudio](https://ai.google.dev/gemini-api/docs/speech-generation#output-formats). O contrato Agent Platform continua a 48 kHz. O gateway valida a taxa correspondente à rota e registra o hash dos bytes efetivamente recebidos; o Biblr usa o mastering FFmpeg existente para produzir o master de 48 kHz. Qualquer formato incompatível fica UNCERTAIN e não é reenviado. O limite do corpo JSON é aplicado na leitura, antes da decodificação do áudio. A aprovação pinada para Developer Free deve conter `"route": "developer-free"` e evidência correspondente. O cliente inclui a rota no escopo do ticket; autorização anterior sem esse campo é exclusiva de Agent Platform. O orçamento local da rota explicitamente aprovada é limitado a zero, sem mudar preço estimado de outros provedores. A quota real e ausência de faturamento não são verificáveis automaticamente pelo gateway e devem ser confirmadas antes de ativar. Em 18/12/2026 o owner executou quatro cenas de teste interno por esta rota (PR #164); a cota e a ausência de cobrança não foram conferidas de forma independente.

### Verificações locais/CI

- node --test tests/authority-core.test.mjs
- node tests/worker-smoke.mjs (executado com Wrangler dev local e secrets sintéticos)
- npx wrangler@4.175.0 deploy --dry-run --outdir ./dist

A suíte usa store em memória e transporte sintético. Ela não prova deploy, OAuth Google, consumo de TTS, faturamento, rede de produção ou homologação Windows.
