# Biblr — Revisão técnica do PR #79

**Parecer: CHANGES REQUIRED**  
**independent: false** — revisão feita pelo mesmo agente que participou da implementação. Uma segunda revisão, por alguém que não implementou o PR, permanece pendente.

## Escopo e estado

PR #79 aberto, de `feature/voice-lab-multi-provider` para `main`. Head confirmado no GitHub e no checkout: `31512af44156f9e8239b5028ec1e6aacaa2a3fb8`. Base do PR: `6f1f99bafe4360a72c1539a51220241554c8e1f7`. O diff contém 15 arquivos, incluindo os adapters em `voices.py`, o catálogo `tts_providers.py`, integração em `media.py`, `pipeline.py` e `cli.py`, templates, benchmark e testes. `state.py` e `local_files.py` foram inspecionados como dependências do fluxo, sem mudanças nesse diff. O checkout e o PR foram preservados. Não houve síntese, seleção ou pontuação de vozes reais, nem envio de dados ou credenciais aos provedores. [PR #79](https://github.com/Mayerikson/Biblr/pull/79)

A implementação converge para um mesmo fluxo de inventário, preparação e manifesto, com retorno comum de áudio e MIME. Reutiliza o limite temporal do Budget, autorização explícita, cache por entrada, SQLite cumulativo e validação do arquivo escolhido para render. Os adapters e a lógica de governança ainda dividem `voices.py`. O bloqueio de transporte ocorre antes do HTTP ou do carregamento de ADC. O parecer se refere à confiabilidade do PR e à eventual homologação, sem atribuir risco de cobrança real no commit presente.

## Provedores — contratos documentais

| Provedor | Confirmado no código e nas fontes consultadas | Pendente |
|---|---|---|
| Gemini TTS | `voices.py:323–356,428–437` envia API key em header, envia texto/estilo/voz via Interactions e decodifica blocos de áudio. Charon tem identidade fixa no código. O SDK oficial versionado oferece Interactions. | Confirmar o catálogo para `gemini-3.8-flash-tts`, schema exato do pedido e das etapas da resposta, suporte de estilo, MIME/PCM, limites e tarifa vigente. O guia oficial não ficou acessível pelo proxy. |
| ElevenLabs | `voices.py:373–385` usa `POST /v1/text-to-speech/{voice_id}`, `xi-api-key`, `model_id`, `language_code` e `output_format`. O cliente oficial versionado corrobora rota e parâmetros. | Confirmar ID `eleven_v4`, disponibilidade da voz, formato MP3 permitido pelo plano, limite e custo efetivo por modelo/plano. |
| Fish Audio S3 Pro | `voices.py:359–370` usa `POST /v1/tts`, Bearer, header `model`, `reference_id`, MP3 e idioma. O guia e a ficha oficiais documentam o modelo, o endpoint, os IDs de referência e tags regionais. Tabela oficial de S3 Pro: US$15 por milhão de bytes UTF-8. | Limites efetivos de tamanho/concorrência por conta, vínculo entre a voz remota e a amostra, política comercial e validade das tarifas locais. |
| Google Cloud Chirp 3 HD | `voices.py:388–415` usa cliente REST com ADC, nome da voz, `pt-BR`, `LINEAR16`, timeout de 30 s e `retry=None`. O proto oficial confirma host, `/v1/text:synthesize`, limite de 5.000 bytes e cabeçalho WAV em LINEAR16. A velocidade é aplicada localmente. | Verificar catálogo Chirp pt-BR, projeto/credencial e escopos autorizados, quota e tarifa vigente. O placeholder zero bloqueia estimativas novas. |

Fontes oficiais consultadas em 11/12/2026, com revisões fixadas. [Google Gen AI SDK](https://github.com/googleapis/python-genai/blob/ea7aaf659be334c2754b8faecf1836690e8cadfc/google/genai/_gaos/interactions.py) · [SDK ElevenLabs](https://github.com/elevenlabs/elevenlabs-python/blob/b3888d9b133437a6d0afd0a516a800258ca24fae/src/elevenlabs/text_to_speech/raw_client.py) · [Fish Quick Start](https://github.com/fishaudio/docs/blob/5e76ddb42fa2cc0f7e0cf1989f253ddf31053e93/developer-guide/getting-started/quickstart.mdx) · [Ficha S3 Pro](https://github.com/fishaudio/docs/blob/5e76ddb42fa2cc0f7e0cf1989f253ddf31053e93/developer-guide/models-pricing/models/s3-pro.mdx) · [Tarifas e limites Fish](https://github.com/fishaudio/docs/blob/5e76ddb42fa2cc0f7e0cf1989f253ddf31053e93/developer-guide/models-pricing/pricing-and-rate-limits.mdx) · [Proto Cloud TTS](https://github.com/googleapis/googleapis/blob/7d7ee2b7e041e28a3f207fd77180133f0701b9e3/google/cloud/texttospeech/v1/cloud_tts.proto)

A tentativa de consultar as páginas oficiais abaixo retornou HTTP 403 **no túnel do proxy**, antes da resposta das páginas. Identidade comercial, catálogo e condições contratuais pendentes permanecem **NOT_RUN**. [Gemini Speech Generation](https://ai.google.dev/gemini-api/docs/speech-generation) · [ElevenLabs Convert](https://elevenlabs.io/docs/api-reference/text-to-speech/convert) · [Chirp 3 HD](https://cloud.google.com/text-to-speech/docs/chirp3-hd) · [Preços Cloud TTS](https://cloud.google.com/text-to-speech/pricing)

## Achados

Os caminhos abaixo são relativos a `video-biblico-pipeline`. Os ensaios locais descritos usam dados em memória ou fixtures temporárias.

### HIGH-01 — A tarifa continua a mesma após troca de modelo Fish

- **Local:** `vbp/voices.py:265–299,716–737`, `vbp/tts_providers.py:16–30`, `config/voices.example.toml:18–26`.
- **Evidência reproduzível:** em ensaio offline, `effective_identity` aceitou `model="drama-3"` e `estimate_selected_voice_cost` retornou US$0,015 para mil bytes usando o preço de S3 Pro. A tabela oficial indica US$0,010 por mil durante a promoção até 15/12/2026 às 08:00 UTC e US$0,050 de tabela após o fim da promoção. O mesmo overlay continua válido durante e após a transição. A vigência também é opcional na função de preço, inclusive para instalações legadas de Gemini.
- **Consequência:** após a promoção o teto pode autorizar uma reserva 70% abaixo do custo de tabela nesse cenário, se o transporte for futuramente habilitado.
- **Correção:** vincular tarifas aprovadas a provedor/modelo/unidade/plano e vigência, com identificação persistida na reserva. Bloquear modelo desconhecido e tarifa ausente ou vencida. Testar troca de modelo e fronteira UTC, além de migração dos templates legados.

### HIGH-02 — A amostra auditada pode ser atribuída à voz errada

- **Local:** `vbp/voices.py:796–834,870–878,929–943`.
- **Evidência reproduzível:** a função lê qualquer WAV elegível dentro de `amostras`, deriva SHA-256 dos bytes e atribui a identidade a partir da configuração atual. Nenhum sidecar ou registro de captura é exigido. A seleção confirma esse par contra a própria auditoria. Portanto, um WAV de outro provedor com o mesmo nome esperado, sob um vínculo Fish ou Chirp válido, pode ser registrado com a identidade configurada. A leitura estática confirma a cadeia; não executei score/select sobre o perfil real.
- **Consequência:** o SHA protege os bytes escolhidos, mas a auditoria auditiva e a posterior verificação de direitos podem referir-se a uma voz diferente daquela requisitada em produção.
- **Correção:** exigir procedência verificável do WAV, com digest, voz, provedor, modelo e evidência de captura ou atestação humana explícita de origem. Vincular esses dados aos direitos separadamente. Testar troca de amostras entre provedores e mudança de vínculo entre auditoria e seleção.

### HIGH-03 — Auditoria e direitos legados não vinculam a identidade efetiva de m-documentario-45

- **Local:** `vbp/voices.py:638–713,716–726`, `vbp/media.py:425–443`.
- **Evidência reproduzível:** seguir `prepare_selected_voice` para perfil não Charon com Gemini ou ElevenLabs. Depois de validar fichas, notas e hash, a função usa a voz/modelo efetivos da configuração. O teste de igualdade entre identidade e direitos/auditoria só roda para `NEW_PROVIDERS`. Uma alteração direta na configuração pode mudar a voz mantendo a mesma ficha e referência selecionadas. O hash de cache muda, mas o gate de preparação aceita a identidade alterada.
- **Consequência:** lacuna herdada no caminho que o PR preserva. Ao liberar transporte, um cache miss poderia solicitar outra voz com a aprovação anterior.
- **Correção:** vincular a identidade de todos os provedores à auditoria e aos direitos. Manter migração explícita que bloqueie novas chamadas enquanto o perfil legado não for revinculado. Testar configuração alterada diretamente e preservar Charon e m-documentario-45 como perfis separados.

### MEDIUM-01 — O benchmark equaliza formato, mas não controla volume

- **Local:** `vbp/voice_benchmark.py:55–79`, `tests/test_voice_multiprovider.py:181–213`.
- **Evidência reproduzível:** o comando FFmpeg altera canal, taxa e codificação, sem medição de LUFS/true peak ou filtro de ganho. O teste substitui FFmpeg por função que escreve o PCM original de 16 bits a 24 kHz, mas verifica apenas `PASS` e existência do WAV. Uma diferença de loudness pode persistir entre provedores.
- **Consequência:** a preferência auditiva pode acompanhar o nível de reprodução. O sidecar anuncia PCM24/48 kHz sem validar os parâmetros finais de forma explícita.
- **Correção:** definir normalização auditiva com loudness e true peak registrados, verificar mono/48 kHz/PCM24 após decodificação e manter originais. Testar FFmpeg local com fixtures em níveis distintos, sem síntese.

### MEDIUM-02 — Texto, latência e custo do benchmark dependem do relato do operador

- **Local:** `vbp/voice_benchmark.py:16–21,33–53,75–79,93–119`, `vbp/tts_providers.py:53–63`, `vbp/media.py:568–585`.
- **Evidência reproduzível:** um sidecar que declara o SHA do texto padrão, a configuração esperada e o SHA dos bytes apresentados passa mesmo se o texto falado for outro. `model_version`, latência e custo efetivo são opcionais; para métricas há checagem de tipo e finitude, sem confirmação de origem da medição. A identidade não inclui direção vocal. Sidecars do pipeline também não formam diretamente o contrato do benchmark (`profile_id`, campo de voz por provedor e `provider_settings` diferem de `voice` e `configuration`).
- **Consequência:** os hashes preservam a integridade do material fornecido. Não evidenciam, por si, igualdade de conteúdo, identidade no fornecedor, metodologia de latência ou cobrança. Uma captura por adaptador serve apenas para triagem.
- **Correção:** adotar um manifesto comum com identidade, direção e recibo/atestação da captura. Validar a transcrição por revisão humana, padronizar fronteira de medição e registrar amostras repetidas. Separar métricas verificadas das declaradas. Manter notas e seleção sob controle humano.

### MEDIUM-03 — A reserva cumulativa não reconcilia custo efetivo ou tentativas incertas

- **Local:** `vbp/state.py:191–244`, `vbp/media.py:427–430,449–469,512–524,568–577`.
- **Evidência reproduzível:** o SQLite soma estimativas em microdólares de reservas, tentativas iniciadas e retornos recebidos. Falha incerta em `STARTED` retém a reserva e impede nova tentativa da mesma cena e hash. Mudar texto ou configuração produz outra chave, que pode ser elegível se houver saldo. O manifesto grava `effective_cost_usd: null` e `cost_confirmed: false`. A flag de não retry no Chirp reduz repetição automática, e a reserva ativa impede autorização paralela no mesmo episódio/banco.
- **Consequência:** o limite aplica-se à estimativa local. Uma execução com identidade alterada pode pedir a mesma cena após falha incerta e gerar uma segunda cobrança. A cobrança efetiva e a resolução de reservas antigas ficam sem trilha operacional.
- **Correção:** desenhar reconciliação manual ou autenticada, vinculada a ID de tentativa/recibo e com trilha append-only. Bloquear repetição da cena incerta quando a identidade mudar até autorização explícita. Testar timeout após aceitação, interrupção antes do manifesto, cache íntegro e tentativa com hash diferente.

### MEDIUM-04 — Os testes dos adapters não garantem o formato real de áudio

- **Local:** `vbp/voices.py:323–385,796–808`, `vbp/media.py:524–546`, `tests/test_voice_multiprovider.py:57–103`.
- **Evidência reproduzível:** o teste Fish aceita `b"ID3valid-fixture"`, que não comprova um fluxo MP3 decodificável. Para MP3, o pipeline verifica duração com ffprobe sem exigir codec/container esperados; o adapter legado ElevenLabs aceita o parâmetro de formato configurável, mas reporta `audio/mpeg` fixo. Para WAV de revisão, experimento em memória com cabeçalho declarando um quadro sem bytes PCM retornou `getnframes() == 1` e `readframes(1) == b""`; `_reviewed_provider_sample` faz apenas a primeira checagem. Os testes do SDK Chirp verificam os argumentos de um stub, sem serialização real do SDK.
- **Consequência:** fixture verde pode mascarar problema de codec, truncamento ou divergência entre o adapter e seu contrato. Uma amostra sem PCM pode passar pela checagem estrutural de revisão.
- **Correção:** exigir extensão, MIME, container, codec e leitura de frames coerentes, com fixtures válidas e malformadas. Verificar formatos explícitos do ElevenLabs e base64/MIME do Gemini. Exercitar o SDK oficial por transporte local interceptado.

### LOW-01 — A indicação de autorização explícita diverge do bloqueio real

- **Local:** `vbp/media.py:458–471`, `vbp/voices.py:306–311,388–391,440–445`.
- **Evidência reproduzível:** uma execução com trabalho pendente pode sugerir `--tts-live` como confirmação. O transporte tem bloqueio incondicional, inclusive no sample ao vivo, e o caminho de mídia libera a tentativa quando detecta essa situação.
- **Consequência:** operador pode interpretar uma confirmação local como suficiente para executar. O bloqueio em si funciona.
- **Correção:** informar o estado de transporte desabilitado e os pré-requisitos do modo offline. Distinguir falta de autorização, transporte indisponível e falha externa.

### LOW-02 — Benchmark incompleto pode encerrar com código zero

- **Local:** `vbp/cli.py:342–350`, `vbp/voice_benchmark.py:93–119`.
- **Evidência reproduzível:** com os quatro vínculos preparados e diretório de capturas vazio, cada linha permanece `NOT_RUN`. A CLI só retorna código diferente de zero para `FAIL` ou `BLOCKED`. O mesmo ocorre se FFmpeg estiver ausente e os demais pré-requisitos forem válidos.
- **Consequência:** uma automação baseada apenas no código de saída pode confundir um benchmark incompleto com comparação concluída.
- **Correção:** diferenciar planejamento sem capturas e validação solicitada. No segundo caso, retornar estado incompleto explícito e testar capturas ausentes, FFmpeg ausente e resultados parciais.

### INFORMATIONAL-01 — Proteções preservadas no diff

- **Local:** `vbp/voices.py:192–264,536–635,648–706`, `vbp/media.py:425–436,703–765`, `vbp/state.py:191–244`.
- **Evidência reproduzível:** `git diff --name-only 6f1f99b..31512af` não lista artefatos editoriais, registro DSS001, arquivos originais Charon, SQLite ou primitives de filesystem. O caminho Charon conserva checagem da referência canônica, hash da seleção e vínculo da auditoria ao hash, assim como perfil separado. As fichas usam verificação conjunta, lock e journal. O caminho de render consulta nome e hash no manifesto e usa o artefato validado. As chaves permanecem no contexto em memória; o sidecar lista campos explícitos e a falha no provedor é sanitizada. Aceite de processamento e confirmação de direitos são gates distintos.
- **Consequência:** a estrutura existente de proteção foi mantida. A revisão de código não comprova os direitos, a autenticidade das vozes ou a compatibilidade Windows nativa.
- **Correção recomendada:** nenhuma mudança derivada deste achado. Repetir casos de concorrência, recuperação e validade do artefato na revisão seguinte e manter a verificação humana das licenças.

## Matriz de verificações

| Verificação | Resultado |
|---|---|
| Head, base e branch no GitHub, diff integral local | PASS |
| `git diff 6f1f99b..31512af --check` e checkout limpo | PASS |
| CI GitHub do SHA auditado | PASS, dois checks `testes` |
| Suíte local em Linux, com `socket` e `connect` negados por seccomp, sem cache de pytest ou bytecode no checkout | PASS, 430 testes em 16,16 s |
| Reutilização do Budget, SQLite cumulativo, guarda de transporte, manifesto e cache, com os limites acima | PASS |
| Vínculo entre tarifa vigente e modelo efetivo | FAIL |
| Proveniência e vínculo de identidade completos para todos os provedores | FAIL |
| Benchmark com integridade de captura e preservação dos originais nas fixtures | PASS |
| Benchmark justo para homologação auditiva e reconciliação financeira | FAIL |
| Provas reais de áudio, cobrança, credenciais e quotas dos quatro provedores | NOT_RUN |
| PCM/hash do Charon original e validação Windows nativa neste ambiente | NOT_RUN |
| Verificação jurídica de direitos e licença por voz, e revisão independente por terceiro | NOT_RUN |

CI do commit confirmado pela API. [Execução 48787913712](https://github.com/Mayerikson/Biblr/actions/runs/48787913712/job/149992966688) · [Execução 48787907773](https://github.com/Mayerikson/Biblr/actions/runs/48787907773/job/149992944811)

## Decisão

**CHANGES REQUIRED.** Corrigir o vínculo de tarifa, amostra e direitos antes de integrar o PR. Manter o transporte bloqueado durante a correção. Para a homologação, exigir validação documental do modelo, dos parâmetros e das condições comerciais por provedor, contrato de captura verificável, comparação auditiva controlada e revisão independente por outra pessoa.
