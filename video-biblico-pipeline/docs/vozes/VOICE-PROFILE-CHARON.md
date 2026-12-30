# Perfil de voz — Documentário Charon

**ID:** `m-documentario-charon`  
**Provedor:** Gemini  
**Voz:** Charon  
**Preset:** `charon-documentary-v1`  
**Estado:** selecionado no Voice Lab; direitos de uso pendentes de verificação.

## Caracterização

Voz masculina adulta madura, grave moderada, com pausas deliberadas. Auditoria registrada pelo owner: **4,0/5**.

## Arquivos locais de referência

- Ficha: `workspace/voices/m-documentario-charon/ficha.json`
- Referência do perfil: `workspace/voices/m-documentario-charon/referencia.wav`
- Master aprovado: `amostras/mastering/A-documentary-48k.wav`
- Hash SHA-256 do master: `b7771ef820fade744e74238a0281b24cc4c5ddbc39919569750821abfd109c3d`

Os arquivos de áudio e a ficha JSON permanecem no workspace local. Este documento versiona somente os metadados necessários à continuidade; não contém áudio, credenciais ou dados pessoais.

## Contrato técnico do master

- Container: WAV
- Canais: mono
- Sample rate: 48 kHz
- PCM: 24-bit (`pcm_s24le`)
- High-pass: 70 Hz
- Equalização: 140 Hz (+1,5 dB), 300 Hz (-1,5 dB), 3.000 Hz (+1,5 dB)
- Compressor: threshold 0,125; ratio 2,5; attack 15 ms; release 100 ms
- Loudness: `I=-16 LUFS`, `TP=-1,5 dBTP`, `LRA=11`

O áudio original deve ser preservado; a masterização gera um arquivo derivado.

## Dados e direitos

Em 2026-12-10, o owner aceitou as condições de tratamento de dados do Gemini API Free Tier. Esse aceite não constitui licença de voz nem comprovação de direitos autorais ou de uso.

- `data_processing_acknowledgment.accepted = true`
- `rights.confirmed = false`
- `rights.status = pending_verification`

Não marcar os direitos como confirmados até que haja evidência adequada e revisão explícita.

## Rota gratuita para um episódio

A rota `developer-free` usa o plano gratuito do Gemini, sem alternativa paga em caso de falha. O Google pode ler e
usar os textos enviados: só texto original, sem dado pessoal, confidencial ou de cliente.

1. Aprove o roteiro e o storyboard do episódio.
2. Registre a autorização. Vale 48 horas, só para as falas atuais, com até 60 s estimados:
   `python scripts/prepare-charon-approval.py --episode ID --reviewer NOME --decision REFERENCIA --confirm-original-text --confirm-audited-reference --accept-free-data-use`
3. Ative a rota no gateway conforme o [README da autoridade](../../authority-worker/README.md). Ela vem desligada.
4. Gere a narração com `narracao.max_cost_usd = 0`: `python scripts/vbp.py run --episode ID --until NARRACAO --tts-live`.

As chamadas têm 20 s de intervalo, valor conservador e não medido na conta. Se uma cena terminar com resultado
incerto, ela não se repete sozinha. O revisor pode autorizar **uma** nova tentativa:
`python scripts/vbp.py run --episode ID --until NARRACAO --tts-live --retry-charon-scene 2 --reviewer NOME`.

O áudio não recebe licença registrada: o envio LIVE continua bloqueado até a decisão sobre os direitos.

## Uso no DSS001

A configuração local registrada seleciona `gemini` e `m-documentario-charon`. Na última verificação registrada, não havia WAV de narração em `workspace/episodios/DSS001` nem em `workspace/runs`. Portanto, a narração do DSS001 permanece **NOT_RUN**.

Nenhuma chamada TTS real foi executada nesta atualização. Manter o modo DRY_RUN e os limites de custo/chamadas; TTS real exige autorização explícita e os gates já existentes.
