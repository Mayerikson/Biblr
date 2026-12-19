# Voice Lab CLI — integração Piper local

A integração Piper utiliza o registro local `<voice_library>/piper-registry.json` e permanece separada dos adaptadores TTS remotos.

## Fluxo operacional

1. Vincular modelo ONNX e metadados:
   `python scripts/vbp.py voice bind --profile dss001 --provider piper --model-path "C:\\voices\\pt_BR.onnx"`
2. Gerar amostra sem rede/API:
   `python scripts/vbp.py voice piper-synthesize --profile dss001 --text "Texto curto para avaliação." --output "C:\\voices\\dss001\\piper.wav"`
3. Escutar a amostra e registrar quatro dimensões:
   `python scripts/vbp.py voice score --profile dss001 --provider piper --naturalness 4 --emotion 4 --style-match 5 --cleanliness 4 --auditor "editor" --source "C:\\voices\\dss001\\piper.wav"`
4. Registrar a evidência de direitos com a confirmação humana. Na primeira chamada, ou quando a referência mudar, o comando registra a evidência e invalida a avaliação anterior:
   `python scripts/vbp.py voice select --profile dss001 --provider piper --reviewer "editor" --rights-evidence "referência documental" --confirm-rights`
5. Após a mensagem de invalidação, escutar novamente e executar `voice score` com as quatro notas.
6. Repetir `voice select` com a mesma referência de direitos. A seleção só ocorre se a evidência não mudou e a avaliação atual continua válida.

A síntese cria um recibo JSON adjacente ao WAV. O registro só aceita recibo JSON regular de até 64 KiB, marcado como `SAMPLE_CREATED`, provider `piper`, modo `local`, caminho correspondente, SHA-256 do WAV e identidade ONNX/JSON iguais ao bind. Recibos ausentes, symlinks, JSON inválido ou oversized são rejeitados.

## Segurança e limites

- Piper não é adicionado a `tts_providers.PROVIDERS` e não entra no dispatcher remoto, no faturamento ou na cadeia de API.
- Não há download automático de modelo.
- O comando `select` exige `--confirm-rights` e uma referência de evidência. Isso registra uma declaração humana; não verifica juridicamente a licença.
- Trocar modelo ou metadados invalida a versão vinculada e exige novo bind, amostra, score e seleção.
- Recibos são arquivos locais; proteja-os junto com o registro e não os publique se contiverem caminhos ou referências privadas.
- A amostra deve ser escutada por uma pessoa. O score numérico não é uma avaliação automática de qualidade.

- Alterar a referência de direitos invalida a avaliação auditiva e a seleção; registre a nova evidência e faça uma nova avaliação humana antes de selecionar.
