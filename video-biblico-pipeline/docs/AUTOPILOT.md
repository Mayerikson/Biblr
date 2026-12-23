# Piloto automático

O motor produz sozinho com as IAs configuradas. Você cadastra o tema, dá o OK no
roteiro e confere o vídeo. Nenhum assistente externo participa.

    tema -> roteiro -> storyboard e direção -> SEU OK -> imagens -> narração -> vídeo

A aprovação continua obrigatória, e a publicação nunca é automática.

## Preparar uma vez (PowerShell, em `video-biblico-pipeline`)

```powershell
.venv\Scripts\activate
pip install -e ".[imagens,voz-local]"
Copy-Item config\pipeline.autopilot.example.toml config\pipeline.toml   # se já tiver um pipeline.toml, mescle
python scripts\vbp.py voice setup-kokoro    # baixa cerca de 354 MB e confere o SHA-256
python scripts\vbp.py doctor
```

No `.env`: `GEMINI_API_KEY`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`,
`TELEGRAM_BOT_TOKEN` e `TELEGRAM_ALLOWED_CHAT_IDS`. Sem Telegram, use
`canal = "cli"` em `[aprovacao]`.

## Usar

```powershell
python scripts\vbp.py add EP001 --titulo "..." --tema "..." --referencias "..."
python scripts\vbp.py autopilot --images-live
```

Quando o roteiro ficar pronto, responda `/aprovar EP001` ou `/ajustar EP001 motivo`
no Telegram, ou rode `python scripts\vbp.py approve EP001 --por "Seu nome"`.

Para iniciar com o Windows, sem janela aberta (troque a pasta se for outra):

```powershell
schtasks /Create /TN "Biblr Autopilot" /SC MINUTE /MO 15 /TR "cmd /c cd /d C:\Users\Mayerikson\Biblr\video-biblico-pipeline && .venv\Scripts\python.exe scripts\vbp.py autopilot --uma-vez --images-live"
```

## Como ele decide

| Situação | O que faz |
|---|---|
| Roteiro novo | Avisa uma vez e espera seu OK |
| Conteúdo mudou depois do OK | Pede novo OK; não renderiza |
| Limite diário, chave ausente, rede fora | Tenta de novo em 1 hora |
| Falha inesperada | Tenta de novo em 10 minutos; para após 2 falhas |
| Você mudou a configuração | Tenta de novo na próxima passada |
| Vídeo pronto | Avisa uma vez e para |

## Conectores

| Etapa | Gratuito e pronto | Observação |
|---|---|---|
| Roteiro e direção | Ollama local; Gemini com cota gratuita | Fallback pela ordem de `llm.cadeia` |
| Imagens | Cloudflare FLUX.2 klein 4B; Automatic1111 local | 10.000 neurons/dia grátis; cerca de 100 por imagem (estimado) |
| Voz | Kokoro local (`pm_alex`, `pm_santa`, `pf_dora`) | Apache-2.0; usa espeak-ng (GPL) como dependência |
| Voz | Azure Speech, Gemini Charon/Kore, Chirp, Fish, ElevenLabs | Transporte remoto bloqueado em `voices._require_remote_transport` |

O Cloudflare Workers Free recusa chamadas acima da cota. No plano pago, o
excedente é cobrado; os limites locais do motor continuam valendo.

## Pendente do owner

- Decidir se libera o transporte TTS remoto. Sem isso, Azure e Charon não falam.
- Direitos comerciais das imagens FLUX: issue #160 continua aberta.
- Vídeo por IA (LTX) depende de GPU e segue manual: `scripts/image_first.py` (PR #340).
