# Voice Lab multiprovedor

Base em `6f1f99b`, merge do PR #78. Os 419 testes do baseline passaram com rede bloqueada antes das alterações. O perfil Charon continua ligado ao Gemini e ao SHA-256 original. `m-documentario-45` permanece independente. O transporte remoto do Voice Lab continua bloqueado.

## Contrato e integração

`vbp/tts_providers.py` identifica o campo de voz, autenticação, idioma e extensão de cada provedor e valida as configurações adicionais de Fish e Chirp. Os adaptadores em `vbp/voices.py` retornam bytes e formato. A preparação confere consentimento de processamento, seleção e auditoria. A estimativa é calculada antes de reservar; nenhum adaptador grava SQLite, manifesto ou eventos.

O pipeline reaproveita a reserva cumulativa por episódio, limites por lote, `Budget` para o tempo de execução e o Observer. Uma tentativa incerta mantém a reserva para reconciliação. O SDK Chirp recebe `retry=None`. O pipeline continua escolhendo um único provedor explícito e preserva o bloqueio da etapa ao falhar. A comparação offline reporta falhas por provedor sem escolher automaticamente uma alternativa.

No cache, Gemini e ElevenLabs conservam as chaves existentes. Fish e Google Cloud incluem também configuração efetiva, modelo, voz/ID, idioma e formato, além da velocidade do Chirp. Os sidecars registram latência de síntese medida, hash e estimativa. O custo efetivo inicia como desconhecido. O renderer FFmpeg usa o arquivo e SHA-256 do manifesto validado, conforme o PR #78.

## Configuração e autenticação

| Provedor | Chave em `[narracao].provedor` | Configuração e credencial |
| --- | --- | --- |
| Gemini | `gemini` | API Interactions e `GEMINI_API_KEY`. O perfil reservado Charon exige a voz e o selo originais. |
| ElevenLabs | `elevenlabs` | Endpoint existente por ID de voz. Chave `ELEVENLABS_API_KEY`. |
| Fish Audio | `fish` | `POST /v1/tts`, modelo no header, ID explícito no perfil e `FISH_API_KEY`. O template usa `s3-pro`. O modelo permanece configurável; cadastre uma tarifa vigente para cada modelo usado. MP3 é o formato aceito nesta integração. |
| Google Cloud Chirp | `google_cloud` | SDK oficial `google-cloud-texttospeech` no extra opcional `voz-google-cloud`. REST com Application Default Credentials. Voz `pt-BR-Chirp3-HD-...`, origem LINEAR16 e normalização local para WAV PCM24 mono/48 kHz. Velocidade explícita de 0,5 a 2,0 aplicada localmente pelo FFmpeg. |

As configurações locais são preservadas. O template traz os provedores desligados. Para configurar uma futura homologação autorizada de Chirp, instale o extra com `pip install ".[voz-google-cloud]"` e prepare ADC no projeto autorizado, fora do pacote e do Git. O adaptador não usa a chave do Gemini. O gate bloqueia antes de importar o SDK ou resolver ADC. A capacidade de autenticação real, os modelos e latências remotas permanecem NOT_RUN.

## Direitos e aprovação

Fish e Chirp exigem aceite de processamento identificado pelo provedor. A amostra WAV para auditoria e seleção precisa estar em `amostras` do próprio perfil e ser indicada por `--source`. A auditoria exige o registro de captura e a atestação revisada descritos em [Segunda rodada do PR #79](../historico/PR-79-SECOND-ROUND-FIXES.md). Ela grava SHA-256, identidade e procedência. A seleção preserva esses bytes na referência e deixa os direitos pendentes. A preparação exige que a evidência de direitos confirme o mesmo vínculo e hash, e Fish exige evidência documental de consentimento da voz. Mudanças de modelo, voz, formato ou velocidade que alterem o vínculo exigem nova revisão. Nenhuma ficha real foi modificada. O gate humano editorial permanece independente.

## Tarifas e limites

Fish S3 Pro publica US$ 15 por milhão de bytes UTF-8, equivalente a US$ 0,015 por mil bytes. O template registra essa estimativa em `[providers.fish.tariffs.s3-pro]`, com vigência, versão e fonte obrigatórias. Movimente tarifas legadas para as tabelas do modelo correspondente após a revisão da fonte. Chirp usa caracteres para orçamento e o limite de conteúdo do request é separado, em bytes UTF-8. A tarifa no exemplo fica zerada para exigir valor aprovado antes do planejamento; não é uma estimativa de custo gratuito. Franquias não são deduzidas automaticamente. Gemini e ElevenLabs preservam as estimativas legadas.

O registro histórico de 02/12/2026 indica alteração da tarifa de Gemini 3.8 Flash TTS em 01/01/2027. O Cloud recebeu 403 do proxy ao consultar a página de preços. Valores novos, moeda do plano e vigência seguem pendentes de verificação documental. O template carrega a data de expiração `pricing_valid_before = "2027-01-01"`, que bloqueia o planejamento pela tarifa legada nessa data. A adição é opcional para configurações locais que ainda não têm esse campo. Atualize os campos de texto e áudio com a tabela oficial vigente antes de qualquer futura autorização de gasto. A integração offline não mediu cobrança.

Fontes: [Fish S3 Pro](https://github.com/fishaudio/docs/blob/ac986719ab87894831820ccdb5d5a1f0d96cdd26/developer-guide/models-pricing/models/s3-pro.mdx), [Fish API](https://github.com/fishaudio/docs/blob/ac986719ab87894831820ccdb5d5a1f0d96cdd26/api-reference/endpoint/openapi-v1/text-to-speech.mdx), [Fish preços](https://github.com/fishaudio/docs/blob/ac986719ab87894831820ccdb5d5a1f0d96cdd26/developer-guide/models-pricing/pricing-and-rate-limits.mdx), [Google Cloud contrato v1](https://github.com/googleapis/googleapis/blob/master/google/cloud/texttospeech/v1/cloud_tts.proto), [Google Cloud Chirp](https://cloud.google.com/text-to-speech/docs/chirp3-hd), [Google Cloud preços](https://cloud.google.com/text-to-speech/pricing), [Gemini preços](https://ai.google.dev/gemini-api/docs/pricing).

## Homologação Windows e rollback

Use uma cópia descartável do commit em Windows nativo e execute os testes Voice Lab e a suíte com rede bloqueada. Registre Python, SQLite, FFmpeg, filesystem, resultados e pulos de symlinks. Rode o benchmark apenas com capturas permitidas. Registre consentimento, direitos e tarifas separadamente. Não use o WAV Charon como fonte de Chirp. Esta rodada verificou Linux; Windows e serviços reais permanecem NOT_RUN.

Em PowerShell, em um checkout dedicado e sem rede, a partir de `video-biblico-pipeline`:

```powershell
[Environment]::OSVersion.VersionString
python -B -c "import sys, sqlite3; print(sys.version); print(sqlite3.sqlite_version)"
git rev-parse HEAD
ffmpeg -version
python -B -m pytest -o addopts= -v -rs tests/test_voice_multiprovider.py tests/test_voice_card_transactions.py tests/test_tts_budget.py tests/test_render_audio_identity.py
python -B -m pytest -o addopts= -q -rs
git diff --check
```


Para rollback, volte o código e os exemplos pelo revert do PR. Deixe Gemini/ElevenLabs como seleção operacional existente. Preserve a biblioteca, hashes, manifestos e ledger SQLite; o esquema adicional de reconciliação é aditivo e preserva as tabelas anteriores. Guarde o material novo de benchmark separado da biblioteca. A reconciliação de tentativas encerradas é local e requer comprovante revisado. Consulte o procedimento no relatório de correções.

## Evidência de validação

- **PASS** — 419 testes na base, 80 testes focados e 430 na suíte final, com sockets bloqueados no kernel.
- **PASS** — preservação dos registros DSS001, do fixture CVI, do código de transação de fichas e do SQLite da base. A renderização verificada pelo manifesto segue coberta nas regressões do PR #78.
- **BLOCKED** — transporte remoto, incluindo SDK Chirp e resolução de ADC. O proxy também impediu a consulta às páginas oficiais de preços Chirp e Gemini.
- **NOT_RUN** — Windows nativo, instalação do SDK em ambiente real, autenticação, síntese, latência remota e tarifas efetivamente cobradas.
- Custo indicativo para o texto de benchmark (176 caracteres, 179 bytes UTF-8): Fish S3 Pro US$ 0,002685; Gemini na estimativa legada US$ 0,002362; ElevenLabs no exemplo local US$ 0,01408; Chirp depende da tarifa aprovada. Nenhuma dessas estimativas habilita gasto.

`independent: false`
